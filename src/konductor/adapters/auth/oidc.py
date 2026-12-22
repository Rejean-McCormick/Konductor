"""OIDC JWT validation against explicitly supplied issuer keys. Not wired into local-sim."""
from konductor.domain.models import Principal
from konductor.contracts.errors import require,KonductorError,ErrorCode
class OIDCVerifier:
    def __init__(self,*,issuer,audience,key_resolver,scope_resolver,algorithms=("RS256","ES256")):
        require(bool(issuer and audience) and set(algorithms)<={"RS256","ES256","PS256"},ErrorCode.INVALID_CONTRACT,"OIDC settings")
        self.issuer=issuer;self.audience=audience;self.key_resolver=key_resolver;self.scope_resolver=scope_resolver;self.algorithms=list(algorithms)
    def verify(self,token):
        try:import jwt
        except ImportError:raise KonductorError(ErrorCode.POLICY_UNAVAILABLE,"auth extra missing")
        try:
            header=jwt.get_unverified_header(token)
            require(header.get("alg") in self.algorithms and isinstance(header.get("kid"),str),ErrorCode.UNAUTHORIZED,"issuer key invalid")
            key=self.key_resolver(header["kid"]) # pinned issuer key store; never fetch URL from token
            require(key is not None,ErrorCode.UNAUTHORIZED,"issuer key unavailable")
            claims=jwt.decode(token,key,algorithms=self.algorithms,issuer=self.issuer,audience=self.audience,options={"require":["exp","iss","sub","aud"]})
            scope=self.scope_resolver(claims["sub"],claims)
            require(bool(scope) and isinstance(scope.get("tenant_id"),str),ErrorCode.UNAUTHORIZED,"tenant not mapped")
            return Principal(scope["tenant_id"],claims["sub"],frozenset(scope["actions"]),frozenset(scope.get("destinations",[])),frozenset(scope.get("resources",[])))
        except KonductorError:raise
        except Exception as e:raise KonductorError(ErrorCode.UNAUTHORIZED,"token verification failed") from e
