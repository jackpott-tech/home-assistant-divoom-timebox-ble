import sys,unittest
from pathlib import Path
sys.path.insert(0,'custom_components')
from divoom_ble import board

class Alarm(unittest.TestCase):
 def test_format(self):
    seen={}
    for status,expected in [('armed_away','AN'),('armed_night','AN'),('armed_home','AN'),('disarmed','AUS'),('arming','---'),('pending','---'),('disarming','---'),('triggered','!!!'),('unknown','?'),('unavailable','?'),(None,'?'),('unexpected','?')]:
        frame,text=board.render_alarm(status,'AL',[230,230,230]);self.assertEqual(text,expected)
        self.assertEqual(len(frame),187);self.assertEqual(frame[:5].hex(),'44000a0a04');self.assertTrue(any(frame[5:]))
        seen[text]=frame
    self.assertEqual(len(set(seen.values())),5)
 def test_animation(self):
    seq=[board.render(8.6,'°C',[255,136,0]),board.render(23.4,'SV',[0,200,255]),board.render_alarm('armed_away','AL',[240]*3)]
    self.assertEqual(len(board.animation(seq,30)),6)
 def test_manual(self):
    cache=board.SentFrames();s=[(b'test','AL',0)];c=[255]*3;cache.commit(s,c)
    self.assertFalse(cache.changed(s,c));self.assertTrue(cache.changed(s,c,force=True))
 def test_blueprint_button(self):
    bp=Path('blueprints/automation/divoom_ble/infotafel.yaml').read_text('utf-8');self.assertTrue('alarm_control_panel' in bp and 'divoom_ble_refresh' in bp and 'force:' in bp)
    self.assertFalse('alarm_control_panel.' in bp)
    code=Path('custom_components/divoom_ble/button.py').read_text('utf-8');self.assertIn('divoom_ble_refresh',code);self.assertNotIn('alarm_control_panel',code)
