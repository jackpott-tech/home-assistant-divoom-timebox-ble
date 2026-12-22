import unittest,sys
from datetime import datetime
sys.path.insert(0,'custom_components')
from divoom_ble import protocol as p

class ProtocolTest(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(p.encode(p.CLOCK).hex(),'010500450003044b0002')
        self.assertEqual(p.stamp(datetime(2024,2,29,12,34,56)).hex(),'181814021d0c223804')
    def test_real_responses(self):
        r=p.Reader()
        for rgb,raw in [((255,0,0),'011c0004465503050004ff00003c0305640304ed6b00ffffffff0000ffffff00b40a02'),((0,255,0),'011c000446550305000400ff003c0305640304ed6b00ffffffff0000ffffff00b40a02'),((0,0,255),'011c00044655030500040000ff3c0305640304ed6b00ffffffff0000ffffff00b40a02')]:
            b=bytes.fromhex(raw)
            self.assertEqual(r.feed(b[:8]),[])
            self.assertEqual(p.view(r.feed(b[8:])[0]),('Licht',rgb,60))
            self.assertEqual(p.solid(rgb,60),b'\x45\x02'+bytes(rgb)+bytes([60,0]))
        self.assertEqual(p.view(r.feed(bytes.fromhex('011c000446550000040000ff3c03056403044b0015ffffffff0000ffffff00ba0902'))[0])[0],'Uhr')
    def test_integrity(self):
        r=p.Reader(); ok=bytes.fromhex('010500041855760002')
        self.assertEqual(r.feed(b'HELLO'+ok[:-3]+b'\x00\x00\x02'+ok+ok),[bytes.fromhex('041855')]*2)
        for i in range(256):
            m=p.solid((1,2,i),60);self.assertEqual(r.feed(p.encode(m)),[m])
        with self.assertRaises(ValueError):p.view(b'\x04\x46\x55')
        with self.assertRaises(ValueError):p.solid((0,0,255),101)
