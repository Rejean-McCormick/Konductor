"""Typed, immutable catalog and scoped execution profiles."""
from dataclasses import dataclass,field
from jsonschema import Draft202012Validator,FormatChecker
from konductor.contracts.errors import require,ErrorCode
from konductor.contracts.canonical import digest,canonical_bytes
EXPORT_ARGS={"type":"object","properties":{"artifact_digest":{"type":"string","pattern":"^[a-f0-9]{64}$"},"simulate_timeout":{"type":"boolean"}},"required":["artifact_digest","simulate_timeout"],"additionalProperties":False}
COMPENSATE_ARGS={"type":"object","properties":{"original_operation":{"type":"string","maxLength":128},"original_digest":{"type":"string","pattern":"^[a-f0-9]{64}$"},"simulate_timeout":{"type":"boolean"}},"required":["original_operation","original_digest","simulate_timeout"],"additionalProperties":False}
RECEIPT={"type":"object","properties":{"status":{"enum":["CONFIRMED","UNKNOWN","FAILED_NO_EFFECT"]}},"required":["status"],"additionalProperties":True}
def _schema(x):
    require(isinstance(x,dict),ErrorCode.INVALID_CONTRACT,"schema must be object")
    def scan(obj):
        if isinstance(obj,dict):
            for key,val in obj.items():
                if key in {"$ref","$dynamicRef"}:require(isinstance(val,str) and val.startswith("#/"),ErrorCode.INVALID_CONTRACT,"external schema refs forbidden")
                scan(val)
        elif isinstance(obj,list):
            for v in obj:scan(v)
    scan(x);Draft202012Validator.check_schema(x)
@dataclass(frozen=True)
class ToolDefinition:
    name:str
    version:str
    action:str
    target:str
    risk:str
    adapter:object
    requires_approval:bool=True
    simulation:bool=True
    input_schema:dict=field(default_factory=lambda:EXPORT_ARGS)
    output_schema:dict=field(default_factory=lambda:RECEIPT)
    capability:str="fake-export"
    idempotency_class:str="QUERYABLE"
    execution_profile:str="in-process-simulator"
    def record(self):
        return {"name":self.name,"version":self.version,"action":self.action,"target":self.target,"risk":self.risk,"requires_approval":self.requires_approval,"simulation":self.simulation,
                "input_schema":self.input_schema,"output_schema":self.output_schema,"capability":self.capability,"idempotency_class":self.idempotency_class,"execution_profile":self.execution_profile}
    @property
    def digest(self):return digest(self.record())
    def validate_args(self,args):
        require(len(canonical_bytes(args))<=1_000_000 and Draft202012Validator(self.input_schema,format_checker=FormatChecker()).is_valid(args),ErrorCode.INVALID_CONTRACT,"tool input schema")
    def validate_result(self,result):
        require(len(canonical_bytes(result))<=2_000_000 and Draft202012Validator(self.output_schema,format_checker=FormatChecker()).is_valid(result),ErrorCode.INVALID_CONTRACT,"tool result schema")
class ToolRegistry:
    def __init__(self,store=None,*,allow_external=False):
        self._tools={};self.store=store;self.allow_external=allow_external
    def register(self,tool):
        key=(tool.name,tool.version)
        require(key not in self._tools,ErrorCode.CONFLICT,"tool version immutable")
        require(tool.risk in {"R0","R1","R2","R3"} and (tool.simulation or self.allow_external and tool.requires_approval),ErrorCode.UNAUTHORIZED,"tool profile disabled")
        _schema(tool.input_schema);_schema(tool.output_schema)
        if self.store:
            from konductor.contracts.canonical import dumps
            with self.store.transaction() as tx:
                old=tx.one("SELECT digest FROM catalog_versions WHERE kind='tool' AND id=? AND version=?",key)
                if old:require(old["digest"]==tool.digest,ErrorCode.CONFLICT,"durable tool version immutable")
                else:tx.execute("INSERT INTO catalog_versions VALUES(?,?,?,?,?,?)",("tool",tool.name,tool.version,tool.digest,dumps(tool.record()),1))
        self._tools[key]=tool
    def get(self,name,version=None):
        if version is None:
            choices=sorted(v for n,v in self._tools if n==name);version=choices[-1] if choices else None
        key=(name,version);require(key in self._tools,ErrorCode.NOT_FOUND,"tool unavailable");return self._tools[key]
    def list(self):return [{"name":t.name,"version":t.version,"risk":t.risk,"simulated":t.simulation,"digest":t.digest,"capability":t.capability} for t in self._tools.values()]
