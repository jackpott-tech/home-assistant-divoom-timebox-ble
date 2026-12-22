"""Clock and status controls."""
from homeassistant.components.button import ButtonEntity
from homeassistant.helpers import entity_registry as er
from homeassistant.exceptions import HomeAssistantError
from . import DOMAIN
from .controller import BoxEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([
        BoxButton(entry.runtime_data, 'refresh', 'Anzeige aktualisieren', 'mdi:play-circle-outline'),
        BoxButton(entry.runtime_data, 'sync', 'Zeitsynchronisation', 'mdi:clock-check-outline'),
        BoxButton(entry.runtime_data, 'read', 'Status aktualisieren', 'mdi:refresh')])


class BoxButton(BoxEntity, ButtonEntity):
    def __init__(self, controller, key, name, icon):
        super().__init__(controller, key, name, icon)
        self.action = key

    async def async_press(self):
        if self.action == 'refresh':
            target = er.async_get(self.hass).async_get_entity_id('select', DOMAIN, f'{self.box.address}_mode')
            if not target or not self.box.watch.online:
                raise HomeAssistantError('TimeBox ist nicht erreichbar')
            if self.box.cycle_lock.locked():
                raise HomeAssistantError('Ein Durchlauf ist bereits aktiv')
            self.hass.bus.async_fire('divoom_ble_refresh', {'display':target}, context=self._context)
            return
        await self.box.run(self.action)
