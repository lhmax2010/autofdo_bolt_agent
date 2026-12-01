import os
from pathlib import Path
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


if __name__ == '__main__':
    unittest.main()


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
