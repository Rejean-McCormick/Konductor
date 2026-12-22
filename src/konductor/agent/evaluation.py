from konductor.contracts.canonical import digest
from konductor.contracts.errors import KonductorError
from konductor.contracts.ids import new_id,ref
from konductor.contracts.abi import validate

def key(r):
    return (r.get("id"),r.get("version"),r.get("digest"))

class EvidenceEvaluator:
    def __init__(self,evidence,artifacts):self.evidence=evidence;self.artifacts=artifacts
    def evaluate(self,p,findings,evidence_refs,expected_inputs,*,omissions=(),required_criteria=("contract","evidence")):
        records=[];verified=[]
        for e in evidence_refs:
            try:records.append(self.evidence.verify(p,e));verified.append(e)
            except KonductorError:continue
        expected={key(r) for r in expected_inputs}
        found={key(r["source_ref"]) for r in records}
        valid=isinstance(findings,list)
        for f in findings if isinstance(findings,list) else []:
            try:
                source=f["source_ref"];identity=key(source)
                text=self.artifacts.get(p,source).decode("utf-8",errors="replace").splitlines()
                line=f["line"]
                if not (identity in expected and identity in found and type(line) is int and 1<=line<=len(text) and f["excerpt"]==text[line-1][:300]):valid=False
            except (KonductorError,KeyError,TypeError,AttributeError):valid=False
        complete=bool(expected) and expected<=found and not omissions
        observed={"contract":"PASS" if valid else "FAIL","evidence":"PASS" if complete else "UNKNOWN"}
        criteria=[{"criterion_id":c,"status":observed.get(c,"UNKNOWN"),"evidence_refs":verified,"reason":"Verified local rule" if observed.get(c)=="PASS" else "Criterion not established"} for c in required_criteria]
        accepted=bool(criteria) and all(c["status"]=="PASS" for c in criteria)
        return validate("Verdict",{"verdict_id":new_id("verdict"),"acceptance_ref":ref("acceptance","audit-local"),"evaluator_ref":ref("evaluator","local-evidence"),
                "decision":"ACCEPT" if accepted else "INSUFFICIENT_EVIDENCE","criteria_results":criteria,"evidence_refs":verified,
                "limitations":[] if accepted else ["Missing, out-of-scope or invalid evidence / unverified criteria"]})
