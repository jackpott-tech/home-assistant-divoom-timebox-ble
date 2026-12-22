import unittest,sys
sys.path.insert(0,'custom_components')
from divoom_ble import board,link,protocol as p
from test_hourly import Transport

class AnimationDevice(Transport):
    async def write_gatt_char(self,char,frame,response):
        assert len(frame)<=20 and response
        for m in self.stream.feed(frame):
            self.payloads.append(m)
            if m[0]==0x49:self.feed(p.encode(bytes([4,73,85,m[5]])))
            else:raise AssertionError(m[0])

class Loop(unittest.IsolatedAsyncioTestCase):
    slides=[board.render(6.8,'°C',[0,200,255]),board.render(23.4102,'SV',[0,200,255])]
    async def test_native(self):
        t=AnimationDevice();steps=board.animation(self.slides,30);receipts=[]
        self.assertEqual(len(steps),4)
        for i,(m,_,wait) in enumerate(steps):
            self.assertEqual(wait,0);self.assertEqual(m[:7],bytes([73,0,10,10,4,i,150]))
            self.assertEqual(m[7:],self.slides[i//2][0][5:]);self.assertEqual(len(m),189)
            self.assertEqual(p.encode(m)[:3],bytes.fromhex('01bf00'))
        await link.batch(t,steps,lambda *a:receipts.append(a))
        self.assertTrue(t.closed);self.assertEqual(t.count,1);self.assertEqual(len(receipts),4)
    def test_limit(self):
        self.assertEqual(len(board.animation(self.slides*3,30)),12)
        with self.assertRaises(ValueError):board.animation(self.slides*4,30)
        self.assertEqual(len(board.animation(self.slides,8)),2)
    def test_cache(self):
        steps=board.animation(self.slides,30);cache=board.SentFrames()
        self.assertTrue(cache.changed(steps,[255]*3))
        cache.commit(steps,[255]*3)
        self.assertFalse(cache.changed(steps,[255]*3))
        self.assertTrue(cache.changed(steps,[255,210,0]))
        self.assertTrue(cache.changed(board.animation(self.slides,20),[255]*3))
        cache.clear();self.assertTrue(cache.changed(steps,[255]*3))
