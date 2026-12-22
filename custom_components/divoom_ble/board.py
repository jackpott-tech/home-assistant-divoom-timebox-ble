"""Pure helpers for the 11x11 display and local-calendar rules."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
import asyncio

# Five rows of three pixels, from left to right (bit 2 is left).
FONT = {
    '0':'75557','1':'26227','2':'71747','3':'71717','4':'55711',
    '5':'74717','6':'74757','7':'71122','8':'75757','9':'75717',
    '!':'22202','-':'00700','°':'25200','%':'50145',' ':'00000','?':'71202',
    'A':'25755','B':'65656','C':'74447','D':'65556','E':'74647',
    'F':'74644','G':'74557','H':'55755','I':'72227','J':'11152',
    'K':'55655','L':'44447','M':'57755','N':'57775','O':'75557',
    'P':'75744','Q':'75573','R':'65655','S':'74717','T':'72222',
    'U':'55557','V':'55552','W':'55775','X':'55255','Y':'55222','Z':'71247',
}


def pick(events, today, days):
    found = []
    for event in events:
        try:
            start = date.fromisoformat(str(event['start'])[:10])
        except (KeyError, ValueError):
            continue
        delta = (start - today).days
        if 0 <= delta <= days:
            title = str(event.get('summary', '')).casefold()
            for k in ('blau', 'gelb', 'schwarz'):
                if k in title:
                    found.append((delta, k))
                    break
    return min(found)[1] if found else None


def rgb(color):
    if len(color) != 3 or not any(color) or any(not 0 <= v <= 255 for v in color):
        raise ValueError('Bitte eine sichtbare RGB-Farbe wählen')
    return bytes(int(v) for v in color)


def clock(color):
    return bytes.fromhex('450001') + rgb(color)


def render(value, label, color):
    try:
        number = Decimal(str(value))
        if not number.is_finite() or abs(number) > 999:
            raise ValueError('Kein darstellbarer Wert')
        number = number.quantize(Decimal('0.1') if abs(number) < 100 else Decimal('1'),rounding=ROUND_HALF_UP)
        if abs(number) >= 100:
            number = number.quantize(Decimal('1'),rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError('Kein Zahlenwert') from exc
    shown = format(number, 'f') if number else '0'
    if shown.endswith('.0'):
        shown = shown[:-2]
    return _card(shown, label, color, (13,13,13))


def render_alarm(state, label, color):
    """Show a snapshot, never treat a missing or transitional state as disarmed."""
    if state in ('armed_away','armed_home','armed_night','armed_vacation','armed_custom_bypass'):
        text, ink = 'AN', (15,2,0)
    elif state == 'disarmed':
        text, ink = 'AUS', (0,15,2)
    elif state == 'triggered':
        text, ink = '!!!', (15,0,0)
    elif state in ('pending','arming','disarming'):
        text, ink = '---', (15,9,0)
    else:
        text, ink = '?', (15,10,0)
    return _card(text, label or 'AL', color, ink)


def _card(shown, label, color, value_ink):
    pixels = [(0,0,0)] * 121
    ink = tuple(max(1, v >> 4) if v else 0 for v in rgb(color))
    def draw(txt, y, col):
        x = (11 - (4*len(txt.replace('.', '')) - 1)) // 2
        for ch in txt:
            if ch == '.':
                pixels[(y+4)*11+x-1] = col
                continue
            for row, bits in enumerate(FONT.get(ch,FONT['?'])):
                for j in range(3):
                    if int(bits) & (4 >> j):
                        pixels[(y+row)*11+x+j] = col
            x += 4
    # Longer negative values use a separate minus on the top line.
    extra_minus = shown.startswith('-') and len(shown.replace('.','')) > 3
    title = str(label).upper()[:2 if extra_minus else 3]
    draw(('-' if extra_minus else '') + title,0,ink)
    draw(shown.lstrip('-') if extra_minus else shown,6,value_ink)
    channels = [v for px in pixels for v in px] + [0]
    raw = bytes(lo | (hi << 4) for lo,hi in zip(channels[::2],channels[1::2]))
    return bytes.fromhex('44000a0a04') + raw,shown


async def play(send, slides, color, seconds):
    try:
        for frame, text in slides:
            await send('image', (frame,text))
            await asyncio.sleep(seconds)
    finally:
        await send('clock', color)

class Presence:
    """Use passive advertisements, with hysteresis for intermittent reception."""
    def __init__(self, online):
        self.online = online

    def sample(self, connected, age):
        if self.online and (not connected or age >= 120):
            self.online = False
            return 'offline'
        if not self.online and connected and age < 20:
            self.online = True
            return 'online'
        return None


def sequence(frames, color, seconds, *, change_clock, restore, sync=None):
    """Steps contain a command, user-readable value and delay BEFORE the step."""
    steps = []
    if sync:
        steps.append((sync,'Zeit',0))
    if change_clock and (not restore or not frames):
        steps.append((clock(color),'Uhr',0))
    for i, (frame, value) in enumerate(frames):
        steps.append((frame,value,seconds if i else 0))
    if restore and frames:
        steps.append((clock(color),'Uhr',seconds))
    return steps


def animation(frames, seconds):
    """0x49 frames; one byte of 100-ms ticks. No host-side display delay."""
    if not frames:
        return []
    if len(frames) == 1:
        return [(frames[0][0], frames[0][1], 0)]
    ticks = int(seconds * 10)
    copies = (ticks + 254) // 255
    if not ticks or len(frames)*copies > 12:
        raise ValueError('Zu viele Bilder (max. 12). Kürzere Dauer oder weniger Messwerte wählen.')
    steps = []
    for frame, text in frames:
        if len(frame) != 187 or frame[:5] != bytes.fromhex('44000a0a04'):
            raise ValueError('Kein TimeBox-Bild')
        for part in range(copies):
            delay = ticks // copies + int(part < ticks % copies)
            head = bytes((0x49, 0, 10, 10, 4, len(steps), delay))
            steps.append((head + frame[5:],text,0))
    return steps


class SentFrames:
    def __init__(self):
        self.clear()

    def clear(self):
        self.signature = None

    @staticmethod
    def key(steps,color):
        return (tuple(s[0] for s in steps),tuple(color))

    def changed(self,steps,color,force=False):
        return force or self.signature != self.key(steps,color)

    def commit(self,steps,color):
        self.signature = self.key(steps,color)
