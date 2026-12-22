"""Display mode selector."""
from homeassistant.components.select import SelectEntity
from .controller import BoxEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BoxMode(entry.runtime_data, 'mode', 'Modus', 'mdi:monitor-dashboard')])


class BoxMode(BoxEntity, SelectEntity):
    _attr_options = ['Uhr', 'Temperatur', 'Licht', 'Aus']

    @property
    def current_option(self):
        return self.box.mode

    @property
    def extra_state_attributes(self):
        return {**self.box.board_status, 'proxy': self.box.source, 'letzte_abfrage': self.box.last_read,
                'letzte_zeitsynchronisation': self.box.last_sync}

    async def async_select_option(self, option):
        await self.box.run(option)
