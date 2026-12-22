"""Divoom TimeBox via a shared HA Bluetooth proxy."""
DOMAIN = 'divoom_ble'
PLATFORMS = ['light', 'select', 'button']


async def async_setup_entry(hass, entry):
    from .controller import Controller
    from .cycle import register
    register(hass)
    controller = Controller(hass, entry)
    entry.runtime_data = controller
    await controller.initial_read()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    controller.track(entry)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
