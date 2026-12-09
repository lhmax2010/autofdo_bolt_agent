import sys,json,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
root=Path(__file__).resolve().parent.parent/'k4c-dec09-overlap'
sys.path.insert(0,str(root))
import observe as m, strata
class Tests(unittest.TestCase):
    def test_external_build_and_board_events(self):
        for event in ('build','other_sdb','disconnect','quiet'):
            proc=dict(pid=38,start=1,argv=['gbs','build'],cwd='/work',comm='gbs')
            with tempfile.TemporaryDirectory() as t,patch.object(m,'census',return_value=([proc] if event=='build' else [],[proc] if event=='other_sdb' else [])),patch.object(m,'sockets',return_value=[] if event=='disconnect' else ['14242']):
                d=Path(t); md=d/'A/measurement';md.mkdir(parents=True)
                with m.no_build(d/'host'):
                    if event in ('disconnect','other_sdb'):
                        with self.assertRaises(m.uidrule.TimedChange):
                            with m.measured_transport(md):pass
                    else:
                        with m.measured_transport(md):pass
                v=json.loads((md/'transport-observation.json').read_text())
                self.assertEqual(v['overlap'],event=='build')
    def test_strata(self):
        rows=[strata.classify(root,json.loads(p.read_text()),'K4c') for p in sorted(root.glob('formal/*/block.json'))]
        self.assertEqual(len(rows),9)
        self.assertTrue(all(x['group']=='无' for x in rows),rows)
    def test_target(self):
        self.assertTrue(m.targeted(['connect','192.168.108.26:26101']))
        self.assertFalse(m.targeted(['-s','192.168.108.13:26101','root','on']))
if __name__=='__main__':unittest.main()
