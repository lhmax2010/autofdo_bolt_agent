import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from afdo_wf.common import GateError
from afdo_wf.host_build import BuildCoordination
from afdo_wf.launch_layout import (
    Function, Text, count_differences, inspect_elf, kendall_address_tau, measure, parse_trace, symbolize, temporal_names,
)


WORKFLOW = Path(__file__).resolve().parents[1]
RUNTIME = WORKFLOW / 'packages/ffmpeg/build/m6_entry_runtime.c'


class CacheProbe(unittest.TestCase):
    @unittest.skipUnless(shutil.which('cc'), 'host C compiler unavailable')
    def test_private_file_residency_and_wrapper_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            probe = directory / 'm6-cache'
            fixture = directory / 'private-dso'
            page_size = os.sysconf('SC_PAGE_SIZE')
            with fixture.open('wb') as file:
                file.write(b'\x01' * (page_size * 8))
                file.flush()
                os.fsync(file.fileno())
            subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                            str(WORKFLOW / 'board/m6_cache_probe.c'), '-o', str(probe)], check=True)

            def resident(mode, *pages):
                result = subprocess.check_output([str(probe), mode, str(fixture), *pages], text=True)
                bitmap = re.search(r'^resident_pages=(.*)$', result, re.M)[1]
                return {int(page) for page in bitmap.split(',') if page}

            self.assertEqual(resident('hot'), set(range(8)))
            self.assertEqual(resident('cold'), set())
            self.assertIn(4, resident('touch', '4'))
            result = subprocess.run([str(probe), 'run', '/bin/sh', '-c', 'exit 17'],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 17)
            self.assertRegex(result.stderr, r'M6_TIMING pid=[0-9]+ elapsed_ns=[1-9][0-9]* major_faults=[0-9]+ status=17')


class LaunchLayout(unittest.TestCase):
    def setUp(self):
        self.text = Text('abcdef', 0x1000, 0x40000, True, (
            Function('alpha', 0x1000, 8),
            Function('alias', 0x1000, 8),
            Function('gap', 0x10ff, 2),
            Function('beta', 0x1ffe, 4),
            Function('gamma', 0x10000, 4),
        ))

    def test_thumb_return_pc_and_build_id(self):
        records = [('unknown', 0x1001), ('abcdef', 0x1005), ('abcdef', 0x2003),
                   ('abcdef', 0x1005)]
        self.assertEqual(symbolize(records, {'dso': self.text})['dso'], [
            {'address': 0x1000, 'aliases': ('alias', 'alpha')},
            {'address': 0x1ffe, 'aliases': ('beta',)},
        ])
        with self.assertRaises(GateError):
            symbolize([('abcdef', 0x1011)], {'dso': self.text})

    def test_page_and_window_counts_include_whole_functions(self):
        m = measure(self.text, ['alpha', 'beta', 'gamma', 'absent'], ordered=True)
        self.assertEqual((m['matched'], m['total'], m['match_rate']), (3, 4, 0.75))
        self.assertEqual(m['windows'], {'4096': 3, '65536': 2, '131072': 1})
        self.assertEqual(m['span'], [0x1000, 0x10004])
        self.assertEqual(m['address_span'], 0xf004)
        self.assertEqual(m['non_target_bytes'], 2)
        self.assertFalse(m['contiguous_at_front'])
        self.assertEqual(m['kendall_tau'], 1)
        self.assertTrue(measure(self.text, ['alpha'])['contiguous_at_front'])

    def test_kendall_handles_equal_addresses(self):
        self.assertAlmostEqual(kendall_address_tau([1, 1, 2]), (2/3)**0.5)
        self.assertEqual(kendall_address_tau([3, 2, 1]), -1)
        self.assertIsNone(kendall_address_tau([3, 3]))

    def test_ambiguous_or_unsized_qualified_names_hide_model(self):
        text = Text('abcd', 0, 50, False, (Function('x', 1, 4),
                                         Function('x', 9, 4), Function('y', 25, 0)))
        m = measure(text, ['x', 'y'], ordered=True)
        self.assertEqual(m['matched'], 2)
        self.assertEqual(m['ambiguous_names'], ['x'])
        self.assertEqual(m['zero_sized'], ['y'])
        self.assertIsNone(m['windows'])

    def test_counts_compare_every_name_hash_and_counter(self):
        plain = ('Counters:\n  f:\n    Hash: 0x1337\n    Counters: 2\n'
                 '    Block counts: [1, 4]\nFunctions shown: 1\n')
        changed = plain.replace('[1, 4]', '[1, 5]')
        self.assertTrue(count_differences(plain, plain)['equal'])
        self.assertEqual(count_differences(plain, changed)['differences'][0]['temporal'], (1, 5))
        with self.assertRaises(GateError):
            count_differences(plain, changed.replace('shown: 1','shown: 2'))

    def test_temporal_names_use_llvm_elf_root_symbol(self):
        trace = ('Temporal Profile Traces (samples=1 seen=1):\n'
                 '  Temporal Profile Trace 0 (weight=1 count=3):\n'
                 '    f\n    file.c;g.llvm.83\n    h.__uniq.1.Tgm\n')
        self.assertEqual(temporal_names(trace), ['f', 'g', 'h'])
        with self.assertRaises(GateError):
            temporal_names(trace.replace('count=3','count=4'))

    def test_resource_wait_limited_without_changing_default(self):
        coordination = BuildCoordination(Path('lock'), Path('receipt'), 'm6', 'build', 'BASE', resource_limit=7200)
        self.assertEqual(coordination.record['limits_seconds']['resources'], 7200)
        default = BuildCoordination(Path('lock'), Path('receipt'), 'test', 'build', 'BASE')
        self.assertEqual(default.record['limits_seconds']['resources'], 10800)
        with self.assertRaises(GateError):
            BuildCoordination(Path('lock'), Path('receipt'), 'm6', 'build', 'BASE', resource_limit=10801)

    def test_trace_rejects_overflow_incomplete_and_invalid_identity(self):
        base = WORKFLOW.parent / 'temp'
        base.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as folder:
            path = Path(folder) / 'trace.tsv'
            for text in ('M6-entry-v1\t1\t1\n',
                         'M6-entry-v1\t1\t0\n0\tff\t10\n',
                         'M6-entry-v1\t1\t0\n0\tfff\t10\nEND\t0\n',
                         'M6-entry-v1\t1\t0\n0\tff\t-10\nEND\t0\n'):
                path.write_text(text)
                with self.assertRaises(GateError):
                    parse_trace(path)

    def test_runtime_threads_and_pie_build_id(self):
        base = WORKFLOW.parent / 'temp'
        base.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as folder:
            root = Path(folder)
            test = root / 'test.c'
            test.write_text(r"""
#include <pthread.h>
#include <stdatomic.h>
extern void __cyg_profile_func_enter_bare(void);
static atomic_int calls;
__attribute__((noinline)) static void first(void) {
    __cyg_profile_func_enter_bare();
    ++calls;
}
__attribute__((noinline)) static void second(void) {
    __cyg_profile_func_enter_bare();
    calls += 2;
}
static void *repeat(void *data) {
    (void)data;
    for (int i = 0; i < 250; ++i) {
        first();
        second();
    }
    return 0;
}
int main(void) {
    pthread_t threads[6];
    first();
    second();
    for (int i = 0; i < 6; ++i)
        if (pthread_create(&threads[i], 0, repeat, 0)) return 1;
    for (int i = 0; i < 6; ++i)
        if (pthread_join(threads[i], 0)) return 2;
    return calls == 4503 ? 0 : 3;
}
""")
            env = {**os.environ, 'AFDO_M6_ENTRY_LOG': str(root/'trace'), 'TMPDIR': str(root)}
            target = root/'fixture'
            subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-Wl,--build-id=sha1', '-fPIE', '-pie', str(test),
                            str(RUNTIME), '-pthread', '-ldl', '-o', str(target)], env=env, check=True)
            subprocess.run([str(target)], env=env, check=True)
            text = inspect_elf(target)
            trace = parse_trace(root/'trace')
            self.assertEqual(len(trace), 2)
            self.assertEqual({key for key, _ in trace}, {text.build_id})
            self.assertEqual([row['aliases'] for row in symbolize(trace, {'exe': text})['exe']],
                             [('first',), ('second',)])


class TemporalFunctionOrderTests(unittest.TestCase):
    def test_parse_llvm_profile_order_metadata(self):
        from afdo_wf import launch_layout

        raw = '# Ordered 3 functions\n# ffmpeg.c\nopen\n# filter.c\nfilter\nclose\n'
        self.assertEqual(launch_layout.parse_function_order(raw), ['open', 'filter', 'close'])
        with self.assertRaises(ValueError):
            launch_layout.parse_function_order(raw.replace('3 functions', '4 functions'))

    def test_partition_without_losing_unresolved_or_folded_names(self):
        from afdo_wf import launch_layout as layout

        def functions(*names):
            rows = tuple(layout.Function(name, 0x1000 + 4*i, 4) for i, name in enumerate(names))
            return layout.Text('test', 0x1000, 64, True, rows)

        traced = {'codec': functions('open', 'same', 'lost', 'close'),
                  'util': functions('same', 'filter')}
        baseline = {'codec': functions('open.llvm.42', 'same', 'close'),
                    'util': functions('same', 'filter.llvm.43', 'filter.llvm.44')}
        names = ['open', 'same', 'unknown', 'filter', 'open.Tgm', 'lost', 'close']
        lists, evidence = layout.partition_function_order(names, traced, baseline)
        self.assertEqual(lists, {'codec': ['open.llvm.42', 'same', 'lost', 'close'],
                                 'util': ['same', 'filter']})
        self.assertEqual(list(evidence[1]['targets']), ['codec', 'util'])
        self.assertEqual(evidence[2]['targets'], {})
        self.assertFalse(evidence[3]['targets']['util']['baseline_match'])
        self.assertTrue(evidence[4]['targets']['codec']['duplicate'])


class V02LaunchMetrics(unittest.TestCase):
    def test_identical_local_name_stays_in_its_provider(self):
        from afdo_wf import launch_layout as layout

        loads = (layout.Load(0x8000, 0x1000, 0x3000, 'RE'),)
        a = layout.Text('a', 0x8000, 0x2000, True, (Function('local', 0x8ffc, 8),), loads)
        b = layout.Text('b', 0x8000, 0x2000, True, (Function('local', 0x9000, 16),), loads)
        metrics = {'codec':layout.run_footprints(a,[('local',), ()],['local']),
                   'format':layout.run_footprints(b,[(), ()],[])}
        first = metrics['codec']['runs'][0]
        self.assertEqual(first['file_ranges'], [(0x1ffc, 0x2004)])
        self.assertEqual(first['windows']['4096'], 2)
        self.assertEqual(first['windows']['65536'], 17/16)
        self.assertEqual(len(first['phase_64k']), 16)
        self.assertEqual(metrics['codec']['runs'][1]['working_bytes'], 0)
        self.assertEqual(metrics['codec']['union']['working_bytes'], 8)
        self.assertEqual(metrics['format']['union']['working_bytes'], 0)

    def test_one_small_match_is_not_high_workset_coverage(self):
        from afdo_wf import launch_layout as layout

        text = layout.Text('a', 0x1000, 0x200, False, (
            Function('tiny',0x1000,4), Function('large',0x1004,396),
        ), (layout.Load(0x1000,0,0x200,'RE'),))
        result = layout.provider_metrics(text,['tiny','large'],['tiny'],trace_observed=['tiny','large'])
        self.assertEqual(result['name_existence_rate'], 1)
        self.assertEqual(result['startup_byte_coverage'], 0.01)
        self.assertEqual(result['incidental_bytes'], 0)

    def test_bp_keeps_all_copies_and_counts_incidental_bytes(self):
        from afdo_wf import launch_layout as layout

        text = layout.Text('a', 0x1000, 0x200, True, (
            Function('same.__uniq.1',0x1000,4), Function('same.__uniq.2',0x1004,12),
            Function('other',0x1010,4), Function('later',0x1014,20),
        ), (layout.Load(0x1000,0,0x200,'RE'),))
        result = layout.provider_metrics(text,['same.__uniq.1','later'],['same','later'],bp=True)
        self.assertEqual(result['ranking']['ambiguous'], {'same':[0x1000,0x1004]})
        self.assertEqual(result['startup_bytes_in_front'], 4)
        self.assertEqual(result['front_sorted_bytes'], 16)
        self.assertEqual(result['incidental_bytes'], 12)
        self.assertEqual(result['unranked_function_bytes_in_sorted_span'], 4)
        self.assertIsNone(result['kendall_tau'])

    def test_runtime_footer_records_calls_after_sealing(self):
        from afdo_wf import launch_layout as layout

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root/'late.c'
            source.write_text(f'''
#define _GNU_SOURCE
#include <stdio.h>
static FILE *open_trace(const char *path, const char *mode);
#define fopen open_trace
#include "{RUNTIME}"
#undef fopen
static FILE *open_trace(const char *path, const char *mode) {{
    __cyg_profile_func_enter_bare();
    return fopen(path, mode);
}}
int main(void) {{
    write_trace();
    return 0;
}}
''')
            target = root/'late'
            subprocess.run(['cc','-std=c11','-O2','-Wl,--build-id=sha1',str(source),'-ldl','-o',str(target)], check=True)
            path = root/'entry.tsv'
            subprocess.run([str(target)],env={**os.environ,'AFDO_M6_ENTRY_LOG':str(path)},check=True)
            trace = layout.entry_trace(path)
            self.assertEqual(trace['late'],1)
            self.assertEqual(trace['records'],[])


    def test_qemu_uses_explicit_cpu_and_guest_feature_snapshot(self):
        from afdo_wf import launch_layout as layout

        args = layout.qemu_startup_command('qemu-arm','root','ffmpeg','libs','cpu.log',['-i','fixture'],
                                           cpu='cortex-a15',entry_log='entry.log',profile_pattern='%m-%p.profraw')
        self.assertEqual(args[:5],['qemu-arm','-cpu','cortex-a15','-L','root'])
        self.assertIn('AFDO_M6_CPU_LOG=cpu.log',args)
        self.assertIn('LLVM_PROFILE_FILE=%m-%p.profraw',args)
        self.assertEqual(args[-5:],['ffmpeg','-threads','1','-i','fixture'])
        with self.assertRaisesRegex(ValueError,'override'):
            layout.qemu_startup_command('qemu-arm','root','ffmpeg','libs','cpu.log',['-threads:v','2'],cpu='max')
        with tempfile.TemporaryDirectory() as temp:
            snapshot = Path(temp)/'cpu.log'
            snapshot.write_text('av_get_cpu_flags=0x03\nHWCAP=0x400\nHWCAP2=0x8\n')
            self.assertEqual(layout.qemu_cpu_snapshot(snapshot),dict(av_get_cpu_flags=3,HWCAP=1024,HWCAP2=8))
            snapshot.write_text('av_get_cpu_flags=0x03\nHWCAP=0x400\n')
            with self.assertRaisesRegex(ValueError,'incomplete'):
                layout.qemu_cpu_snapshot(snapshot)


    def test_frozen_raw_inputs_are_owned_by_binary_id(self):
        from afdo_wf import launch_layout as layout

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, b = root/'a.raw', root/'b.raw'
            for input in (a, b):
                input.write_text('same local name')
            text = dict(codec=layout.Text('aa',0,0,True,()), format=layout.Text('bb',0,0,True,()))
            ids = {a:['aa'], b:['bb']}
            receipt, = layout.freeze_temporal_providers([[b,a]],text,ids.__getitem__)
            self.assertEqual(receipt['providers']['codec']['path'],str(a))
            self.assertEqual(receipt['providers']['format']['path'],str(b))
            ids[a] = ['aa','bb']
            with self.assertRaisesRegex(ValueError,'multiple providers'):
                layout.freeze_temporal_providers([[a,b]],text,ids.__getitem__)


    def test_qemu_gate_uses_full_mask_and_preferred_order(self):
        from afdo_wf import launch_layout as layout

        cpuinfo = ('Features: half thumb fastmult vfp edsp neon vfpv3 tls vfpv4 idiva idivt vfpd32 lpae evtstrm crc32\n'
                   'CPU part: 0xd08\n') * 4
        config = ''.join(f'#define HAVE_{name}_{kind} 1\n'
                         for name in ('ARMV5TE','ARMV6','ARMV6T2','VFP','VFPV3','NEON')
                         for kind in ('EXTERNAL','INLINE'))
        expected = layout.rpi4_ffmpeg_cpu_mask(cpuinfo,config)
        self.assertEqual(expected['mask'],0x3f)
        both = {'max':{'av_get_cpu_flags':0x3f},'cortex-a15':{'av_get_cpu_flags':0x3f}}
        self.assertEqual(layout.eligible_qemu_cpu(0x3f,both),'cortex-a15')
        both['cortex-a15']['av_get_cpu_flags'] = 0xbf
        self.assertEqual(layout.eligible_qemu_cpu(0x3f,both),'max')
        both['max']['av_get_cpu_flags'] = 0x3e
        self.assertIsNone(layout.eligible_qemu_cpu(0x3f,both))


if __name__ == '__main__':
    unittest.main()
