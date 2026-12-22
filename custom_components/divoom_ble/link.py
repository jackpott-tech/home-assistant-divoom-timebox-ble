"""One short connection via HA's existing, explicitly selected ESPHome scanner."""
import asyncio
import contextlib
from . import protocol as p


def choose(paths, source):
    for path in paths:
        details = path.ble_device.details or {}
        if (path.scanner.source == source and path.scanner.connector is not None
                and details.get('source') == source):
            return path
    return None


async def batch(client, steps, callback, *, delay=asyncio.sleep):
    if not steps:
        return
    await exchange(client, steps=steps, progress=callback, delay=delay)


async def exchange(client, command=None, report=None, *, steps=None, progress=None, delay=asyncio.sleep):
    reader = p.Reader()
    answers = asyncio.Queue(maxsize=32)

    def received(data):
        for item in reader.feed(data):
            if item[:1] == b'\x04' and not answers.full():
                answers.put_nowait(item)

    written = [False]
    async def send(payload):
        written[0] = False
        raw = p.encode(payload)
        while not answers.empty():
            answers.get_nowait()
        for start in range(0, len(raw), 20):
            await client.write_gatt_char(tx, raw[start:start+20], response=True)
        written[0] = True
        async with asyncio.timeout(0.7 if payload[0] == 0x49 else 4):
            while True:
                item = await answers.get()
                if len(item) >= 3 and item[1] == payload[0]:
                    if item[2] != 0x55:
                        raise ValueError('Befehl von der TimeBox abgelehnt')
                    return item

    listening = False
    try:
        async with asyncio.timeout(25 if steps is None else 25 + sum(wait+12 for _,_,wait in steps)):
            await client.connect(pair=False)
            tx = client.services.get_characteristic(p.TX)
            rx = client.services.get_characteristic(p.RX)
            if not tx or not rx or any(c.service_uuid.lower() != p.SERVICE for c in (tx,rx)):
                raise ValueError('TimeBox-UART nicht gefunden')
            await client.start_notify(rx, received)
            listening = True
            if steps is not None:
                for message, text, wait in steps:
                    if wait:
                        await delay(wait)
                    payload = message() if callable(message) else message
                    try:
                        ack = await send(payload)
                    except TimeoutError:
                        # Only tolerate a missing animation notification after ALL writes succeeded.
                        if payload[0] != 0x49 or not written[0]:
                            raise
                        ack = b''
                    progress(payload, text, ack.hex() if ack else 'GATT')
                return None
            msg = command() if callable(command) else command
            if msg is not None:
                if msg[0] == 0x44:
                    try:
                        ack = await send(msg)
                    except TimeoutError:
                        # Some firmware skips the image ACK; read the actual view.
                        ack = b''
                else:
                    ack = await send(msg)
                if report is not None:
                    report['ack'] = ack.hex()
                await asyncio.sleep(0.18)
            reply = await send(p.VIEW)
            result = p.view(reply)
            if report is not None:
                report['view'] = reply.hex()
            if msg and msg[0] == 0x44 and not ack and reply[3] != 5:
                raise ValueError(f'Kein bestätigter Bildmodus: {reply[3]}')
            if msg and msg[0] == 0x45:
                expected = {0:'Uhr', 1:'Temperatur', 2:'Licht'}[msg[1]]
                if msg[1] == 2:
                    if not msg[5] or not any(msg[2:5]):
                        expected = 'Aus'
                    elif result[1:] != (tuple(msg[2:5]),msg[5]):
                        raise ValueError('Farbwert oder Helligkeit nicht bestätigt')
                if result[0] != expected:
                    raise ValueError('Anzeigemodus nicht bestätigt')
            return result
    finally:
        try:
            if listening:
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(client.stop_notify(rx), 2)
        finally:
            await asyncio.wait_for(client.disconnect(), 8)
