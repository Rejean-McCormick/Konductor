import logging,json
from collections import Counter
from threading import Lock
class Telemetry:
    """Minimized local telemetry. No prompts, raw arguments or secret-bearing values."""
    def __init__(self):self._counts=Counter();self._lock=Lock();self.log=logging.getLogger("konductor")
    def record(self,event_type,code=None,profile="local-sim"):
        labels=(str(event_type)[:64],str(code or "NONE")[:64],profile)
        with self._lock:self._counts[labels]+=1
        self.log.info(json.dumps({"event_type":labels[0],"code":labels[1],"profile":labels[2]}))
    def metrics(self):
        with self._lock:return [{"event":k[0],"code":k[1],"profile":k[2],"count":v} for k,v in self._counts.items()]
