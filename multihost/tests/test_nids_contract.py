"""Test the offline CNN Compose layout and isolation rules without starting services."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

class NIDSLayoutTests(unittest.TestCase):
    """Check service placement and mount boundaries in the rendered local CNN layout."""
    def test_render_isolates_datasets_and_replays(self):
        from nids_contract import render_layout, IMAGE_REPOSITORIES
        images={role:f'{repo}@sha256:'+str(i)*64 for i,(role,repo) in enumerate(IMAGE_REPOSITORIES.items())}
        locations=dict(code=Path('nids').resolve(),workspace=Path('data').resolve(),
                       pair=Path('pair').resolve(),bundle=Path('bundle').resolve(),
                       datasets={'a'*64:Path('one-source').resolve()})
        first=render_layout('iid','a'*32,images,locations)
        second=render_layout('iid','a'*32,dict(reversed(list(images.items()))),locations)
        self.assertEqual(json.dumps(first,sort_keys=True),json.dumps(second,sort_keys=True))
        self.assertEqual(set(first['services']),{'sn','sl-a','sl-b','controller','client-a','client-b'})
        self.assertTrue(first['networks']['lab']['internal'])
        for role in ('sn','sl-a','sl-b','controller'):
            self.assertFalse(any(m['target'].startswith('/input') for m in first['services'][role].get('volumes',[])))
        for role,peer in (('client-a','sl-a'),('client-b','sl-b')):
            svc=first['services'][role]
            self.assertIn('--skip-test',svc['command'])
            self.assertEqual(svc['command'][svc['command'].index('--peer-id')+1],peer)
            self.assertTrue(all(m['read_only'] for m in svc['volumes'] if m['target'].startswith('/input')))
            self.assertEqual([m['target'] for m in svc['volumes'] if not m['read_only']],['/evidence'])
        with self.assertRaisesRegex(ValueError,'OCI_ROLE_PIN'):
            render_layout('iid','a'*32,dict(images,sn=images['sl']),locations)

if __name__=='__main__':
    unittest.main()
