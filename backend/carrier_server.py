"""Carrier MCP server. Only the approval worker opens a write session."""
import os

from mcp.server.fastmcp import FastMCP

from .business import claim_terms, commit, route_quote
from .db import rows

server = FastMCP("Carrier desk")
KEY = os.environ["CASE_SHIPMENT"]


@server.tool()
def get_alternative_routes() -> list[dict]:
    """Find transfer options offered on this shipment."""
    return rows("SELECT id, operator, hours_saved FROM routes WHERE shipment=?", KEY)


@server.tool()
def get_carrier_capacity(route_id: str) -> list[dict]:
    """Read unreserved pallet positions for a route."""
    return rows("SELECT id, slots FROM routes WHERE shipment=? AND id=?", KEY, route_id)


@server.tool()
def calculate_resolution_cost(route_id: str) -> dict:
    """Calculate an incremental route quote in Indian rupees."""
    return route_quote(KEY, route_id)


@server.tool()
def calculate_claim_deadline(citation: str) -> dict:
    """Check damage incident and filing window using a retrieved agreement citation."""
    return claim_terms(KEY, citation)


if os.getenv("CASE_MODE") == "approved":
    @server.tool()
    def execute_approved_action(proposal: dict) -> str:
        """Apply a human-approved proposal to the simulated dispatch ledger."""
        if proposal["shipment"] != KEY:
            raise ValueError("Shipment mismatch.")
        return commit(proposal)


if __name__ == "__main__":
    server.run()

