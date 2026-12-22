from konductor.contracts.canonical import digest,blob_digest,loads
from konductor.contracts.ids import new_id
from konductor.contracts.errors import require,ErrorCode
class ContextBuilder:
    def __init__(self,artifacts):self.artifacts=artifacts
    def build(self,p,refs,locales,token_limit):
        fragments=[];omitted=[];estimated=0
        for r in refs:
            metadata=loads(self.artifacts.metadata(p,r)["metadata"]);classification=metadata.get("data_class","local")
            raw=self.artifacts.get(p,r)
            text=raw.decode("utf-8",errors="replace");n=max(1,(len(raw)+2)//3)
            if estimated+n>token_limit:
                omitted.append({"ref":r,"reason":"context_budget"});continue
            fragments.append({"ref":r,"text":text,"digest":blob_digest(raw),"purpose":"audit-docs","locale":locales["source"],"data_class":classification,"trust":"UNTRUSTED_DATA","token_estimate":n});estimated+=n
        pack={"pack_id":new_id("pack"),"fragments":fragments,"omitted":omitted,"locales":locales,"token_estimate":estimated}
        pack["digest"]=digest({"fragments":fragments,"omitted":omitted,"locales":locales})
        return pack
