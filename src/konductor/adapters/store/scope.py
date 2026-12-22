"""Request-local tenant binding for SQL RLS and background workers."""
from contextvars import ContextVar
from contextlib import contextmanager
TENANT=ContextVar("konductor_tenant",default=None)
@contextmanager
def tenant_scope(tenant):
    token=TENANT.set(tenant)
    try:yield
    finally:TENANT.reset(token)
