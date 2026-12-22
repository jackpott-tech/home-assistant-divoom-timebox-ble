"""Choose an observed TimeBox and an explicit remote path."""
try:
    import probatio as vol
except ImportError:
    import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from . import DOMAIN, link
from .controller import routes


class TimeBoxFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        choices = {}
        for info in bluetooth.async_discovered_service_info(self.hass, connectable=True):
            if (info.name or '').lower() != 'timebox-light':
                continue
            for path in routes(self.hass, info.address):
                source = path.scanner.source
                if not link.choose([path], source):
                    continue
                key = info.address + '|' + source
                choices[key] = f'{info.name} ({info.address}) — {path.scanner.name}'
        if not choices:
            return self.async_abort(reason='no_devices_found')
        errors = {}
        if user_input is not None:
            key = user_input['route']
            if key not in choices:
                return self.async_abort(reason='no_devices_found')
            address, source = key.split('|')
            await self.async_set_unique_id(address)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title='Divoom TimeBox',
                                           data={'address':address, 'source':source})
        return self.async_show_form(step_id='user', errors=errors,
            data_schema=vol.Schema({vol.Required('route'):vol.In(choices)}))
