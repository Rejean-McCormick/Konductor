import re
class FakeProvider:
    """Deterministic local document analysis. Never transmits data."""
    id="fake-local"
    def __init__(self):self.calls=0
    def health(self):return True
    def invoke(self,request):
        self.calls+=1;findings=[]
        for f in request["context"]["fragments"]:
            text=f["text"]
            for line_no,line in enumerate(text.splitlines(),1):
                low=line.casefold()
                for code,needles in (
                    ("DIRECT_STATE_MUTATION",("mettre l'état global à jour directement","mutate global state directly")),
                    ("UNVERIFIED_SUCCESS",("réussite peut être déclarée avant vérification","success before verification")),
                ):
                    if any(x in low for x in needles):
                        findings.append({"code":code,"source_ref":f["ref"],"line":line_no,"excerpt":line[:300]})
        return {"status":"SUCCESS","output":{"findings":findings,"summary":"Analyse locale déterministe des sources fournies."},"usage":{"model_calls":1,"model_input_tokens":request["context"]["token_estimate"],"model_output_tokens":min(request["max_output_tokens"],max(1,len(findings)*50+20))}}
