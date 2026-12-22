import unittest,sys
from datetime import date
sys.path.insert(0,'custom_components')
from divoom_ble import board as b, protocol as p

class Board(unittest.TestCase):
    def test_calendar(self):
        events=[dict(start='2030-12-29',summary='Gelbe Tonne')]
        for day in (22,26,27,28,29,30):
            self.assertEqual(b.pick(events,date(2030,12,day),2),'gelb' if 27<=day<=29 else None)
        self.assertEqual(b.pick([dict(start='2031-01-01',summary='Schwarze Tonne')],date(2030,12,30),2),'schwarz')
        self.assertEqual(b.pick(events+[dict(start='2030-12-28',summary='Blaue Tonne')],date(2030,12,27),2),'blau')
    def test_render(self):
        for value in ('0','-0.1','-17.8','6.8','25.8','-20','33.3','105'):
            data,shown=b.render(value,'°C',[255,180,5]);self.assertEqual(len(data),187)
            self.assertEqual(data[:5].hex(),'44000a0a04');self.assertEqual(p.Reader().feed(p.encode(data)),[data]);self.assertTrue(any(data[5:]))
        self.assertEqual(b.render('6.8','°C',[255,255,255])[1],'6.8')
        self.assertEqual(b.render('25.8','°C',[255,255,255])[1],'25.8')
        for v in ('unavailable','unknown','nan','invalid','inf'):
            with self.assertRaises(ValueError):b.render(v,'°C',[255,255,255])
    def test_clock(self):
        self.assertEqual(b.clock([255,200,0]).hex(),'450001ffc800')
        with self.assertRaises(ValueError):b.clock([-1,255,0])
