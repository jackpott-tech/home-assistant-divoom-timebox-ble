import json,unittest,ast,pathlib
root=pathlib.Path('custom_components/divoom_ble')
class Package(unittest.TestCase):
 def test_manifest(self):
    m=json.loads((root/'manifest.json').read_text('utf-8'));self.assertEqual(m['domain'],root.name);self.assertTrue(m['config_flow']);self.assertIn('bluetooth',m['dependencies'])
 def test_modules(self):
    for mod in ['__init__','board','cycle','config_flow','light','select','button','controller','link','protocol']:
        f=root/(mod+'.py');self.assertTrue(f.exists(),mod);ast.parse(f.read_text('utf-8'))
    text=''.join(p.read_text('utf-8') for p in root.glob('*.py'))
    for x in ('noise_psk','config_entries/disable','APIClient(','hci0','HASS_TOKEN'):self.assertNotIn(x,text)
