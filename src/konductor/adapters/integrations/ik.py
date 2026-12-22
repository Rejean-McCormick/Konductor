"""InteractionKernel adapter contract boundary. Requires owner-supplied pinned schema and transport."""
from .base import Integration
class Adapter(Integration):
    owner="InteractionKernel"
