"""Synchronous SDK with explicit command identity and no implicit mutation retry."""
from __future__ import annotations

import json
import urllib.request
import urllib.error
from urllib.parse import quote, urlencode, urlsplit
from konductor.contracts.errors import KonductorError, ErrorCode, require
from konductor.contracts.abi import validate
from konductor.contracts.ids import new_id, ref

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A bearer token must never be forwarded to a redirected origin.
        return None

def segment(value):
    require(isinstance(value, str) and value and value not in {".", ".."}, ErrorCode.INVALID_CONTRACT, "path segment")
    return quote(value, safe="")

class Client:
    def __init__(self, url="http://127.0.0.1:8765", token=None, timeout=20, *, max_response_bytes=32_000_000, opener=None):
        parsed = urlsplit(url)
        require(parsed.scheme in {"https", "http"} and parsed.hostname and not parsed.username and
                not parsed.password and not parsed.query and not parsed.fragment and parsed.path in {"", "/"},
                ErrorCode.INVALID_CONTRACT, "invalid SDK server URL")
        require(parsed.scheme == "https" or parsed.hostname in {"127.0.0.1", "localhost", "::1"},
                ErrorCode.UNAUTHORIZED, "non-loopback endpoint requires HTTPS")
        require(0 < timeout <= 300 and 0 < max_response_bytes <= 100_000_000,
                ErrorCode.INVALID_CONTRACT, "SDK bounds")
        self.url = url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.max_response_bytes = max_response_bytes
        self.opener = opener or urllib.request.build_opener(NoRedirect())

    def request(self, method, path, body=None, *, params=None):
        require(method in {"GET", "POST"} and path.startswith("/") and not path.startswith("//") and
                not urlsplit(path).netloc and not urlsplit(path).scheme,
                ErrorCode.INVALID_CONTRACT, "invalid SDK route")
        raw = json.dumps(body, allow_nan=False).encode() if body is not None else None
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        if raw is not None:
            headers["Content-Type"] = "application/json"
        if params:
            path += "?" + urlencode({k:v for k,v in params.items() if v is not None})
        req = urllib.request.Request(self.url+path, data=raw, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                data = response.read(self.max_response_bytes + 1)
                require(len(data) <= self.max_response_bytes, ErrorCode.INVALID_CONTRACT, "SDK response too large")
                return json.loads(data) if response.headers.get_content_type() == "application/json" else data
        except urllib.error.HTTPError as exc:
            try:
                envelope = json.loads(exc.read(65536))
                code = envelope.get("code")
            except (ValueError, AttributeError):
                envelope, code = {}, None
            fallback = {401: ErrorCode.UNAUTHORIZED, 403: ErrorCode.UNAUTHORIZED, 404: ErrorCode.NOT_FOUND,
                        409: ErrorCode.CONFLICT, 413: ErrorCode.INVALID_CONTRACT, 422: ErrorCode.INVALID_CONTRACT,
                        429: ErrorCode.RATE_LIMITED}.get(exc.code, ErrorCode.RETRYABLE_DEPENDENCY)
            raise KonductorError(code if isinstance(code,str) and code in ErrorCode._value2member_map_ else fallback,
                                 "HTTP "+str(exc.code), envelope.get("retryability", "NEVER")) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            # A transport error does not establish whether a mutating command committed.
            raise KonductorError(ErrorCode.RETRYABLE_DEPENDENCY, "transport outcome unavailable",
                                 "RECONCILE_FIRST" if method == "POST" else "SAFE_READ") from exc

    def _run(self, run_id, suffix=""):
        return "/v2/runs/" + segment(run_id) + suffix

    def submit(self, command):
        validate("ClientCommand", command)
        return self.request("POST", "/v2/runs", command)

    def inspect(self, run_id):
        return self.request("GET", self._run(run_id))

    def command(self, run_id, command):
        validate("ClientCommand", command)
        require(command.get("target_ref", {}).get("id") == run_id, ErrorCode.INVALID_CONTRACT, "command target mismatched")
        return self.request("POST", self._run(run_id, "/commands"), command)

    @staticmethod
    def build_command(run_id, kind, payload, expected_sequence, *, command_id=None):
        return validate("ClientCommand", {
            "schema_version":"2.0", "type":kind, "command_id":command_id or new_id("command"),
            "target_ref":ref("run", run_id), "expected_sequence":expected_sequence, "payload":payload,
        })

    def execute(self, run_id):
        return self.request("POST", self._run(run_id, "/execute"))

    def tick(self, run_id):
        return self.request("POST", self._run(run_id, "/tick"))

    def runs(self):
        return self.request("GET", "/v2/runs")

    def events(self, run_id, after=0, limit=200, *, abi=False):
        return self.request("GET", self._run(run_id, "/events" + ("/abi" if abi else "")), params={"after":after,"limit":limit})

    def iter_events(self, run_id, after=0, *, page_size=200, max_pages=1000):
        """Read a bounded snapshot of the journal; never advance past an unobserved page."""
        require(type(page_size) is int and 1 <= page_size <= 1000 and type(max_pages) is int and 1 <= max_pages <= 10000,
                ErrorCode.INVALID_CONTRACT, "journal pagination bounds")
        watermark = self.inspect(run_id)["sequence"]
        require(type(after) is int and 0 <= after <= watermark, ErrorCode.CURSOR_EXPIRED, "invalid journal cursor")
        for _ in range(max_pages):
            if after == watermark:
                return
            page = self.events(run_id, after, min(page_size, watermark-after))
            require(bool(page), ErrorCode.INTEGRITY_VIOLATION, "journal gap")
            for item in page:
                require(item["seq"] == after+1 and item["seq"] <= watermark, ErrorCode.INTEGRITY_VIOLATION, "journal gap")
                after = item["seq"]
                yield item
        require(after == watermark, ErrorCode.RATE_LIMITED, "journal page budget exhausted")

    def checkpoints(self, run_id):
        return self.request("GET", self._run(run_id, "/checkpoints"))

    def replay(self, run_id, through=None):
        return self.request("GET", self._run(run_id, "/replay"), params={"through":through})

    def approvals(self, run_id):
        return self.request("GET", self._run(run_id, "/approvals"))

    def effects(self, run_id):
        return self.request("GET", self._run(run_id, "/effects"))

    def interrupts(self, run_id):
        return self.request("GET", self._run(run_id, "/interrupts"))

    def children(self, run_id):
        return self.request("GET", self._run(run_id, "/children"))

    def proposals(self, run_id):
        return self.request("GET", self._run(run_id, "/proposals"))

    def plans(self, run_id):
        return self.request("GET", self._run(run_id, "/plans"))

    def extend_plan(self, run_id, expected_sequence, nodes, *, replacements=None):
        body = {"expected_sequence": expected_sequence, "nodes": nodes}
        if replacements is not None:
            body["replacements"] = replacements
        return self.request("POST", self._run(run_id, "/plan"), body)

    def repair(self, run_id, expected_sequence, reason):
        return self.request("POST", self._run(run_id, "/repair"), {"expected_sequence":expected_sequence,"reason":reason})

    def compensate(self, run_id, expected_sequence, operation_id):
        return self.request("POST", self._run(run_id, "/compensation"), {"expected_sequence":expected_sequence,"operation_id":operation_id})

    def upload_artifact(self, content, *, name="document", media_type="text/plain", data_class="local"):
        return self.request("POST","/v2/artifacts",{"content":content,"name":name,"media_type":media_type,"data_class":data_class})

    def artifact(self, id, version):
        return self.request("GET", "/v2/artifacts/"+segment(id)+"/versions/"+segment(version))

    def record(self, kind, id, version):
        return self.request("GET", "/v2/records/"+"/".join(map(segment,(kind,id,version))))

    def workflows(self):
        return self.request("GET", "/v2/workflows")

    def capabilities(self):
        return self.request("GET", "/v2/capabilities")

    def search_memory(self, query, limit=10):
        return self.request("GET", "/v2/memory", params={"q":query,"limit":limit})

    def search_experience(self, query, limit=10):
        return self.request("GET", "/v2/experience", params={"q":query,"limit":limit})

    def metrics(self):
        return self.request("GET", "/v2/ops/metrics")
