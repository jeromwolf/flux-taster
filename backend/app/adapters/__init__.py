"""
Adapters Package - Protocol Adapters Module

Support for various protocols (SOAP, REST, etc.)
"""
from app.adapters.base import ProtocolAdapter, AdapterRequest, AdapterResponse
from app.adapters.registry import AdapterRegistry
from app.adapters.soap_adapter import SOAPAdapter
from app.adapters.rest_adapter import RESTAdapter

# Auto-register adapters
AdapterRegistry.register("SOAP", SOAPAdapter)
AdapterRegistry.register("REST", RESTAdapter)

__all__ = [
    "ProtocolAdapter",
    "AdapterRequest",
    "AdapterResponse",
    "AdapterRegistry",
    "SOAPAdapter",
    "RESTAdapter",
]
