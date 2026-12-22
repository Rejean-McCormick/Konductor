"""Owner-pinned translation boundary. No implicit network or authority."""
from dataclasses import dataclass
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from konductor.contracts.canonical import blob_digest,canonical_bytes,loads,digest
from konductor.contracts.errors import require,ErrorCode,KonductorError
from konductor.contracts.ids import parse_utc
from konductor.hands.registry import _schema

@dataclass(frozen=True)
class OwnerContract:
    owner:str
    revision:str
    input_schema:dict
    output_schema:dict
    digest:str

    @classmethod
    def from_file(cls,path,expected_sha256,expected_owner):
        raw=Path(path).read_bytes()
        require(len(raw)<=2_000_000 and blob_digest(raw)==expected_sha256,ErrorCode.INTEGRITY_VIOLATION,"owner contract digest")
        obj=loads(raw)
        require(isinstance(obj,dict) and set(obj)=={"owner","revision","input_schema","output_schema"} and
                obj["owner"]==expected_owner and isinstance(obj["revision"],str) and obj["revision"],
                ErrorCode.INVALID_CONTRACT,"owner contract shape")
        for schema in (obj["input_schema"],obj["output_schema"]):_schema(schema)
        return cls(obj["owner"],obj["revision"],obj["input_schema"],obj["output_schema"],expected_sha256)

class Integration:
    owner="external"
    def __init__(self,contract=None,transport=None,*,enabled=False,authority_verifier=None,clock=None):
        self.contract=contract
        self.transport=transport
        self.enabled=enabled
        self.authority_verifier=authority_verifier
        self.clock=clock
        self._schema_pin=digest({"in":contract.input_schema,"out":contract.output_schema}) if contract else None

    def validate(self,payload,direction):
        require(self.enabled and self.contract and self.contract.owner==self.owner,ErrorCode.UNAUTHORIZED,"integration disabled or owner contract missing")
        require(direction in {"in","out"},ErrorCode.INVALID_CONTRACT,"direction")
        require(self._schema_pin==digest({"in":self.contract.input_schema,"out":self.contract.output_schema}),ErrorCode.INTEGRITY_VIOLATION,"contract schema changed")
        schema=self.contract.input_schema if direction=="in" else self.contract.output_schema
        require(len(canonical_bytes(payload))<=2_000_000 and Draft202012Validator(schema,format_checker=FormatChecker()).is_valid(payload),ErrorCode.INVALID_CONTRACT,"owner contract invalid")
        return payload

    def translate_in(self,payload,mapper):
        raw=self.validate(payload,"in")
        from konductor.contracts.abi import validate
        return validate("ClientCommand",mapper(raw))

    def translate_out(self,result,mapper):
        return self.validate(mapper(result),"out")

    def request(self,payload,authority):
        # Owner verifier is injected only by an authorized composition root. A caller-supplied
        # {"decision":"ALLOW"} is never sufficient. This interface is not registered in Runtime.
        require(self.enabled and self.contract and self.transport and self.authority_verifier and self.clock and
                isinstance(authority,dict),ErrorCode.UNAUTHORIZED,"integration authority verifier unavailable")
        raw=self.validate(payload,"in")
        require(authority.get("decision")=="ALLOW" and authority.get("contract_digest")==self.contract.digest and
                authority.get("payload_digest")==digest(raw) and isinstance(authority.get("operation_id"),str) and
                isinstance(authority.get("expiry"),str),ErrorCode.UNAUTHORIZED,"integration binding mismatch")
        require(parse_utc(authority["expiry"])>parse_utc(self.clock.now()) and self.authority_verifier(authority),
                ErrorCode.UNAUTHORIZED,"integration authority denied")
        # The transport MUST be a Hands-mediated, receipt-aware transport; no automatic resend.
        try:
            return self.validate(self.transport(raw),"out")
        except Exception as exc:
            raise KonductorError(ErrorCode.EFFECT_UNKNOWN,"remote outcome requires reconciliation","RECONCILE_FIRST") from exc
