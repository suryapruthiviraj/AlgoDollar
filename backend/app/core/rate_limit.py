from slowapi import Limiter
from slowapi.util import get_remote_address

# Shared limiter instance used by FastAPI middleware and route decorators.
limiter = Limiter(key_func=get_remote_address, default_limits=["200/minute"])
