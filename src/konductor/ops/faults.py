"""Deterministic, opt-in fault injector for qualification; not attached to production adapters."""
from dataclasses import dataclass,field
from threading import Lock
@dataclass
class FaultPlan:
    points:dict[str,int]
    encountered:dict[str,int]=field(default_factory=dict)
    lock:Lock=field(default_factory=Lock)
    def hit(self,point):
        with self.lock:
            n=self.encountered.get(point,0)+1;self.encountered[point]=n
            if self.points.get(point)==n:raise OSError("Synthetic injected failure: "+point)
class FaultyProvider:
    def __init__(self,provider,plan):self.provider=provider;self.plan=plan
    def health(self):return self.provider.health()
    def invoke(self,request):
        self.plan.hit("model.before")
        result=self.provider.invoke(request)
        self.plan.hit("model.after")
        return result
class FaultyTool:
    def __init__(self,tool,plan):self.tool=tool;self.plan=plan
    def execute(self,request):
        self.plan.hit("effect.before")
        result=self.tool.execute(request)
        self.plan.hit("effect.after")
        return result
    def reconcile(self,request):
        self.plan.hit("reconcile.before")
        return self.tool.reconcile(request)
