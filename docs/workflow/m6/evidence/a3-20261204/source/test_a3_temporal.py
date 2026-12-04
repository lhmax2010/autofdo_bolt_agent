import unittest
from a3_temporal import proftext, sequences

def event(name, ordinal=1, binding='EXACT', relative=0x23):
    return {'provider':'avcodec','run':ordinal,'process_ref':f'run-{ordinal}',
            'return_pc_elf_relative':relative,'callsite_elf_vaddr':0x21,'symbol':name,'binding':binding}

class ConversionTest(unittest.TestCase):
    def test_unique_names_first_entry_and_run_boundary(self):
        rows=[event('local.__uniq.17'),event('external'),event('external'), event('external',2)]
        traces, missing = sequences(rows,{'local.__uniq.42','external'},'avcodec')
        self.assertEqual(traces,[['local.__uniq.42','external'],['external']])
        self.assertFalse(missing)
        self.assertIn(':temporal_prof_traces\n2\n2\n1\nlocal.__uniq.42, external\n1\nexternal\n',proftext(traces))
    def test_ambiguity_and_thumb(self):
        traces, missing=sequences([event('x'),event('ok')],{'x.__uniq.1','x.__uniq.2','ok'},'avcodec')
        self.assertEqual((traces,missing),([['ok']],{'x':1}))
        with self.assertRaises(ValueError):
            sequences([event('ok',relative=0x31)],{'ok'},'avcodec')
if __name__=='__main__':
    unittest.main()
