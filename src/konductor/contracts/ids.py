from uuid import uuid4
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
import time
def new_id(kind): return f"{kind}-{uuid4().hex}"
def utc_now(): return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z")
def parse_utc(v): return datetime.fromisoformat(v.replace("Z","+00:00"))
def add_seconds(v,n): return (parse_utc(v)+timedelta(seconds=n)).isoformat(timespec="milliseconds").replace("+00:00","Z")
def ref(kind,id,version="2.0",digest=None):
    obj={"kind":kind,"id":id,"version":version}
    if digest: obj["digest"]=digest
    return obj
class Clock:
    def now(self): return utc_now()
    def monotonic_ms(self): return time.monotonic_ns()//1000000
@dataclass
class FakeClock:
    current: str="2026-12-21T12:00:00.000Z"
    elapsed:int=0
    def now(self): return self.current
    def monotonic_ms(self): return self.elapsed
    def advance(self,seconds):
        self.current=add_seconds(self.current,seconds);self.elapsed+=int(seconds*1000)
