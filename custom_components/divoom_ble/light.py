"""Solid light, with explicit dark display on turn_off."""
from homeassistant.components.light import LightEntity, ColorMode, ATTR_BRIGHTNESS, ATTR_RGB_COLOR
from .controller import BoxEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BoxLight(entry.runtime_data, 'rgb', None, 'mdi:led-strip-variant')])


class BoxLight(BoxEntity, LightEntity):
    _attr_color_mode = ColorMode.RGB
    _attr_supported_color_modes = {ColorMode.RGB}

    @property
    def is_on(self):
        return self.box.mode == 'Licht'

    @property
    def rgb_color(self):
        return self.box.rgb

    @property
    def brightness(self):
        return round(self.box.level * 255 / 100)

    async def async_turn_on(self, **kwargs):
        if kwargs.get(ATTR_BRIGHTNESS) == 0:
            await self.async_turn_off()
            return
        await self.box.run('Licht', kwargs.get(ATTR_RGB_COLOR), kwargs.get(ATTR_BRIGHTNESS))

    async def async_turn_off(self, **kwargs):
        await self.box.run('Aus')
