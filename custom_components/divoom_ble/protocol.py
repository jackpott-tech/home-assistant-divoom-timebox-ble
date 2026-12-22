"""Divoom TimeBox 11x11 transparent UART. No HA or platform dependencies."""

CLOCK = bytes.fromhex('450001')
TEMP = bytes.fromhex('450100')
VIEW = b'\x46'
SERVICE = '49535343-fe7d-4ae5-8fa9-9fafd205e455'
TX = '49535343-8841-43f4-a8d4-ecbe34729bb3'
RX = '49535343-1e4d-4bd9-ba61-23c647249616'


def stamp(dt):
    return bytes((0x18, dt.year % 100, dt.year // 100, dt.month, dt.day,
                  dt.hour, dt.minute, dt.second, dt.isoweekday() % 7))


def solid(rgb, level):
    if len(rgb) != 3 or not 0 <= level <= 100:
        raise ValueError('Ungültige Farbe oder Helligkeit')
    return bytes((0x45, 2, *rgb, level, 0))


def encode(payload):
    body = (len(payload) + 2).to_bytes(2, 'little') + payload
    body += (sum(body) & 65535).to_bytes(2, 'little')
    data = bytearray([1])
    for value in body:
        if 1 <= value <= 3:
            data.extend((3, value + 3))
        else:
            data.append(value)
    data.append(2)
    return bytes(data)


class Reader:
    def __init__(self):
        self.buf = None
        self.escaped = False

    def feed(self, chunk):
        result = []
        for v in chunk:
            if v == 1:
                self.buf = bytearray()
                self.escaped = False
            elif self.buf is None:
                continue
            elif len(self.buf) > 1024:
                self.buf = None
            elif self.escaped:
                self.escaped = False
                if v in (4, 5, 6):
                    self.buf.append(v - 3)
                else:
                    self.buf = None
            elif v == 3:
                self.escaped = True
            elif v == 2:
                b, self.buf = self.buf, None
                if (len(b) >= 5 and int.from_bytes(b[:2], 'little') == len(b)-2
                        and int.from_bytes(b[-2:], 'little') == sum(b[:-2]) & 65535):
                    result.append(bytes(b[2:-2]))
            else:
                self.buf.append(v)
        return result


def view(reply):
    if len(reply) < 10 or not reply.startswith(bytes.fromhex('044655')):
        raise ValueError('Ungültige Statusantwort')
    rgb = tuple(reply[6:9])
    level = min(reply[9], 100)
    mode = {0:'Uhr', 1:'Temperatur', 2:'Licht'}.get(reply[3])
    if mode == 'Licht' and (not level or not any(rgb)):
        mode = 'Aus'
    return mode, rgb, level
