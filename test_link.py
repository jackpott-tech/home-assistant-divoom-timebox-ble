"""Offline replay of captured notifications, not a radio test."""
import asyncio, unittest, sys
from types import SimpleNamespace as NS
sys.path.insert(0,'custom_components')
from divoom_ble import link, protocol as p


class Replay:
    def __init__(self):
        self.closed = False
        self.services = self
        self.frames = []
    async def connect(self, pair): assert not pair
    async def disconnect(self): self.closed = True
    def get_characteristic(self, uid):return NS(uuid=uid,service_uuid=p.SERVICE)
    async def start_notify(self, char, cb):
        assert char.uuid==p.RX
        self.feed=cb
    async def stop_notify(self, char):pass
    async def write_gatt_char(self, char, frame, response):
        assert response and char.uuid==p.TX
        self.frames.append(frame)
        self.feed(bytes.fromhex('01060004455500a40002'))
        self.feed(bytes.fromhex('011c000446550000040000ff3c03056403044b0015ffffffff0000ffffff00ba0902'))


class TestLink(unittest.IsolatedAsyncioTestCase):
    async def test_clock(self):
        c=Replay();v=await link.exchange(c,p.CLOCK)
        self.assertEqual(v[0],'Uhr');self.assertTrue(c.closed)
        self.assertEqual(c.frames,[p.encode(p.CLOCK),p.encode(p.VIEW)])
    async def test_wrong_mode(self):
        c=Replay()
        with self.assertRaises(ValueError):await link.exchange(c,p.TEMP)
        self.assertTrue(c.closed)
    async def test_missing_ack(self):
        c=Replay();c.write_gatt_char=self.fail_write
        with self.assertRaises(OSError):await link.exchange(c,p.CLOCK)
        self.assertTrue(c.closed)
    async def fail_write(self,*a,**kw): raise OSError('link lost')
    def test_require_exact_proxy(self):
        d=NS(ble_device=NS(details={'source':'REMOTE'}),scanner=NS(source='REMOTE',connector=object()))
        self.assertIs(link.choose([d],'REMOTE'),d)
        self.assertIsNone(link.choose([d],'LOCAL'))
        d.ble_device.details={};self.assertIsNone(link.choose([d],'REMOTE'))
