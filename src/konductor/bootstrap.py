from dataclasses import dataclass
from konductor.ops.config import Config
from konductor.contracts.ids import Clock
from konductor.adapters.store.sqlite import SQLiteStore
from konductor.adapters.blobs.local import LocalBlobStore
from konductor.adapters.fake.policy import LocalPolicy
from konductor.adapters.fake.provider import FakeProvider
from konductor.adapters.fake.tools import FakeExport,FakeCompensation
from konductor.hands.registry import ToolRegistry,ToolDefinition,COMPENSATE_ARGS
from konductor.hands.service import Hands
from konductor.memory.artifacts import Artifacts
from konductor.memory.evidence import EvidenceService
from konductor.memory.admission import Memory
from konductor.memory.projection import Matrix
from konductor.agent.contexts import ContextBuilder
from konductor.agent.gateway import ModelGateway
from konductor.agent.evaluation import EvidenceEvaluator
from konductor.workflow.registry import WorkflowRegistry,audit_workflow
from konductor.workflow.node_executor import Executor
from konductor.kernel.service import Kernel
from konductor.contracts.errors import require,ErrorCode
@dataclass
class Runtime:
    config:Config
    store:object
    registry:WorkflowRegistry
    artifacts:Artifacts
    evidence:EvidenceService
    memory:Memory
    matrix:Matrix
    hands:Hands
    kernel:Kernel
    policy:LocalPolicy
    provider:FakeProvider
    fake_tool:FakeExport
    clock:object
    relay:object=None
    telemetry:object=None
    experience:object=None
    retention:object=None
def build_runtime(config=None,clock=None,store=None):
    config=config or Config.load();clock=clock or Clock()
    # Local simulation is the only runnable profile with deliberately limited authority.
    require(config.profile=="local-sim" or config.manifest_digest and config.manifest.get("operator_enable") is True,ErrorCode.UNAUTHORIZED,"explicit profile composition required")
    require(config.profile!="local-sim" or not (config.allow_remote_models or config.manifest.get("sandbox",{}).get("enabled")),ErrorCode.UNAUTHORIZED,"local-sim cannot enable external adapters")
    require(not (config.home/"RESTORE_QUARANTINE").exists(),ErrorCode.UNAUTHORIZED,"restored store remains quarantined")
    if store is None and config.profile in {"team-preview","cell-preview"}:
        from konductor.adapters.store.postgres import PostgresStore
        store=PostgresStore(config.db_url);store.assert_rls()
    store=store or SQLiteStore(config.home/"state.sqlite3")
    from konductor.ops.quotas import Quotas
    quotas=Quotas(config)
    registry=WorkflowRegistry(store)
    from konductor.workflow.local_catalog import catalog
    for w in [audit_workflow(),audit_workflow(parallel=True),audit_workflow(export=False),*catalog()]:registry.register(w)
    artifacts=Artifacts(store,LocalBlobStore(config.home/"blobs"),clock,quotas=quotas)
    evidence=EvidenceService(store,artifacts,clock);memory=Memory(store,evidence,clock)
    policy=LocalPolicy(clock);fake_tool=FakeExport(store,clock);tools=ToolRegistry(store,allow_external=config.manifest.get("sandbox",{}).get("enabled") is True)
    tools.register(ToolDefinition("fake-export","2.1","FAKE_EXPORT","fake-local","R2",fake_tool))
    tools.register(ToolDefinition("fake-compensate","2.1","FAKE_EXPORT","fake-local","R2",FakeCompensation(store,clock),input_schema=COMPENSATE_ARGS))
    if config.manifest.get("sandbox",{}).get("enabled") is True:
        from konductor.adapters.ops.sandbox_tool import SandboxTool,ARGS
        sandbox=SandboxTool(config.manifest["sandbox"])
        tools.register(ToolDefinition("sandbox-inspect","2.0","SANDBOX_EXEC","sandbox-offline","R2",sandbox,simulation=False,input_schema=ARGS,capability="sandbox-exec",idempotency_class="NO_RETRY",execution_profile="container-offline"))
    hands=Hands(store,tools,policy,clock)
    provider=FakeProvider();providers={"fake-local":provider}
    from konductor.agent.profiles import local_profiles
    profiles=local_profiles()
    if config.allow_remote_models:
        from konductor.agent.remote import RemoteConfig
        for entry in config.manifest["remote_models"]:RemoteConfig.parse(entry).attach(providers,profiles)
    from dataclasses import asdict
    from konductor.contracts.canonical import digest,dumps
    with store.transaction() as tx:
        for profile in profiles.all():
            raw=asdict(profile);h=digest(raw);key=(profile.id,profile.version)
            old=tx.one("SELECT digest FROM catalog_versions WHERE kind='model-profile' AND id=? AND version=?",key)
            if old:require(old["digest"]==h,ErrorCode.CONFLICT,"model profile version changed")
            else:tx.execute("INSERT INTO catalog_versions VALUES(?,?,?,?,?,?)",("model-profile",profile.id,profile.version,h,dumps(raw),1))
    broker=None
    if config.allow_remote_models:
        from konductor.adapters.auth.broker import CredentialBroker
        import os
        allowed={(x["host"],x["secret_env"]) for x in config.manifest["remote_models"]}
        broker=CredentialBroker(clock,os.environ.get,lambda p,op,aud,name:(aud,name) in allowed and p.has("MODEL_EGRESS") and policy.decide(p,"MODEL_EGRESS",aud,{"operation":op})["decision"]=="ALLOW",enabled=True)
    gateway=ModelGateway(store,providers,clock,policy,profiles,allow_remote=config.allow_remote_models,broker=broker)
    from konductor.agent.registry import AgentRegistry,AgentSpec
    agents=AgentRegistry(store);agents.add(AgentSpec("local-auditor","2.0","audit-docs",("D3",),8))
    executor=Executor(artifacts,evidence,ContextBuilder(artifacts),gateway,EvidenceEvaluator(evidence,artifacts),hands,agents)
    kernel=Kernel(store,registry,artifacts,policy,hands,executor,clock,config.lease_seconds,quotas)
    from konductor.memory.inbox import MatrixInbox
    from konductor.adapters.ops.relay import OutboxRelay
    from konductor.adapters.ops.telemetry import Telemetry
    relay=OutboxRelay(store,clock,MatrixInbox(store,clock).accept)
    from konductor.memory.experience import Experience
    from konductor.memory.retention import Retention
    return Runtime(config,store,registry,artifacts,evidence,memory,Matrix(store,clock),hands,kernel,policy,provider,fake_tool,clock,relay,Telemetry(),Experience(store,evidence,clock),Retention(store,artifacts.blobs,clock))
