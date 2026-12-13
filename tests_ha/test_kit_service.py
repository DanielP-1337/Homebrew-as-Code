from unittest.mock import AsyncMock

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry
from custom_components.hbac.manager import Manager


async def test_single_action_is_bound_to_the_kit_and_consumes_the_preview(hass):
    entry = MockConfigEntry(domain="hbac", data={"bridge_entry_id": "kit-entry", "kit_target": True})
    entry.add_to_hass(hass)
    manager = Manager(hass, entry, AsyncMock())
    manager.store.async_save = AsyncMock()
    manager.client.get.return_value = {"name":"My long wheat beer", "boilTime":60,
                                       "mash":{"steps":[{"stepTemp":62, "stepTime":30}]}}
    writes = []
    async def create(call):
        writes.append(call.data)
        return {"result":"confirmed", "name":call.data["recipe"]["name"], "before":12, "after":13}
    hass.services.async_register("speidel_braumeister","add_kit_recipe",create,supports_response=SupportsResponse.ONLY)
    preview = await manager.dispatch("preview", {"kind":"recipes", "source_id":"r1"})
    assert "kit_record" not in preview
    with pytest.raises(HomeAssistantError):
        await manager.dispatch("upload", {"replace_all":True, "revision":manager.revision})
    state = await manager.dispatch("add_single", {"preview_id":preview["preview_id"]})
    assert state["single_receipt"]["after"] == 13
    assert writes[0]["config_entry_id"] == "kit-entry"
    assert writes[0]["recipe"]["name"] == "My long wheat beer"
    with pytest.raises(HomeAssistantError):
        await manager.dispatch("add_single", {"preview_id":preview["preview_id"]})
    assert len(writes) == 1
