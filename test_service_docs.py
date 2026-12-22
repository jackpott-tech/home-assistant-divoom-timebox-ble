import unittest,pathlib
class ServiceDoc(unittest.TestCase):
 def test_description(self):
    p=pathlib.Path('custom_components/divoom_ble/services.yaml')
    self.assertTrue(p.exists())
    text=p.read_text('utf-8');self.assertIn('infoboard:',text)
    for key in ('display','outside','calendar_id','lead','seconds','accent','normal','blau','gelb','schwarz','extra','respect_manual'):
        self.assertIn('    '+key+':',text)
