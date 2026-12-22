"""Shared, serialized on-demand communication. No direct ESPHome API session."""
import asyncio
from datetime import timedelta
from time import monotonic
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.core import callback
from homeassistant.components import bluetooth
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo, CONNECTION_BLUETOOTH
from homeassistant.helpers.entity import Entity
from homeassistant.util import dt as dt_util
from . import DOMAIN, board, link, protocol as p


def routes(hass, address):
    return bluetooth.async_scanner_devices_by_address(hass, address, connectable=True)


def client_for(hass, address, source):
    route = link.choose(routes(hass, address), source)
    if route is None:
        raise HomeAssistantError('TimeBox am ausgewählten ESPHome-Proxy nicht erreichbar')
    connector = route.scanner.connector
    if not connector.can_connect():
        raise HomeAssistantError('Kein freier Bluetooth-Platz am ausgewählten Proxy')
    # Use the existing scanner connector, not an auto-selected local adapter.
    return connector.client(route.ble_device, disconnected_callback=None,
                            services=None, timeout=14.0, bluez={})


class Controller:
    def __init__(self, hass, entry):
        self.hass = hass
        self.address = entry.data['address']
        self.source = entry.data['source']
        self.lock = asyncio.Lock()
        self.listeners = set()
        self.mode = None
        self.rgb = (255, 255, 255)
        self.level = 60
        self.last_read = None
        self.last_sync = None
        self.board_status = {}
        self.cycle_lock = asyncio.Lock()
        self.manual = 0
        self.clock_color = None
        self.sent = board.SentFrames()
        self.alarm_snapshot = {}
        self.watch = board.Presence(True)
        self.blocked_until = 0.0
        self.retry_delay = 30
        self.recovering = False
        self.board_status['funkstatus'] = 'online'

    async def initial_read(self):
        try:
            await self.run()
        except HomeAssistantError:
            self.mark_lost()

    def mark_lost(self):
        self.watch.online = False
        self.recovering = True
        self.board_status['funkstatus'] = 'offline'
        self.blocked_until = monotonic() + self.retry_delay
        self.retry_delay = min(900, self.retry_delay*2)
        self.publish()

    @callback
    def publish(self):
        for update in tuple(self.listeners):
            update()

    def track(self, entry):
        @callback
        def observe(_now):
            # Read HA's existing observations only. Never open a radio link here.
            if self.lock.locked() or self.cycle_lock.locked() or monotonic() < self.blocked_until:
                return
            scanner = bluetooth.async_scanner_by_source(self.hass, self.source)
            seen = scanner.discovered_device_timestamps.get(self.address) if scanner else None
            age = monotonic()-seen if seen is not None else float('inf')
            state = self.watch.sample(scanner is not None, age)
            if state:
                self.recovering = True
                self.board_status['funkstatus'] = state
                self.publish()
        entry.async_on_unload(async_track_time_interval(self.hass, observe, timedelta(seconds=10)))

    async def show(self, frames, color, duration, restore, recovery, loop=False, force=False):
        async with self.lock:
            if not self.watch.online:
                return
            resync = recovery or self.recovering
            local = loop and not restore
            if local:
                try:
                    images = board.animation(frames, duration)
                except ValueError as exc:
                    raise HomeAssistantError(str(exc)) from exc
                if not resync and not self.sent.changed(images, color, force=force):
                    return
                steps = board.sequence([], color, duration,
                    change_clock=resync or self.clock_color != list(color) or not images,
                    restore=False, sync=(lambda: p.stamp(dt_util.now())) if resync else None)
                steps.extend(images)
            else:
                self.sent.clear()
                steps = board.sequence(frames, color, duration,
                    change_clock=resync or self.clock_color != list(color), restore=restore,
                    sync=(lambda: p.stamp(dt_util.now())) if resync else None)
            if not steps:
                return
            trace = []
            def confirmed(msg, value, ack):
                stamp = dt_util.now().isoformat(timespec='seconds')
                trace.append(f'{stamp} {value} {ack}')
                self.board_status['ablauf'] = list(trace)
                self.last_read = stamp
                if msg[0] == 0x18:
                    self.last_sync = stamp
                elif msg[0] == 0x45:
                    self.clock_color = list(color)
                    self.board_status['uhr_rgb'] = list(color)
                    self.mode = 'Uhr'
                else:
                    self.board_status.update(letzte_anzeige=value, bild_ack=ack)
                self.publish()
            try:
                client = client_for(self.hass, self.address, self.source)
                await link.batch(client, steps, confirmed)
                if local:
                    self.sent.commit(images, color)
                self.board_status.update(lokale_schleife=local and len(images)>1,
                    ausloeser='Knopf' if force else ('Wiederverbindung' if recovery else 'Zeitplan'),
                    animationsbilder=len(images) if local else 0)
            except Exception as exc:
                self.mark_lost()
                raise HomeAssistantError(f'TimeBox: {type(exc).__name__} {exc}') from exc
            self.retry_delay = 30
            self.recovering = False
            self.board_status['funkstatus'] = 'online'
            self.publish()

    async def run(self, action='read', rgb=None, brightness=None):
        async with self.lock:
            if action in ('Licht','Uhr','Aus','Temperatur'):
                self.manual += 1
                self.sent.clear()
                self.board_status['lokale_schleife'] = False
            if action == 'image':
                msg = rgb[0]
            elif action == 'clock':
                msg = board.clock(rgb)
            elif action == 'Licht':
                level = self.level if brightness is None else max(1, round(brightness * 100 / 255))
                msg = p.solid(self.rgb if rgb is None else rgb, level)
            elif action == 'sync':
                msg = lambda: p.stamp(dt_util.now())
            else:
                msg = {'read':None, 'Uhr':p.CLOCK, 'Temperatur':p.TEMP,
                       'Aus':p.solid((0,0,0), 0)}[action]
            try:
                client = client_for(self.hass, self.address, self.source)
                report = {}
                mode, color, percent = await link.exchange(client, msg, report=report)
            except HomeAssistantError:
                raise
            except Exception as exc:
                raise HomeAssistantError(f'TimeBox: {type(exc).__name__} {exc}') from exc
            if action == 'image':
                self.board_status.update(letzte_anzeige=rgb[1], bild_ack=report.get('ack'),
                                         bildmodus=report['view'][6:8])
            elif action == 'clock':
                self.board_status.update(uhr_rgb=list(rgb), uhr_status=report['view'])
            view_bytes = bytes.fromhex(report['view'])
            if len(view_bytes) >= 16:
                self.clock_color = list(view_bytes[13:16])
                self.board_status['uhr_rgb'] = self.clock_color
            self.mode = mode
            if any(color) and percent:
                self.rgb, self.level = color, percent
            self.last_read = dt_util.now().isoformat(timespec='seconds')
            if action == 'sync':
                self.last_sync = self.last_read
            for update in tuple(self.listeners):
                update()


class BoxEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller, key, name, icon):
        self.box = controller
        self._attr_unique_id = f'{controller.address}_{key}'
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN,controller.address)},
            connections={(CONNECTION_BLUETOOTH,controller.address)},
            name='Divoom TimeBox', manufacturer='Divoom', model='TimeBox-light')

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        cb = self.async_write_ha_state
        self.box.listeners.add(cb)
        self.async_on_remove(lambda: self.box.listeners.discard(cb))
