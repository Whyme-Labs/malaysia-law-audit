"""Independent regression checks for the finite model and Lean generator."""
import json, subprocess, tempfile, unittest, hashlib
from dataclasses import replace
from datetime import date
from pathlib import Path
from legislative_ir import Expr, Model, Mode, Scope

MODEL = Path(__file__).parent/'formal'/'model.json'

class IRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = Model.load(MODEL)
        cls.claims = cls.m.claim_report()

    def test_claims(self):
        self.assertEqual(len(self.claims),8)
        self.assertTrue(all(c['passed'] for c in self.claims))
        self.assertTrue(all(c['worlds']==8192 for c in self.claims))
        self.assertEqual([c['true'] for c in self.claims],[8192]*5+[1024]*3)

    def test_baseline_controls(self):
        a=self.m.assess('2026-12-09','MY'); b=self.m.assess('2026-12-09','MY',synthetic=True)
        self.assertEqual(len(a['rules']),7); self.assertEqual(a['overlaps'],[])
        self.assertEqual(len(b['overlaps']),2)
        self.assertTrue(all(x['kind']=='hard_conflict' and x['count']==1024 for x in b['overlaps']))

    def test_unknown_not_false(self):
        f={'pdpa_applicable':True,'breach_believed':True}
        r=self.m.assess('2026-12-09','MY',f)['rules']
        self.assertEqual(r['breach_commissioner'],'certain'); self.assertEqual(r['breach_subject'],'possible')
        for harm,expected in [(False,'none'),(True,'certain'),(None,'possible')]:
            self.assertEqual(self.m.assess('2026-12-09','MY',{**f,'significant_harm':harm})['rules']['breach_subject'],expected)

    def test_permission_is_not_a_duty(self):
        permission=next(r for r in self.m.rules if r.id=='portability_request')
        prohibition=replace(permission,id='synthetic_permission_prohibition',mode=Mode.MUST_NOT)
        m=replace(self.m,rules=(permission,prohibition))
        self.assertEqual(m.assess('2026-12-09','MY')['overlaps'][0]['kind'],'permission_overlap')

    def test_exception(self):
        f={'osha_applicable':True,'installed_27c':True}
        for cert,s in [(True,'none'),(False,'certain'),(None,'possible')]:
            self.assertEqual(self.m.assess('2026-12-09','MY',{**f,'valid_certificate':cert})['rules']['plant_no_uncertified_operation'],s)
        f={'osha_applicable':True,'prescribed_plant':True,'special_approved':True}
        r=self.m.assess('2026-12-09','MY',f)['rules']
        self.assertEqual(r['plant_regular_inspection'],'none'); self.assertEqual(r['plant_special_inspection'],'certain')

    def test_scope(self):
        for d,j in [(None,'MY'),('2026-12-09',None),('2026-12-09','unknown'),('2026-12-10','MY')]:
            with self.assertRaises(ValueError):self.m.assess(d,j)
        s=Scope(date(2025,1,1),date(2026,1,1),('MY',))
        self.assertTrue(s.contains(date(2025,1,1),'MY')); self.assertFalse(s.contains(date(2026,1,1),'MY')); self.assertFalse(s.contains(date(2025,1,1),'other'))
        r=self.m.assess('2025-05-31','MY')['rules']; self.assertEqual(r['breach_commissioner'],'none'); self.assertEqual(r['portability_request'],'none')

    def test_inconsistent_facts(self):
        m=replace(self.m,constraints=(Expr.parse(False,self.m.atoms),))
        self.assertEqual(m.assess('2026-12-09','MY')['status'],'inconsistent_facts')
        with self.assertRaises(ValueError):m.claim_report()

    def test_strict_facts_and_formula(self):
        for f in [{'typo':True},{'pdpa_applicable':1}]:
            with self.assertRaises(ValueError):list(self.m.worlds(f))
        for e in ['typo',{'all':[]},{'and':['pdpa_applicable']},1]:
            with self.assertRaises(ValueError):Expr.parse(e,self.m.atoms)
        expr=Expr.parse({'any':['pdpa_applicable',{'not':'breach_believed'}]},self.m.atoms)
        self.assertEqual(expr.names(),{'pdpa_applicable','breach_believed'})
        self.assertFalse(expr.eval({'pdpa_applicable':False,'breach_believed':True}))

    def test_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);subprocess.run(['git','init','-q',tmp],check=True)
            (p/'s.md').write_bytes(b'Example\n')
            subprocess.run(['git','-C',tmp,'add','s.md'],check=True)
            subprocess.run(['git','-C',tmp,'-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','fixture'],check=True)
            rev=subprocess.check_output(['git','-C',tmp,'rev-parse','HEAD'],text=True).strip()
            raw=(p/'s.md').read_bytes(); sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            r=replace(self.m.rules[0],source={'path':'s.md','blob':sha,'lines':[1,1]});m=replace(self.m,revision=rev,rules=(r,))
            self.assertEqual(m.verify_sources(p),{'s.md':sha})
            (p/'s.md').write_bytes(b'Changed\n')
            with self.assertRaises(ValueError):m.verify_sources(p)

    def test_lean_generation(self):
        lean=self.m.lean(self.claims)
        self.assertEqual(lean,(Path(__file__).parent/'formal'/'Generated.lean').read_text())
        self.assertEqual(lean.count(' : (worlds'),16)
        self.assertNotIn('sorry',lean); self.assertNotIn('axiom ',lean)
        self.assertIn('assignments 6',lean); self.assertNotIn('assignments 13',lean)
        rules=[line for line in lean.splitlines() if line.startswith('def r') and ': Rule := {' in line]
        self.assertEqual(len(rules),10)
        self.assertTrue(all('condition := (fun w => ' in line and 'exception := (fun w => ' in line and line.endswith(') }') for line in rules))

if __name__=='__main__':unittest.main(verbosity=2)
