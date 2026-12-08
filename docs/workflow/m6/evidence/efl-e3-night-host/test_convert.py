import unittest
from convert import ir_name,text_profile
class Identity(unittest.TestCase):
 def test_local_forms(self):
    for n in ['helper','helper.cold','helper.llvm.439','_ZL16_efl_ui_test.__uniq.123']:
        self.assertEqual(ir_name(n,'LOCAL','a.c'),'a.c;'+n)
    self.assertNotEqual(ir_name('helper','LOCAL','a.c'),ir_name('helper','LOCAL','b.c'))
 def test_global_hidden_alias(self):
    for n in ['elm_button_add','_efl_class_get','linked_alias']:
        self.assertEqual(ir_name(n,'GLOBAL','a.c'),n)
 def test_mapping_not_callable(self):
    for n in ['$t','$d.1','$a']:
        with self.assertRaises(ValueError):ir_name(n,'LOCAL','a.c')
    with self.assertRaises(ValueError):ir_name('f','LOCAL','')
 def test_boundaries(self):
    s=text_profile([['a.c;fn','g'],['b.c;fn','g']])
    self.assertIn('1\na.c;fn, g\n1\nb.c;fn, g\n',s)
if __name__=='__main__':unittest.main()
