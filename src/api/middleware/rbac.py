from enum import Enum
from typing import Any
from fastapi import Header, HTTPException


class Role(str, Enum):
    rd_engineer = "rd_engineer"
    supply_chain = "supply_chain"
    customer_facing = "customer_facing"


async def get_current_user(x_user_id: str | None = Header(default=None)) -> dict[str, Any]:
    """Extract the current user from the X-User-ID header.

    Returns a dict with ``user_id`` and ``role`` keys.  The role is derived
    from a simple lookup; in production this would be replaced by a proper
    auth / identity provider.
    """
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="Missing X-User-ID header")

    # Stub role resolution – replace with real lookup
    role = _resolve_role(x_user_id)
    return {"user_id": x_user_id, "role": role}


def _resolve_role(user_id: str) -> Role:
    """Resolve a user ID to a role.

    Placeholder implementation: IDs prefixed with ``sc_`` map to
    *supply_chain*, ``cf_`` to *customer_facing*; everything else is
    *rd_engineer*.
    """
    if user_id.startswith("sc_"):
        return Role.supply_chain
    if user_id.startswith("cf_"):
        return Role.customer_facing
    return Role.rd_engineer


# ---------------------------------------------------------------------------
# Field-level filtering
# ---------------------------------------------------------------------------

# Fields stripped per role (cumulative – customer_facing removes everything
# supply_chain does, plus more).
_SUPPLY_CHAIN_STRIP = {"percentage", "source_reference"}
_CUSTOMER_FACING_STRIP = _SUPPLY_CHAIN_STRIP | {"ingredient_id", "proposed_composition"}


class RBACFilter:
    """Filter response payloads according to the caller's role."""

    def __init__(self, role: Role):
        self.role = role

    def apply(self, data: dict[str, Any]) -> dict[str, Any]:
        return filter_response(data, self.role)


def filter_response(data: dict[str, Any], role: Role) -> dict[str, Any]:
    """Return a copy of *data* with fields removed based on *role*.

    Works recursively on nested dicts and lists.
    """
    if role == Role.rd_engineer:
        return data

    strip_keys = (
        _CUSTOMER_FACING_STRIP if role == Role.customer_facing else _SUPPLY_CHAIN_STRIP
    )
    return _strip(data, strip_keys)


def _strip(obj: Any, keys: set[str]) -> Any:
    if isinstance(obj, dict):
        return {k: _strip(v, keys) for k, v in obj.items() if k not in keys}
    if isinstance(obj, list):
        return [_strip(item, keys) for item in obj]
    return obj
