"""Reproduced stability defects and bounded combinations of existing features."""
import unittest

from nirvana.assistance import assist
from nirvana.compiler import compile_ir
from nirvana.diagnostics import NirvanaError
from test_m3 import LuauHostMixin, LUAU, COMPILER


class OvernightDiagnosticsTests(unittest.TestCase):
    def test_typed_function_suggestions_keep_spelling_and_compatible_results(self):
        prefix='''create a function called doubleNumber that takes number called x and gives back number
return x*2
end
create a function called openDoor
end
create a function called receiveNumber that takes number called x
end
'''
        labels=[c['label'] for c in assist(prefix+'run the function called receiveNumber with ')['completions']]
        self.assertIn('doubleNumber(',labels)
        self.assertNotIn('doublenumber(',labels)
        self.assertNotIn('openDoor(',labels)

    def test_variable_correction_does_not_edit_identical_quoted_text(self):
        source='remember health as "okay"\nshow "healt" .. healt # healt'
        result=assist(source)
        d=result['diagnostics'][0]
        self.assertEqual((d['start'],d['end']),(source.index(' .. ')+4,source.index(' #')))
        correction=next(c for c in d['corrections'] if c['label']=='health')
        fixed=source[:correction['start']]+correction['insert_text']+source[correction['end']:]
        self.assertEqual(fixed,'remember health as "okay"\nshow "healt" .. health # healt')
        compile_ir(fixed)

    def test_variable_ranges_skip_command_words_and_declaration_names(self):
        for source,expected in [('show show',(5,9)),('remember missing as missing',(20,27)),('show Missing',(5,12)),('show 1e3 + e3',(11,13))]:
            with self.subTest(source=source):
                d=assist(source)['diagnostics'][0]
                self.assertEqual((d['start'],d['end']),expected)

    def test_compact_call_variable_range_skips_the_function_identifier(self):
        prefix='function f with number x returns number\nreturn x\nend\n'
        for call in ('f(f)','f ( f )'):
            source=prefix+call
            d=assist(source)['diagnostics'][0]
            start=len(prefix)+call.rindex('f')
            self.assertEqual((d['start'],d['end']),(start,start+1))


@unittest.skipUnless(LUAU.is_file() and COMPILER.is_file(), 'Official Luau toolchain unavailable')
class OvernightRuntimeTests(LuauHostMixin, unittest.TestCase):
    def test_count_start_function_is_evaluated_once_before_stop(self):
        self.run_luau('''remember calls as 0
remember iterations as 0
function nextStart with none returns number
increase calls by 1
return calls
end
count i from nextStart() to 3
increase iterations by 1
end''', 'assert(_nv_v1==1 and _nv_v2==3 and #warnings==0,"count start was evaluated more than once")')

    def test_count_nested_start_expression_and_stop_run_once_in_order(self):
        self.run_luau('''remember calls as 0
remember iterations as 0
function nextValue with none returns number
increase calls by 1
return calls
end
count i from nextValue()+1 to nextValue()+2
increase iterations by 1
end''', 'assert(_nv_v1==2 and _nv_v2==3 and #warnings==0)')

    def test_generic_nil_list_entries_fail_instead_of_truncating(self):
        # A generic value result can be nil, even though a literal nil entry is
        # rejected statically. Test every position, including the trailing slot.
        for entries in ('nothing(),2,3', '1,nothing(),3', '1,2,nothing()', 'nothing()'):
            with self.subTest(entries=entries):
                self.run_luau('''function nothing with none returns value
return nil
end
create a part named pad
when player touches pad
remember xs as ['''+entries+''']
show length of xs
end''', 'local a,_,_,hit=makePlayer();objects[1].Touched:Fire(hit);assert(#warnings==1 and string.find(warnings[1],"nil",1,true),"nil list entry must be rejected")')

    def test_generic_false_list_entries_keep_all_slots(self):
        self.run_luau('''function booleanValue with none returns value
return false
end
remember xs as [1,booleanValue(),3]
show length of xs''', 'assert(_nv_v1[1]==1 and _nv_v1[2]==false and _nv_v1[3]==3 and #warnings==0)')
