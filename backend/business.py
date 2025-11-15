import json
from datetime import date, timedelta

from .db import database, rows, shipment
from .settings import DESK_TIME, ROOT


def route_quote(key, route_id):
    found = rows("SELECT * FROM routes WHERE shipment=? AND id=?", key, route_id)
    if not found:
        raise ValueError("Route does not serve this shipment.")
    route = found[0]
    pallets = shipment(key)["pallets"]
    return {"route": route_id, "operator": route["operator"], "available": route["slots"] >= pallets,
            "cost_inr": route["base_fee"] + route["per_pallet"] * pallets,
            "hours_saved": route["hours_saved"]}


def governing_agreement(freight, citation):
    day = int(freight["dispatch"].replace("-", ""))
    library = json.loads((ROOT / "data/library.json").read_text(encoding="utf-8"))
    for doc in library:
        if doc["id"] + "#1" == citation and doc["kind"] == "claim" and doc["carrier"] == freight["carrier"]:
            if doc["start"] <= day <= doc["end"]:
                return doc
    raise ValueError("Choose the carrier agreement effective at dispatch.")


def claim_terms(key, citation):
    freight = shipment(key)
    doc = governing_agreement(freight, citation)
    damage = rows("SELECT id FROM incidents WHERE shipment=? AND kind='damage'", key)
    if not freight["delivered"] or not damage:
        raise ValueError("A confirmed damage incident and delivery are required.")
    packet = rows("SELECT * FROM damage_packets WHERE shipment=?", key)
    if not packet or not packet[0]["signed_receipt"] or not packet[0]["photo"]:
        raise ValueError("A signed delivery exception and photographs are required.")
    deadline = date.fromisoformat(freight["delivered"]) + timedelta(days=doc["days"])
    return {"agreement": citation, "deadline": str(deadline), "in_window": DESK_TIME[:10] <= str(deadline)}


def preview(key, kind, target):
    if kind == "reroute":
        quote = route_quote(key, target)
        if not quote["available"] or shipment(key)["status"] in ["Delivered", "Rerouted"]:
            raise ValueError("Shipment or capacity is unavailable for transfer.")
        return quote
    if kind == "claim":
        terms = claim_terms(key, target)
        if not terms["in_window"]:
            raise ValueError("Claim window has closed.")
        return terms
    raise ValueError("Unsupported action.")


def commit(proposal):
    key = proposal["shipment"]
    kind = proposal["kind"]
    with database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        previous = connection.execute("SELECT * FROM actions WHERE shipment=? AND kind=?", (key, kind)).fetchone()
        if previous:
            if previous["id"] == proposal["id"]:
                return previous["detail"]
            raise ValueError("An operator already completed this action.")
        details = preview(key, kind, proposal["target"])
        if details != proposal["details"]:
            raise ValueError("Terms changed. Request a fresh proposal.")
        if kind == "reroute":
            connection.execute("UPDATE routes SET slots=slots-? WHERE id=?",
                               (shipment(key)["pallets"], proposal["target"]))
            connection.execute("UPDATE shipments SET status='Rerouted' WHERE id=?", (key,))
        receipt = f"Confirmed {kind} for {key}. " + json.dumps(details)
        connection.execute("INSERT INTO actions VALUES (?, ?, ?, ?)", (proposal["id"], key, kind, receipt))
    return receipt

