"""Radio-free tests with recorded device frames."""
import asyncio,sys,unittest
sys.path.insert(0,'custom_components')
from divoom_ble import link, board, protocol as p
from test_link import Replay

class Transport(Replay):
    def __init__(self):
        super().__init__();self.stream=p.Reader();self.payloads=[];self.count=0
    async def connect(self,pair):
        self.count+=1;await super().connect(pair)
    async def write_gatt_char(self,char,frame,response):
        assert len(frame)<=20 and response
        for m in self.stream.feed(frame):
            self.payloads.append(m)
            if m[0]==0x44:self.feed(p.encode(bytes.fromhex('04445500')))
            elif m[0]==0x18:self.feed(p.encode(bytes.fromhex('041855')))
            else:await super().write_gatt_char(char,frame,response)

class Hourly(unittest.IsolatedAsyncioTestCase):
    async def test_one_link_no_clock_after_last(self):
        t=Transport();waits=[];displayed=[]
        async def delay(t):waits.append(t)
        frames=[board.render('6.8','°C',[0,200,255]),board.render('23.4102','SV',[0,200,255])]
        steps=board.sequence(frames,[255]*3,30,change_clock=False,restore=False)
        await link.batch(t,steps,lambda *args:displayed.append(args),delay=delay)
        self.assertEqual(waits,[30]);self.assertEqual(t.count,1);self.assertTrue(t.closed)
        self.assertEqual([x[0] for x in t.payloads],[0x44,0x44]);self.assertEqual(len(displayed),2)
    async def test_changed_color_first_only(self):
        t=Transport();steps=board.sequence([board.render(23.41,'SV',[0,200,255])],[255,210,0],30,change_clock=True,restore=False)
        await link.batch(t,steps,lambda *args:None)
        self.assertEqual(t.payloads,[board.clock([255,210,0]),steps[-1][0]])
        self.assertEqual(t.count,1);self.assertTrue(t.closed)
    async def test_offline_sync_only(self):
        t=Transport();stamp=bytes.fromhex('181814021d0c223804')
        steps=board.sequence([], [0,255,0],30,change_clock=True,restore=False,sync=lambda:stamp)
        await link.batch(t,steps,lambda *args:None)
        self.assertEqual(t.payloads,[stamp,board.clock([0,255,0])]);self.assertTrue(t.closed)
    async def test_failure_no_clock(self):
        t=Transport()
        async def fail(t):raise OSError('link lost')
        f=board.render(6.8,'°C',[0,200,255]);steps=board.sequence([f,f],[255]*3,30,change_clock=False,restore=False)
        with self.assertRaises(OSError):await link.batch(t,steps,lambda *a:None,delay=fail)
        self.assertEqual(t.payloads,[f[0]]);self.assertTrue(t.closed)
    def test_tracker(self):
        watch=board.Presence(True)
        self.assertIsNone(watch.sample(True,4));self.assertIsNone(watch.sample(True,32))
        self.assertEqual(watch.sample(True,121),'offline');self.assertIsNone(watch.sample(True,65))
        self.assertEqual(watch.sample(True,4),'online');self.assertIsNone(watch.sample(True,8))
        self.assertEqual(watch.sample(False,4),'offline');self.assertEqual(watch.sample(True,5),'online')
    def test_blueprint(self):
        from pathlib import Path
        text=Path('blueprints/automation/divoom_ble/infotafel.yaml').read_text('utf-8')
        self.assertIn('value: "0"',text);self.assertIn('restore: !input restore',text);self.assertNotIn('event: start',text)
