"""Read-only shipment MCP server, scoped to the selected case."""
import os
from datetime import datetime

from mcp.server.fastmcp import FastMCP

from .db import rows, shipment
from .settings import DESK_TIME

server = FastMCP("Shipment records")
KEY = os.environ["CASE_SHIPMENT"]


@server.tool()
def get_shipment() -> dict:
    """Read shipment status, lane, pallet count and dispatch date."""
    return shipment(KEY)


@server.tool()
def get_tracking_events() -> list[dict]:
    """Read the latest confirmed scans and the age of each observation."""
    events = rows("SELECT * FROM scans WHERE shipment=? ORDER BY stamp DESC LIMIT 8", KEY)
    for event in events:
        age = datetime.fromisoformat(DESK_TIME) - datetime.fromisoformat(event["stamp"])
        event["stale"] = age.total_seconds() > 6 * 3600
    return events


@server.tool()
def get_incident_details() -> list[dict]:
    """Look up driver or receiver reports with incident reference IDs."""
    return rows("""
        SELECT incidents.*, signed_receipt, photo FROM incidents
        LEFT JOIN damage_packets USING (shipment) WHERE shipment=? LIMIT 8
    """, KEY)


@server.tool()
def get_customer_order() -> dict:
    """Retrieve the customer's promised delivery time."""
    record = shipment(KEY)
    return {"customer": record["customer"], "promised": record["promised"]}


@server.tool()
def get_previous_case() -> list[dict]:
    """Read confirmed dispatch actions for this shipment."""
    return rows("SELECT * FROM actions WHERE shipment=? LIMIT 8", KEY)


if __name__ == "__main__":
    server.run()

