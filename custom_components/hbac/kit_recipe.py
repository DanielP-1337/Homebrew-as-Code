"""Convert one reviewed source recipe to the touchscreen local editor format."""
import math


def _number(value, low, high, label):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{label}: {low}–{high}")
    return value


def kit_preview(source, kind, source_id, mash_in=None, roles=None):
    recipe = source.get("recipe") if kind == "batches" else source
    if not isinstance(recipe, dict):
        raise ValueError("HBAC: missing recipe.")
    name = str(recipe.get("name") or "").strip()
    if not name:
        raise ValueError("HBAC: missing recipe name.")
    steps = (recipe.get("mash") or {}).get("steps") or []
    roles = ["rest"] * len(steps) if roles is None else roles
    if len(steps) != len(roles) or any(r not in ("rest", "manual_sparge") for r in roles):
        raise ValueError("Choose rest or manual sparge for every source step.")
    rests = []
    omitted = []
    for step, role in zip(steps, roles):
        if role == "manual_sparge":
            omitted.append(step.get("name") or "Nachguss")
            continue
        if step.get("type") not in ("Temperature", "Infusion", None) or step.get("endTemp") not in (None, step.get("stepTemp")):
            raise ValueError("Für dieses Kit wird eine Rast mit konstanter Zieltemperatur benötigt.")
        if step.get("rampTime"):
            omitted.append("Rampenzeit")
        temp = _number(step.get("stepTemp"), 16, 100, "Rast °C")
        duration = _number(step.get("stepTime"), 1, 1440, "Rast min")
        rests.append({"id": "", "temperature": temp, "duration": duration})
    if not 1 <= len(rests) <= 100:
        raise ValueError("Das Kit benötigt 1–100 Rasten.")
    boil = _number(recipe.get("boilTime"), 1, 1440, "Kochzeit min")
    if boil != int(boil):
        raise ValueError("Kochzeit in ganzen Minuten angeben.")
    mash_in = rests[0]["temperature"] if mash_in is None else _number(mash_in, 16, 100, "Einmaischen °C")
    groups = {}
    additions = []
    for hop in recipe.get("hops") or []:
        if hop.get("use") != "Boil":
            if hop.get("amount") is not None and hop.get("name"):
                time = str(hop.get("use") or "")
                if hop.get("time") is not None:
                    time += f" · {hop['time']} {hop.get('timeUnit') or 'min'}"
                additions.append({"id":"", "kind":"hops", "name":hop["name"],
                                  "amount":_number(hop["amount"],0,1000000,"Hopfen g"),"time":time})
            else:
                omitted.append(str(hop.get("name") or "Hopfen") + " (" + str(hop.get("use")) + ")")
            continue
        if hop.get("timeUnit") not in (None, "min"):
            raise ValueError("Zeitangaben für Kochhopfen müssen in Minuten vorliegen.")
        minute = _number(hop.get("time"), 0, boil, "Restkochzeit")
        row = {"id": "", "name": str(hop.get("name") or "Hopfen"),
               "amount": _number(hop.get("amount") or 0, 0, 1000000, "Hopfen g"),
               "acid": _number(hop.get("alpha") or 0, 0, 100, "Alpha %")}
        groups.setdefault(minute, []).append(row)
    if len(groups) > 100 or any(len(h) > 100 for h in groups.values()):
        raise ValueError("Zu viele Hopfengaben für das Kit.")
    boils = [{"id": "", "beforeEnd": t, "hops": groups[t], "ingredients": []} for t in sorted(groups, reverse=True)]
    malts = []
    for malt in recipe.get("fermentables") or []:
        if str(malt.get("type") or "grain").casefold() not in ("grain", "adjunct"):
            omitted.append(str(malt.get("name") or "Zutat"))
            continue
        malts.append({"id": "", "name": str(malt.get("name") or "Malz"),
                      "amount": _number(malt.get("amount"), 0, 1000000, "Malz kg"),
                      "color": _number(malt.get("colorEbc") or 0, 0, 2000, "EBC")})
    if len(malts) > 100:
        raise ValueError("Zu viele Malze für das Kit.")
    style = recipe.get("style") or ""
    if isinstance(style, dict):
        style = style.get("name") or ""
    brewwater = recipe.get("kit_water") or {}
    brew = {"boilDuration": int(boil), "mashTemperature": mash_in, "rests": rests,
            "boils": boils, "malts": malts, "volume": _number(brewwater.get("mash", 0), 0, 100000, "Hauptguss l"),
            "secondWash": _number(brewwater.get("sparge", 0), 0, 100000, "Nachguss l"),
            "outputVolume": _number(recipe.get("batchSize") or 0, 0, 100000, "Ausschlagmenge l"),
            "plato": _number(recipe.get("kit_plato") or 0, 0, 75, "°P"), "waterName": ""}
    for yeast in recipe.get("yeasts") or []:
        grams = yeast.get("kit_grams")
        if grams is None and (yeast.get("unit") or "").lower() in ("g", "gram", "grams"):
            grams = yeast.get("amount")
        if grams is None:
            omitted.append(str(yeast.get("name") or "Hefe") + " (Menge in g fehlt)")
        else:
            additions.append({"id":"","kind":"yeasts","name":yeast["name"],
                              "amount":_number(grams,0,1000000,"Hefe g"),"time":""})
    phases = [{"id":"", **phase} for phase in recipe.get("kit_fermentation", [])]
    maturation = [{"id":"", **phase} for phase in recipe.get("kit_maturation", [])]
    payload = {"name": name, "style": str(style).strip() or "HBAC", "notes": str(recipe.get("notes") or "")[:12000],
               "brew": brew, "additions": additions, "fermentation": phases, "maturation": maturation}
    if recipe.get("fermentation") and not phases:
        omitted.append("Gärplan")
    program = {"name": name, "boil_minutes": int(boil), "mash_in_temperature": mash_in,
               "rests": [{"temperature": s["temperature"], "minutes": s["duration"]} for s in rests],
               "hop_additions": [s["beforeEnd"] for s in boils]}
    return {"source": {"id": source_id, "kind": kind, "name": name}, "program": program,
            "warnings": [], "not_transferred": list(dict.fromkeys(omitted)),
            "kit_record": payload, "kit_style": payload["style"], "malt_count": len(malts),
            "hop_count": sum(map(len, groups.values()))}
