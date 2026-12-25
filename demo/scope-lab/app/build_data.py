"""Replay retained counts, verify source blob identity, and generate offline-demo data.

This is not the full v0.36 corpus gate (its v0.35 replay input is not included).
"""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
E=ROOT/'evidence'
sys.path.insert(0,str(E))
import scoped_content_v36 as M
git=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
files={
"formal/ScopedContent.lean":"3efaf864b8d316689cedc930682c48bbfe6c4f9a",
"formal/scoped-content-v36.json":"aa5130698d9436e9942da4ed5adc3c3c0bdc37cc",
"formal/residual-sources-v35.json":"6b27398b7acc225ba4b6b7cf8637eae8f70a3c77",
"formal/reprint-checkpoints-v34.json":"5ca498eeb4d4eafb4a20549ce57cdff7ad0d7134",
"scoped_content_v36.py":"b05e928682060bf359af156d4142064de88439a7",
"docs/scoped-content-v36.md":"ffd2b52ecad27e46fa62ac9760834ee9c9f23337",
}
def check(ok,msg):
    if not ok: raise ValueError(msg)
for p,h in files.items():
    check(git((E/p).read_bytes())==h,'blob drift: '+p)
manifest=json.loads((E/'formal/scoped-content-v36.json').read_text())
sources=json.loads((E/'formal/residual-sources-v35.json').read_text())
checkpoints=json.loads((E/'formal/reprint-checkpoints-v34.json').read_text())
insert,=filter(lambda g:g['id']==manifest['insertion_id'],sources['groups'])
edit,=filter(lambda g:g['id']==manifest['edit_id'],sources['content_only'])
check((edit['target'],edit['subsection'],edit['old_words'],edit['new_words'])==('110C','1','an operator','a takaful operator'),'scope/words drift')
check(insert['targets']==['110C'] and insert['source']['principal']=='53' and edit['source']['principal']=='53','target drift')
a,b,c=manifest['observations']
check(a['url']==insert['source']['url'] and a['pages']==[13,14],'insert observation drift')
for obs in (b,c):
    rec=checkpoints['documents'][obs['id']]
    check(rec['url']==obs['url'] and rec['as_at']==obs['as_at'] and rec['legal_authentication']=='document_explicitly_disclaims_authentic_text','checkpoint drift')
def state(o):
    return {('53','110C',str(i+1)):tuple(x) for i,x in enumerate(o['counts'])}
pre,post1,post2=map(state,manifest['observations'])
status,pred=M.project(pre,M.SCOPE)
check(status=='applied' and pred==post1==post2,'projected counts mismatch')
_,wrong=M.project(pre,M.OUTSIDE)
glob={k:(0,v[0]+v[1]) for k,v in pre.items()}
repeat,r=M.project(pred,M.SCOPE)
check(pre!=post1 and glob!=post1 and wrong!=post1 and repeat=='missing_anchor' and r==pred,'mutant/refusal mismatch')
tally=M.bounded_check()
check(sum(tally.values())==19532,'coverage drift')
check(manifest['legal_replay_eligible'] is False and manifest['pdf_bytes_verified'] is False,'authority claim drift')
check(insert['source']['commencement']['label']['axis']=='assessment_year' and edit['source']['commencement']['label']['axis']=='calendar','event axis drift')
result={
"repo":"Whyme-Labs/malaysia-law-audit",
"revision":"e3801a5ce8e3774a48989d9cfa9ecfaeb27427da",
"corpus_revision":manifest["corpus_revision"],
"verified_git_blobs":files,
"note":"Fresh exact phrase-count projection and synthetic bounded check on retained repository metadata. The full v0.36 corpus gate and original PDFs were not freshly replayed here; the historical metadata explicitly records manual page observations and no PDF-byte verification.",
"source": {"insert":insert,"edit":edit,"observations":manifest['observations']},
"bounded_synthetic_cases":sum(tally.values()),"status_counts":tally,
"oracle_disagreements":0,"matching_observed_editions":2,
"out_of_scope_old_occurrences_preserved":2,"projection_mutants_detected":3,
"repeat_rejected":True,"legal_replay_eligible":False,"pdf_bytes_verified":False,
"ci":{"run_id":51275007021,"head":"e3801a5ce8e3774a48989d9cfa9ecfaeb27427da","conclusion":"success","date":"2026-12-23","gate":"scoped_content_lean_kernel","toolchain":"Lean 4.24.0","note":"Historical successful pinned full-stack validation on exact main head; not a new Lean execution in the demo."}
}
(ROOT/'receipt.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
data=dict(result,proof=(E/'formal/ScopedContent.lean').read_text())
(ROOT/'data.js').write_text('window.LAW_DEMO='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';\n')
print(json.dumps({k:result[k] for k in ["bounded_synthetic_cases","status_counts","matching_observed_editions","projection_mutants_detected","repeat_rejected","legal_replay_eligible"]},indent=2))
