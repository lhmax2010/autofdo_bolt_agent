"""Checks for a replacement profile runtime scoped to PGOGEN."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, call

from afdo_wf import pgo, pgo_frozen
from afdo_wf.common import GateError, sha256
from afdo_wf.pgo_live import InstrumentedPGO


class FrozenRuntime(unittest.TestCase):
    split={'common':{'repo_id':'original','frozen_packages':['base']},
           'pgogen':{'repo_id':'instrumented'},
           'runtime':{'evr':'22.1.8-1.6','installed_record':'runtime'}}

    def test_only_pgogen_gets_a_runtime_release(self):
        unit={'macros':{},'consume_macro':{'with_autofdo':'1'}}
        for name in (*pgo.VARIANTS,'BASE-r'):
            macros=pgo.macros(name,unit,{'afdo_diag':'1'},self.split)
            self.assertNotIn('with_pgo_deps',macros)
            self.assertEqual(macros.get('pgo_runtime_evr'),'22.1.8-1.6' if name=='PGOGEN' else None)

    def test_normal_pgo_rebuild_finishes_board_audit_after_host_audit(self):
        runner = InstrumentedPGO()
        audit = {'control': 'BASE'}
        final = {'control': 'BASE', 'deployments': {'BASE': 'accepted'}}
        calls = Mock()
        runner.pgo_rebuild_host = calls.host
        runner.pgo_rebuild_board = calls.board
        calls.host.return_value = audit
        calls.board.return_value = final
        self.assertEqual(runner.pgo_rebuild('out', 'store'), final)
        self.assertEqual(calls.mock_calls, [call.host('out', 'store'), call.board('out', 'store', audit)])

    def test_only_the_declared_installed_delta_is_normalized(self):
        base={'frozen_repo_id':'original','packages':['base']}
        candidate={'frozen_repo_id':'instrumented','packages':['runtime','base'],
                   'macros':{'with_pgogen':'1','pgo_runtime_evr':'22.1.8-1.6'}}
        self.assertEqual(pgo_frozen.pgogen_lock(base,candidate,self.split),
                         dict(base,macros={'with_pgogen':'1'}))
        candidate['packages'].append('extra')
        with self.assertRaisesRegex(GateError,'exceeds the approved'):
            pgo_frozen.pgogen_lock(base,candidate,self.split)

    def test_wrong_instrumented_repository_is_rejected(self):
        base={'frozen_repo_id':'original','packages':['base']}
        candidate={'frozen_repo_id':'unapproved','packages':['runtime','base'],'macros':{}}
        with self.assertRaisesRegex(GateError,'repository lock mismatch'):
            pgo_frozen.pgogen_lock(base,candidate,self.split)

    def test_only_the_new_exact_atexit_record_is_attributed(self):
        original=['GNU','original']
        exact=['GNU','known atexit object']
        unknown=['GNU','extra object']
        base={'commands':{'lib':[['clang'],original]}}
        generation={'commands':{'lib':[['clang'],original,exact,unknown]}}
        filtered,removed=pgo_frozen.linked_atexit_lock(base,generation,[original,exact])
        self.assertEqual(removed,{'lib':[exact]})
        self.assertEqual(filtered['commands']['lib'],[['clang'],original,unknown])
        self.assertIn(exact,generation['commands']['lib'])

    def test_architecture_specific_frozen_package_counts(self):
        cases = [('armv7l', 108, True), ('aarch64', 109, True), ('armv7l', 109, False)]
        for arch, count, valid in cases:
            with self.subTest(arch=arch, count=count), TemporaryDirectory() as temp:
                root = Path(temp)
                proof = root / 'raw-version.json'
                proof.write_text('{}')
                name = f'compiler-rt-22.1.8-1.6.{arch}'
                runtime = {'tier': 2, 'evr': '22.1.8-1.6', 'applies_to': ['PGOGEN'],
                           'sha256': sha256(proof), 'installed_record': f'{name} {sha256(proof)}',
                           'verification_path': str(proof), 'verification_sha256': sha256(proof)}
                split = {'runtime': runtime}
                packages = {f'package-{i}.rpm': str(i) for i in range(count)}
                for stage in ('common', 'pgogen'):
                    repo = root / stage
                    metadata = repo / 'repodata' / 'repomd.xml'
                    metadata.parent.mkdir(parents=True)
                    metadata.write_text('<repomd/>')
                    conf = repo / 'resolved.conf'
                    conf.write_text('arch = ' + arch)
                    contents = dict(packages)
                    if stage == 'pgogen':
                        contents[f'{name}.rpm'] = '{}'
                    entries, installed = [], []
                    for rpm_name, data in contents.items():
                        rpm = repo / rpm_name
                        rpm.write_text(data)
                        digest = sha256(rpm)
                        final = rpm.rename(repo / (digest + '.rpm'))
                        entries.append(dict(name=rpm_name, file=final.name, sha256=digest))
                        installed.append(rpm_name.removesuffix('.rpm') + ' ' + digest)
                    manifest = dict(packages=entries, buildconf_sha256=sha256(conf))
                    if stage == 'pgogen':
                        manifest['pgo_runtime_deviation'] = runtime
                    lock = repo / 'manifest.json'
                    lock.write_text(json.dumps(manifest))
                    split[stage] = dict(repo=str(repo), repo_id=sha256(lock), buildconf=str(conf),
                                        repomd_sha256=sha256(metadata), frozen_packages=installed)
                if valid:
                    self.assertTrue(pgo_frozen.verify(split, root, arch))
                else:
                    with self.assertRaisesRegex(GateError, 'only the declared compiler-rt'):
                        pgo_frozen.verify(split, root, arch)
