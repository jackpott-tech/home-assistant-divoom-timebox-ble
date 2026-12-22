import unittest,sys
sys.path.insert(0,'custom_components')
from divoom_ble import link, board, protocol as p
from test_link import Replay

class Cycle(unittest.IsolatedAsyncioTestCase):
    async def test_clock_report(self):
        c=Replay(); report={}; result=await link.exchange(c,board.clock([75,0,21]),report=report)
        self.assertEqual(result[0],'Uhr'); self.assertEqual(report['view'][:8],'04465500')
    async def test_restore(self):
        called=[]
        async def send(action,data):
            called.append(action)
            if action=='image':raise OSError('radio')
        with self.assertRaises(OSError):await board.play(send,[(b'frame','6.8')],(255,255,255),1)
        self.assertEqual(called,['image','clock'])
