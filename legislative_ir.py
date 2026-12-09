"""Typed finite legislative rule model. Screening only, never a legal determination."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from enum import Enum
from itertools import product, combinations
from pathlib import Path
import argparse, hashlib, json, re, subprocess

MAX_ATOMS = 16

class Mode(str, Enum):
    MUST = 'must'
    MUST_NOT = 'must_not'
    MAY = 'may'

@dataclass(frozen=True)
class Expr:
    op: str
    args: tuple

    @classmethod
    def parse(cls, x, atoms):
        if type(x) is bool:
            return cls('literal', (x,))
        if isinstance(x, str) and x in atoms:
            return cls('atom', (x,))
        if isinstance(x, dict) and len(x) == 1:
            op, a = next(iter(x.items()))
            if op == 'not':
                return cls(op, (cls.parse(a, atoms),))
            if op in ('all', 'any') and isinstance(a, list) and a:
                return cls(op, tuple(cls.parse(e, atoms) for e in a))
        raise ValueError(f'Invalid expression: {x!r}')

    def eval(self, world):
        if self.op == 'literal': return self.args[0]
        if self.op == 'atom': return world[self.args[0]]
        if self.op == 'not': return not self.args[0].eval(world)
        return (all if self.op == 'all' else any)(e.eval(world) for e in self.args)

    def names(self):
        if self.op == 'atom': return {self.args[0]}
        if self.op == 'literal': return set()
        return set().union(*(e.names() for e in self.args))

    def lean(self, indices):
        if self.op == 'literal': return str(self.args[0]).lower()
        if self.op == 'atom': return f'(w.fact {indices[self.args[0]]})'
        if self.op == 'not': return f'(!{self.args[0].lean(indices)})'
        return '(' + (' && ' if self.op == 'all' else ' || ').join(e.lean(indices) for e in self.args) + ')'

@dataclass(frozen=True)
class Scope:
    start: date
    end: date | None
    jurisdictions: tuple[str, ...]

    def contains(self, day, jurisdiction):
        return self.start <= day and (self.end is None or day < self.end) and jurisdiction in self.jurisdictions

@dataclass(frozen=True)
class Rule:
    id: str
    mode: Mode
    event: tuple[str, str, str]
    scope: Scope
    condition: Expr
    exception: Expr
    source: dict
    assumption: str
    synthetic: bool

    def active(self, world, day, jurisdiction):
        return self.scope.contains(day, jurisdiction) and self.condition.eval(world) and not self.exception.eval(world)

@dataclass(frozen=True)
class Model:
    atoms: tuple[str, ...]
    jurisdictions: tuple[str, ...]
    rules: tuple[Rule, ...]
    constraints: tuple[Expr, ...]
    claims: tuple[dict, ...]
    revision: str
    reviewed_through: date

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        atoms, regions = tuple(data['atoms']), tuple(data['jurisdictions'])
        for seq in (atoms, regions):
            if not seq or len(seq) != len(set(seq)) or any(not isinstance(x, str) or not x for x in seq):
                raise ValueError('Invalid atom or jurisdiction declarations')
        if len(atoms) > MAX_ATOMS: raise ValueError('Finite-model bound exceeded')
        if not re.fullmatch(r'[0-9a-f]{40}', data['corpus_revision']): raise ValueError('Unpinned corpus')
        rules = []
        for x in data['rules']:
            s = x['scope']; start = date.fromisoformat(s['from']); end = date.fromisoformat(s['until']) if s.get('until') else None
            js = tuple(s['jurisdictions']); event = tuple(x['event']); source = x['source']
            if not js or not set(js) <= set(regions) or end is not None and end <= start: raise ValueError('Invalid scope')
            if len(event) != 3 or any(not isinstance(v,str) or not v for v in event): raise ValueError('Invalid event identity')
            p = Path(source['path']); lines = source['lines']
            if p.is_absolute() or '..' in p.parts or not re.fullmatch(r'[0-9a-f]{40}', source['blob']) or len(lines)!=2 or not 1<=lines[0]<=lines[1]: raise ValueError('Invalid source provenance')
            if not source.get('citation') or not source.get('url') or not x.get('assumption'): raise ValueError('Missing legal interpretation metadata')
            if type(x.get('synthetic',False)) is not bool: raise ValueError('Invalid synthetic flag')
            rules.append(Rule(x['id'],Mode(x['mode']),event,Scope(start,end,js),Expr.parse(x['when'],atoms),Expr.parse(x.get('unless',False),atoms),source,x['assumption'],x.get('synthetic',False)))
        if len({r.id for r in rules}) != len(rules): raise ValueError('Duplicate rule ID')
        for c in data['claims']:
            if c['kind'] not in ('implies','exclusive','coactive','hard_conflict') or c['expect'] not in ('always','never','witness') or len(c['rules'])!=2 or not set(c['rules']) <= {r.id for r in rules}: raise ValueError('Invalid claim')
        return cls(atoms,regions,tuple(rules),tuple(Expr.parse(e,atoms) for e in data.get('constraints',[])),tuple(data['claims']),data['corpus_revision'],date.fromisoformat(data['reviewed_through']))

    def worlds(self, facts=None):
        facts = dict(facts or {})
        if not set(facts) <= set(self.atoms) or any(v is not None and type(v) is not bool for v in facts.values()): raise ValueError('Invalid facts')
        known = {k:v for k,v in facts.items() if v is not None}
        unknown = [k for k in self.atoms if k not in known]
        for bits in product((False,True), repeat=len(unknown)):
            world = {**known, **dict(zip(unknown,bits))}
            if all(e.eval(world) for e in self.constraints): yield world

    def scope(self, day, jurisdiction):
        if not day or jurisdiction not in self.jurisdictions: raise ValueError('Explicit modeled date and jurisdiction required')
        parsed = date.fromisoformat(day)
        if parsed > self.reviewed_through: raise ValueError('Date exceeds reviewed evidence horizon')
        return parsed

    def assess(self, day, jurisdiction, facts=None, synthetic=False):
        d = self.scope(day,jurisdiction)
        ws = list(self.worlds(facts))
        if not ws: return {'status':'inconsistent_facts','worlds':0,'rules':{},'overlaps':[]}
        rs = [r for r in self.rules if synthetic or not r.synthetic]
        active = {r.id:[r.active(w,d,jurisdiction) for w in ws] for r in rs}
        state = lambda n: 'certain' if n==len(ws) else 'possible' if n else 'none'
        overlaps = []
        for a,b in combinations(rs,2):
            if a.event != b.event: continue
            modes = {a.mode,b.mode}
            kind = 'hard_conflict' if modes=={Mode.MUST,Mode.MUST_NOT} else 'permission_overlap' if modes=={Mode.MAY,Mode.MUST_NOT} else None
            if not kind: continue
            hits = [i for i,(x,y) in enumerate(zip(active[a.id],active[b.id])) if x and y]
            overlaps.append({'rules':[a.id,b.id],'kind':kind,'status':state(len(hits)),'count':len(hits),'witness':ws[hits[0]] if hits else None})
        return {'status':'ok','worlds':len(ws),'rules':{k:state(sum(v)) for k,v in active.items()},'overlaps':overlaps}

    def claim_report(self):
        by_id = {r.id:r for r in self.rules}; rows=[]
        for c in self.claims:
            a,b = [by_id[k] for k in c['rules']]; d=self.scope(c['date'],c['jurisdiction']); ws=list(self.worlds())
            if not ws: raise ValueError('Vacuous claim: no admissible world')
            kind=c['kind']; vals=[]
            for w in ws:
                x,y=(r.active(w,d,c['jurisdiction']) for r in (a,b))
                if kind=='implies': v=not x or y
                elif kind=='exclusive': v=not (x and y)
                elif kind=='coactive': v=x and y
                elif kind=='hard_conflict': v=x and y and a.event==b.event and {a.mode,b.mode}=={Mode.MUST,Mode.MUST_NOT}
                else: raise ValueError('Unsupported claim')
                vals.append(v)
            count=sum(vals); expected=c['expect']
            passed = count==len(ws) if expected=='always' else count==0 if expected=='never' else count>0 if expected=='witness' else False
            rows.append({**c,'worlds':len(ws),'true':count,'passed':passed,'witness':ws[vals.index(True)] if count else None,'counterexample':ws[vals.index(False)] if count<len(ws) else None})
        if len({r['id'] for r in rows})!=len(rows): raise ValueError('Duplicate claim ID')
        return rows

    def verify_sources(self, corpus):
        head=subprocess.check_output(['git','-C',str(corpus),'rev-parse','HEAD'],text=True).strip()
        if head!=self.revision: raise ValueError('Wrong corpus revision')
        seen={}
        for r in self.rules:
            s=r.source; p=s['path']; raw=(Path(corpus)/p).read_bytes()
            sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            if sha!=s['blob'] or s['lines'][1]>len(raw.decode('utf-8-sig').splitlines()): raise ValueError(f'Source mismatch: {p}')
            seen[p]=sha
        return seen

    def lean(self, claims):
        """Generate Lean checks of the same predicates and finite admissible worlds.
        Lean re-evaluates the predicates; Python does not supply verdict booleans.
        """
        ix={k:i for i,k in enumerate(self.atoms)}; jx={k:i for i,k in enumerate(self.jurisdictions)}
        ev={k:i for i,k in enumerate(sorted({r.event for r in self.rules}))}; ri={r.id:i for i,r in enumerate(self.rules)}
        iso=lambda d: int(d.strftime('%Y%m%d'))
        out=['-- Generated by legislative_ir.py; conditional model, not a legal proof.', 'namespace MalaysiaLawAudit', 'set_option maxRecDepth 4096', 'set_option maxHeartbeats 2000000',
             'inductive Mode where', '  | must', '  | mustNot', '  | may', '  deriving DecidableEq',
             'structure World where', '  day : Nat', '  region : Nat', '  fact : Nat → Bool',
             'structure Rule where', '  mode : Mode', '  event : Nat', '  first : Nat', '  last : Option Nat', '  regions : List Nat', '  condition : World → Bool', '  exception : World → Bool',
             'def active (r : Rule) (w : World) : Bool :=', '  decide (r.first ≤ w.day) && (match r.last with | none => true | some t => decide (w.day < t)) &&', '  r.regions.contains w.region && r.condition w && !(r.exception w)',
             'def hardConflict (a b : Rule) (w : World) : Bool :=', '  active a w && active b w && decide (a.event = b.event) &&', '  (decide (a.mode = .must ∧ b.mode = .mustNot) || decide (a.mode = .mustNot ∧ b.mode = .must))']
        for i,r in enumerate(self.rules):
            last='none' if r.scope.end is None else f'some {iso(r.scope.end)}'; mode={Mode.MUST:'.must',Mode.MUST_NOT:'.mustNot',Mode.MAY:'.may'}[r.mode]
            regions=', '.join(str(jx[j]) for j in r.scope.jurisdictions)
            out.extend([f'-- {r.id}'+(' (SYNTHETIC CONTROL)' if r.synthetic else ''),f'def r{i} : Rule := {{ mode := {mode}, event := {ev[r.event]}, first := {iso(r.scope.start)}, last := {last}, regions := [{regions}],',f'  condition := fun w => {r.condition.lean(ix)}, exception := fun w => {r.exception.lean(ix)} }}'])
        # Check a complete binary assignment list in Lean, not a Python-derived truth table.
        out.extend(['def assignments : Nat → List (List Bool)', '  | 0 => [[]]', '  | n + 1 => (assignments n).flatMap (fun xs => [false :: xs, true :: xs])',
                    'def admissible (w : World) : Bool := '+(' && '.join(e.lean(ix) for e in self.constraints) or 'true')])
        for i,c in enumerate(claims):
            a,b=(f'r{ri[k]}' for k in c['rules']); k=c['kind']
            predicate=f'(!(active {a} w) || active {b} w)' if k=='implies' else f'(!(active {a} w && active {b} w))' if k=='exclusive' else f'(active {a} w && active {b} w)' if k=='coactive' else f'hardConflict {a} {b} w'
            relevant=set().union(*(e.names() for e in self.constraints))
            for key in c['rules']:
                r=self.rules[ri[key]]; relevant.update(r.condition.names() | r.exception.names())
            deps=[k for k in self.atoms if k in relevant]
            # Unmentioned variables cannot affect these predicates or constraints.
            lookup=''.join(f'if j == {ix[k]} then (xs[{n}]?).getD false else ' for n,k in enumerate(deps))+'false'
            out.extend([f'-- {c["id"]}: {c["expect"]}; projected atoms: {", ".join(deps)}',f'def worlds{i} : List World :=',f'  ((assignments {len(deps)}).map (fun xs => ({{ day := {int(c["date"].replace("-",""))}, region := {jx[c["jurisdiction"]]}, fact := fun j => {lookup} }} : World))).filter admissible',f'def predicate{i} (w : World) : Bool := {predicate}', f'theorem claim{i}_nonvacuous : (worlds{i}).isEmpty = false := by decide'])
            check=f'(worlds{i}).all predicate{i}' if c['expect']=='always' else f'(worlds{i}).all (fun w => !(predicate{i} w))' if c['expect']=='never' else f'(worlds{i}).any predicate{i}'
            out.append(f'theorem claim{i} : {check} = true := by decide')
        out.append('end MalaysiaLawAudit')
        return '\n'.join(out)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--model',type=Path,default=Path(__file__).with_name('formal')/'model.json');p.add_argument('--corpus',type=Path);p.add_argument('--report',type=Path);p.add_argument('--lean',type=Path);a=p.parse_args();m=Model.load(a.model); claims=m.claim_report()
    report={'scope':'Conditional finite model; not legal conclusions','corpus_revision':m.revision,'reviewed_through':m.reviewed_through.isoformat(),'sources_verified':m.verify_sources(a.corpus) if a.corpus else None,'rule_count':len(m.rules),'rule_metadata':[{ 'id':r.id,'source':r.source,'assumption':r.assumption,'synthetic':r.synthetic} for r in m.rules],'claims':claims,'baseline':m.assess('2026-12-09','MY'),'synthetic_control':m.assess('2026-12-09','MY',synthetic=True)}
    if not all(c['passed'] for c in claims): raise SystemExit('Claim validation failed')
    if a.lean: a.lean.write_text(m.lean(claims),encoding='utf-8')
    s=json.dumps(report,indent=2)+'\n'
    if a.report: a.report.write_text(s,encoding='utf-8')
    else: print(s,end='')
