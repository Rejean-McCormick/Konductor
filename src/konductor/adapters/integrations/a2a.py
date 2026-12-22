"""A2A adapter contract boundary. Requires owner-supplied pinned schema and transport."""
from .base import Integration
class Adapter(Integration):
    owner="A2A"
