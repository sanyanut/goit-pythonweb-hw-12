"""
Rate limiter configuration module.

Provides a shared :class:`slowapi.Limiter` instance used
to apply rate-limiting to API endpoints.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
