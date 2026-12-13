"""Persistent review queue and conservative upload lifecycle."""
import asyncio
import base64
import binascii
import time
from copy import deepcopy
from uuid import uuid4

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .api import BrewfatherError
from .beerxml import (
    import_directory,
    list_files,
    normalized_recipe,
    parse_beerxml,
    read_file,
)
from .const import ACTIVE, BRIDGE_DOMAIN, DOMAIN
from .converter import convert
from .kit_recipe import kit_preview


class Manager:
    def __init__(self, hass, entry, client):
        self.hass, self.entry, self.client = hass, entry, client
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.lock = asyncio.Lock()
        self.queue = []
        self.revision = uuid4().hex
        self.job = None
        self.readiness = None
        self.previews = {}
        self.catalogs = {}
        self.error = None
        self.brewersfriend = None
        self.imports = {}
        self.source_reviews = {}
        self.kit_target = entry.data.get("kit_target", False)
        self.single_receipt = None

    @property
    def signal(self):
        return f"{DOMAIN}_{self.entry.entry_id}"

    async def load(self):
        data = await self.store.async_load() or {}
        self.queue = data.get("queue", [])
        self.revision = data.get("revision", self.revision)
        self.job = data.get("job")
        self.single_receipt = data.get("single_receipt")
        if self.single_receipt and self.single_receipt.get("result") == "submitting":
            self.single_receipt["result"] = "outcome_unknown"
            await self.save()
        if self.job and self.job.get("result") == "submitting":
            self.job["result"] = "outcome_unknown"
            await self.save()

    async def save(self):
        await self.store.async_save({"queue": self.queue, "revision": self.revision, "job": self.job,
                                     "single_receipt": self.single_receipt})
        self.notify()

    def notify(self):
        async_dispatcher_send(self.hass, self.signal)

    def state(self):
        queue = [{k: deepcopy(v) for k, v in item.items() if k != "source_recipe"} for item in self.queue]
        return {"entry_id": self.entry.entry_id, "queue": queue, "revision": self.revision,
                "upload_mode": "single" if self.kit_target else "replace",
                "single_receipt": deepcopy(self.single_receipt),
                "job": deepcopy(self.job), "readiness": deepcopy(self.readiness), "error": self.error,
                "sources": (["recipes", "batches"] if self.client else []) +
                           (["brewersfriend"] if self.brewersfriend else []) + ["beerxml_folder", "beerxml_upload"]}

    async def bridge(self, action, data=None):
        if not self.hass.services.has_service(BRIDGE_DOMAIN, action):
            raise HomeAssistantError("Bridge-Aktionen aus PR #30 fehlen. HA-Integration und Bridge aktualisieren.")
        result = await self.hass.services.async_call(
            BRIDGE_DOMAIN, action,
            {"config_entry_id": self.entry.data["bridge_entry_id"], **(data or {})},
            blocking=True, return_response=True,
        )
        if not isinstance(result, dict):
            raise HomeAssistantError("Ungültige Bridge-Antwort.")
        return result

    def editable(self):
        if self.job and self.job.get("result") in ACTIVE:
            raise HomeAssistantError("Upload läuft oder Ausgang ist unklar. Erst den Auftrag prüfen.")

    async def dispatch(self, action, data):
        async with self.lock:
            if action != "state":
                self.error = None
            try:
                return await self._dispatch(action, data)
            except (HomeAssistantError, ValueError, BrewfatherError) as err:
                self.error = str(err)
                self.notify()
                raise

    async def _dispatch(self, action, data):
        if self.kit_target and action in {"add", "remove", "move", "clear", "upload", "readiness", "status", "acknowledge_unknown"}:
            raise HomeAssistantError("Dieses Upgrade-Kit unterstützt die Einzelanlage über add_single.")
        if action == "add_single":
            if not self.kit_target:
                raise HomeAssistantError("Für die Einzelanlage ein lokales Upgrade-Kit auswählen.")
            preview = self.previews.pop(data["preview_id"], None)
            if not preview or "kit_record" not in preview:
                raise HomeAssistantError("Vorschau abgelaufen. Rezept erneut prüfen.")
            name = preview["kit_record"]["name"]
            self.single_receipt = {"result": "submitting", "name": name}
            await self.save()
            try:
                receipt = await self.bridge("add_kit_recipe", {"recipe": preview["kit_record"]})
                if receipt.get("name") != name or receipt.get("result") not in (
                    "confirmed", "already_exists", "rejected", "outcome_unknown"
                ):
                    raise HomeAssistantError("Ungültige Bestätigung vom Upgrade-Kit.")
                self.single_receipt = receipt
            except BaseException:
                self.single_receipt["result"] = "outcome_unknown"
                await asyncio.shield(self.save())
                raise
            await self.save()
            return self.state()
        if action == "state":
            return self.state()
        if action in ("import_file", "open_file"):
            if action == "import_file":
                try:
                    raw = base64.b64decode(data["content"], validate=True)
                except (ValueError, binascii.Error) as err:
                    raise ValueError("BeerXML: invalid or unsafe XML.") from err
                records = await self.hass.async_add_executor_job(parse_beerxml, raw)
                kind = "beerxml_upload"
            else:
                directory = await self.hass.async_add_executor_job(import_directory, self.hass, self.entry.data.get("import_directory"))
                records = await self.hass.async_add_executor_job(read_file, directory, data["filename"])
                kind = "beerxml_folder"
            token = uuid4().hex
            self.imports[token] = (kind, records)
            while len(self.imports) > 5:
                del self.imports[next(iter(self.imports))]
            return {"items": [{"id": f"{token}:{index}", "name": record.findtext("NAME") or f"#{index + 1}"}
                              for index, record in enumerate(records)]}
        if action == "catalog":
            kind = data["kind"]
            if kind == "beerxml_folder":
                directory = await self.hass.async_add_executor_job(import_directory, self.hass, self.entry.data.get("import_directory"))
                return {"items": await self.hass.async_add_executor_job(list_files, directory)}
            client = self.brewersfriend if kind == "brewersfriend" else self.client
            if client is None or kind not in ("recipes", "batches", "brewersfriend"):
                raise ValueError("Recipe source is not configured.")
            cached = self.catalogs.get(kind)
            if not cached or data.get("refresh") or time.monotonic() - cached[0] > 300:
                items = await client.catalog(kind)
                self.catalogs[kind] = (time.monotonic(), items)
            return {"items": self.catalogs[kind][1]}
        if action == "preview":
            kind = data["kind"]
            if data.get("source_token"):
                snapshot = self.source_reviews.get(data["source_token"])
                if not snapshot or snapshot[0:2] != (kind, data["source_id"]):
                    raise ValueError("Source review expired. Fetch the recipe again.")
                source = deepcopy(snapshot[2])
            elif kind in ("beerxml_upload", "beerxml_folder"):
                try:
                    token, index = data["source_id"].split(":")
                    stored_kind, records = self.imports[token]
                    if stored_kind != kind or not index.isdigit() or int(index) >= len(records):
                        raise ValueError
                    source = normalized_recipe(records[int(index)], kit=True) if self.kit_target else normalized_recipe(records[int(index)])
                except (KeyError, IndexError, ValueError) as err:
                    if isinstance(err, ValueError) and str(err).startswith("BeerXML:"):
                        raise
                    raise ValueError("BeerXML: selection expired. Load the file again.") from err
            else:
                client = self.brewersfriend if kind == "brewersfriend" else self.client
                if client is None or kind not in ("recipes", "batches", "brewersfriend"):
                    raise ValueError("Recipe source is not configured.")
                if self.kit_target and kind == "brewersfriend":
                    source = await client.get(kind, data["source_id"], kit=True)
                else:
                    source = await client.get(kind, data["source_id"])
            if data.get("review_steps"):
                recipe = source.get("recipe") if kind == "batches" else source
                mash = recipe.get("mash") if isinstance(recipe, dict) else None
                steps = mash.get("steps") if isinstance(mash, dict) else None
                if not isinstance(steps, list) or not 1 <= len(steps) <= 100 or any(not isinstance(s, dict) for s in steps):
                    raise ValueError("Das Gerät benötigt 1 bis 5 Maischerasten.")
                token = uuid4().hex
                self.source_reviews[token] = (kind, data["source_id"], deepcopy(source))
                while len(self.source_reviews) > 20:
                    del self.source_reviews[next(iter(self.source_reviews))]
                return {"source_token": token, "steps": [{"name": str(s.get("name") or i + 1),
                        "temperature": s.get("stepTemp"), "minutes": s.get("stepTime"),
                        "type": s.get("type"), "water_liters": s.get("infuseAmount")} for i, s in enumerate(steps)]}
            if self.kit_target:
                preview = kit_preview(source, kind, data["source_id"], data.get("mash_in"), data.get("step_roles"))
            else:
                preview = convert(source, "batches" if kind == "batches" else "recipes", data["source_id"], data.get("mash_in"), data.get("boil_temperature", 103), data.get("step_roles"))
            preview["source"]["kind"] = kind
            token = uuid4().hex
            self.previews[token] = preview
            while len(self.previews) > 20:
                del self.previews[next(iter(self.previews))]
            return {"preview_id": token, **{k: v for k, v in preview.items() if k not in ("source_recipe", "kit_record")}}
        if action in ("add", "remove", "move", "clear"):
            self.editable()
            if data["revision"] != self.revision:
                raise HomeAssistantError("Die Liste wurde geändert. Ansicht aktualisieren.")
            if action == "add":
                if len(self.queue) >= 9:
                    raise HomeAssistantError("Maximal neun Geräteplätze.")
                preview = self.previews.get(data["preview_id"])
                if not preview:
                    raise HomeAssistantError("Vorschau abgelaufen. Rezept erneut prüfen.")
                if any(item["program"]["name"] == preview["program"]["name"] for item in self.queue):
                    raise HomeAssistantError("Der gekürzte Gerätename ist bereits in der Liste vorhanden.")
                self.queue.append(deepcopy(preview))
            elif action == "clear":
                self.queue = []
            else:
                index = data["index"]
                if not 0 <= index < len(self.queue):
                    raise HomeAssistantError("Unbekannter Listenplatz.")
                if action == "remove":
                    self.queue.pop(index)
                else:
                    target = data["target"]
                    if not 0 <= target < len(self.queue):
                        raise HomeAssistantError("Ungültiger Zielplatz.")
                    self.queue.insert(target, self.queue.pop(index))
            self.revision = uuid4().hex
            await self.save()
            return self.state()
        if action == "readiness":
            self.readiness = await self.bridge("recipe_upload_readiness")
            self.notify()
            return self.state()
        if action == "upload":
            self.editable()
            if data.get("replace_all") is not True or data["revision"] != self.revision:
                raise HomeAssistantError("Aktuelle Liste prüfen und das Ersetzen aller Geräteplätze bestätigen.")
            if not 1 <= len(self.queue) <= 9:
                raise HomeAssistantError("Die Upload-Liste muss 1 bis 9 Rezepte enthalten.")
            self.readiness = await self.bridge("recipe_upload_readiness")
            if self.readiness.get("ready_for_upload") is not True:
                raise HomeAssistantError("Gerät nicht bereit: " + ", ".join(self.readiness.get("blocking_reasons", [])))
            self.job = {"result": "submitting", "started_at": time.time(), "revision": self.revision,
                        "programs": [deepcopy(item["program"]) for item in self.queue]}
            # Persist intent before the only write request. A restart must not resubmit.
            await self.save()
            try:
                receipt = await self.bridge("start_recipe_upload", {"recipes": self.job["programs"]})
                if not isinstance(receipt.get("job_id"), str) or not receipt["job_id"]:
                    raise HomeAssistantError("Uploadantwort enthält keine Auftrags-ID.")
                if receipt.get("result") not in ("queued", "sending", "confirmed", "state_changed", "unconfirmed"):
                    raise HomeAssistantError("Ungültiger Auftragsstatus.")
                self.job.update(receipt)
            except asyncio.CancelledError:
                self.job["result"] = "outcome_unknown"
                await asyncio.shield(self.save())
                raise
            except Exception as err:
                self.job["result"] = "outcome_unknown"
                await self.save()
                raise HomeAssistantError("Uploadausgang unklar. Nicht erneut senden; Gerät und Bridge prüfen.") from err
            await self.save()
            return self.state()
        if action == "status":
            await self.refresh_status()
            return self.state()
        if action == "acknowledge_unknown":
            if not self.job or self.job.get("result") not in ACTIVE or data.get("device_checked") is not True:
                raise HomeAssistantError("Nur nach manueller Prüfung des Geräts und eines beendeten Auftrags freigeben.")
            self.job["result"] = "manually_released"
            await self.save()
            return self.state()
        raise HomeAssistantError("Unbekannte HBAC-Aktion.")

    async def refresh_status(self):
        if not self.job or not self.job.get("job_id"):
            raise HomeAssistantError("Keine Auftrags-ID vorhanden. Gerät und Bridge manuell prüfen.")
        receipt = await self.bridge("recipe_upload_status", {"job_id": self.job["job_id"]})
        if receipt.get("job_id") != self.job["job_id"] or receipt.get("result") not in (
                "queued", "sending", "confirmed", "state_changed", "unconfirmed"):
            raise HomeAssistantError("Unpassende Bridge-Auftragsantwort.")
        self.job.update(receipt)
        await self.save()

    async def poll(self, _now):
        if self.lock.locked() or not self.job or not self.job.get("job_id"):
            return
        if time.time() - self.job.get("started_at", 0) > 180:
            return
        if self.job.get("result") not in ("queued", "sending") and not (
                self.job.get("result") == "confirmed" and self.job.get("content_verification", "not_available") == "not_available"):
            return
        try:
            await self.dispatch("status", {})
        except HomeAssistantError:
            self.error = "Auftragsstatus derzeit nicht abrufbar. Kein erneuter Upload; Status später abfragen."
            self.notify()
