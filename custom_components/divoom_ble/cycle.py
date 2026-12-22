"""One editable information cycle; no persistent Bluetooth link."""
from datetime import timedelta
import asyncio
import logging
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from . import DOMAIN, board

_LOGGER = logging.getLogger(__name__)


def register(hass):
    if hass.services.has_service(DOMAIN,'infoboard'):
        return

    async def cycle(call):
        data = call.data
        entity = er.async_get(hass).async_get(data['display'])
        if not entity or entity.platform != DOMAIN:
            raise HomeAssistantError('Keine Divoom TimeBox ausgewählt')
        entry = hass.config_entries.async_get_entry(entity.config_entry_id)
        if not entry or entry.state.value != 'loaded':
            raise HomeAssistantError('TimeBox ist nicht bereit')
        box = entry.runtime_data
        force = data.get('force') is True
        if box.cycle_lock.locked() or (not force and data.get('respect_manual', True) and box.mode not in ('Uhr',None)):
            return
        async with box.cycle_lock:
            generation = box.manual
            days = max(0, min(14, int(data.get('lead', 2))))
            duration = max(2, min(30, int(data.get('seconds', 8))))
            start = dt_util.now().replace(hour=0,minute=0,second=0,microsecond=0)
            end = start + timedelta(days=days+1)
            cal = data['calendar_id']
            kind = None
            status = 'OK'
            try:
                async with asyncio.timeout(12):
                    answer = await hass.services.async_call('calendar','get_events',
                        {'entity_id':cal,'start_date_time':start.isoformat(),
                         'end_date_time':end.isoformat()},blocking=True,return_response=True)
                kind = board.pick(answer[cal]['events'],start.date(),days)
            except (TimeoutError,KeyError,TypeError,ValueError,HomeAssistantError) as err:
                status = 'Kalender nicht verfügbar'
                _LOGGER.debug('Kalender: %s',err)
            defaults = {'normal':[255,255,255], 'gelb':[255,210,0],
                        'blau':[0,0,255], 'schwarz':[0,255,0]}
            key = kind or 'normal'
            chosen = data.get(key,defaults[key])
            if not any(chosen):
                chosen = defaults[key]
            color = list(board.rgb(chosen))
            rows = [{'sensor':data['outside'],'label':'°C','color':data.get('accent',[0,200,255])}]
            rows.extend(data.get('extra') or [])
            local = bool(data.get('local_loop',False)) and not data.get('restore',False)
            if data.get('recovery', False) and not local:
                rows = []
            frames = []
            skipped = []
            for row in rows:
                sid = row.get('sensor','')
                if sid.startswith('alarm_control_panel.'):
                    # No status triggers, no arming commands. Recovery uses the previous snapshot.
                    if not data.get('recovery', False):
                        alarm = hass.states.get(sid)
                        box.alarm_snapshot[sid] = alarm.state if alarm else None
                        box.board_status['alarm_stand'] = dt_util.now().isoformat(timespec='seconds')
                    label = (row.get('label') or 'AL')[:3]
                    ink = color if local and kind else row.get('color') or [240,240,240]
                    frame, value = board.render_alarm(box.alarm_snapshot.get(sid), label,
                                                      ink if any(ink) else [240,240,240])
                    frames.append((frame, label + ' ' + value))
                    continue
                item = hass.states.get(sid) if sid.startswith('sensor.') else None
                if item is None:
                    skipped.append(sid)
                    continue
                title = (row.get('label') or item.attributes.get('unit_of_measurement') or 'W')[:3]
                try:
                    ink = color if local and kind else row.get('color') or [0,200,255]
                    frame, value = board.render(item.state, title, ink)
                except (TypeError,ValueError):
                    skipped.append(sid)
                    continue
                frames.append((frame, value + ' ' + title))
            recovery = bool(data.get('recovery', False))
            if generation != box.manual:
                return
            if status != 'OK' and box.clock_color and any(box.clock_color):
                color = box.clock_color
            box.board_status.update(tonne=kind or 'keine', kalenderstatus=status)
            if not recovery or local:
                box.board_status.update(messwerte=[f[1] for f in frames], uebersprungen=skipped)
            await box.show(frames, color, duration,
                           bool(data.get('restore',False)), recovery, local, force=force)

    hass.services.async_register(DOMAIN, 'infoboard', cycle)
