"""Regression tests with synthetic examples of observed source layouts."""
import tempfile
import unittest
from pathlib import Path
from corpus_scan import screen_folder
from reference_context import embedded_context


class ContextTests(unittest.TestCase):
    def test_insert_nested_quote_and_resume(self):
        lines = ['The principal Act is amended by inserting the following section:', '',
                 '“Heading', '7. The “Fund” is governed by section 111 of this Act.',
                 'A further rule under section 17A of this Act.”.',
                 'A separate rule under section 2 of this Act.']
        self.assertEqual(embedded_context(lines), {i:'quoted_amendment_insertion' for i in (2,3,4)})

    def test_note(self):
        lines = ['A rule in section 1.', '*NOTE—see section 69 of the Example (Amendment) Act 2022 [Act A1649] which provides the following provision:', '',
                 'Saving and transitional provisions', '69. See section 5 of this Act.']
        self.assertEqual(embedded_context(lines), {i:'appended_amendment_note' for i in (2,3,4)})

    def test_ordinary_quote_not_an_insertion(self):
        self.assertEqual(embedded_context(['“Fund” means a fund under section 2.']), {})

    def test_pending_cancelled(self):
        self.assertEqual(embedded_context(['The Act is amended by inserting the following section:', '', 'No opening quote.', '“Fund” means something.']), {})

    def test_unclosed_quote_retained(self):
        self.assertEqual(embedded_context(['The Act is amended by substituting the following provision:', '“Text', 'See section 3 of this Act.']), {1:'quoted_amendment_insertion',2:'quoted_amendment_insertion'})

    def test_integrated_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); folder=root/'acts'/'2000'/'1-example'; folder.mkdir(parents=True)
            (folder/'s-001.md').write_text('# Section 1\n1. The principal Act is amended by inserting the following section:\n\n“See section 17A of this Act.”.\nSee section 2 of this Act.\n',encoding='utf-8')
            (folder/'s-002.md').write_text('# Section 2\n2. (Deleted).\n',encoding='utf-8')
            (folder/'s-003.md').write_text('# Section 3\n3. See section 2 of this Act.\n*NOTE—see section 69 of the Example (Amendment) Act 2022 [Act A1649] which provides the following provision:\n69. See section 5 of this Act; section 6 of this Act.\n',encoding='utf-8')
            report=screen_folder(folder,root)
            self.assertEqual(report['references']['embedded_context_unresolved'],3)
            self.assertEqual(report['references']['inactive_or_empty_target'],2)
            self.assertEqual({c['target'] for c in report['deferred_context']},{'17A','5','6'})
            self.assertEqual([c['target'] for c in report['candidates']],['2','2'])
            self.assertEqual(report['deferred_context'][0]['line'],4)
            self.assertNotIn('See section',str(report))


if __name__=='__main__':
    unittest.main(verbosity=2)
