"""Bounded ASGI request buffering before JSON parsing; no body logging."""
from urllib.parse import urlsplit

class RequestBodyLimit:
    def __init__(self, app, max_bytes=2_000_000):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        total = 0
        chunks = []
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            total += len(chunk)
            if total > self.max_bytes:
                await send({"type":"http.response.start","status":413,"headers":[
                    (b"content-type",b"application/json"),(b"cache-control",b"no-store")]})
                await send({"type":"http.response.body","body":b'{"code":"INVALID_CONTRACT"}'})
                return
            chunks.append(chunk)
            if not message.get("more_body", False):
                break
        body = b"".join(chunks)
        content_type=dict(scope.get("headers",[])).get(b"content-type",b"").split(b";",1)[0].strip()
        if body and content_type==b"application/json":
            from konductor.contracts.canonical import loads
            from konductor.contracts.errors import KonductorError
            try:loads(body)
            except KonductorError:
                await send({"type":"http.response.start","status":422,"headers":[(b"content-type",b"application/json"),(b"cache-control",b"no-store")]})
                await send({"type":"http.response.body","body":b'{"code":"INVALID_CONTRACT"}'})
                return
        delivered = False
        async def bounded_receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type":"http.request","body":body,"more_body":False}
            return await receive()
        return await self.app(scope, bounded_receive, send)

def local_origin_allowed(origin):
    try:
        parsed = urlsplit(origin)
        return (parsed.scheme == "http" and parsed.hostname in {"127.0.0.1","localhost","::1"}
                and parsed.port is not None and not parsed.username and not parsed.password
                and not parsed.path and not parsed.query and not parsed.fragment)
    except ValueError:
        return False
