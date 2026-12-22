from __future__ import annotations
from dataclasses import dataclass,field
from typing import Any
from konductor.contracts.errors import ErrorCode,require
from konductor.contracts.ids import ref
@dataclass(frozen=True)
class Principal:
    tenant_id:str
    principal_id:str
    actions:frozenset[str]=frozenset({"READ","SUBMIT","CONTROL","APPROVE","FAKE_EXPORT","MEMORY_REVIEW"})
    destinations:frozenset[str]=frozenset({"fake-local"})
    resources:frozenset[str]=frozenset()
    def has(self,action):return action in self.actions
    def check(self,action):require(self.has(action),ErrorCode.UNAUTHORIZED,"action not permitted")
    def as_ref(self):return ref("principal",self.principal_id)
    def can_read(self,owner,resource_id):return owner==self.principal_id or resource_id in self.resources
@dataclass(frozen=True)
class Node:
    id:str
    kind:str
    depends:tuple[str,...]=()
    required:bool=True
    config:dict[str,Any]=field(default_factory=dict)
    max_attempts:int=1
@dataclass(frozen=True)
class Workflow:
    id:str
    version:str
    nodes:tuple[Node,...]
    required_criteria:tuple[str,...]=("contract","evidence")
    allow_partial:bool=False
@dataclass(frozen=True)
class StepLease:
    tenant_id:str; run_id:str; task_id:str; node_id:str; attempt_id:str; fence:int; generation:int; input_sequence:int; deadline:str
    resource_reservation_id:str
    config:dict[str,Any]
@dataclass
class StepResult:
    output:dict[str,Any]=field(default_factory=dict)
    writes:list[dict[str,Any]]=field(default_factory=list)
    evidence:list[dict[str,Any]]=field(default_factory=list)
    used:dict[str,int]=field(default_factory=dict)
    uncertain:dict[str,int]=field(default_factory=dict)
    failure:str|None=None
    interrupt:str|None=None
    proposals:list[dict[str,Any]]=field(default_factory=list)
