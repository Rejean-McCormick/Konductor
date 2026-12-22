from konductor.domain.models import Principal
from konductor.contracts.errors import require,ErrorCode
def local_principal(tenant="local-sim",user="operator"):
    require(tenant=="local-sim",ErrorCode.UNAUTHORIZED,"local profile has one fixed tenant")
    return Principal(tenant,user)
