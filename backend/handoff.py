"""Blocking A2A 0.3 message exchange over local HTTP."""
from uuid import uuid4

import httpx

from .models import Handoff
from .settings import SPECIALIST_URL


async def request_resolution(assignment):
    async with httpx.AsyncClient(timeout=180, trust_env=False) as client:
        response = await client.get(SPECIALIST_URL + ".well-known/agent-card.json")
        response.raise_for_status()
        card = response.json()
        if not any(skill["id"] == "resolve" for skill in card["skills"]):
            raise ValueError("The specialist does not advertise the resolution skill.")
        message_id = str(uuid4())
        message = {"kind": "message", "messageId": message_id, "role": "user",
                   "parts": [{"kind": "data", "data": assignment.model_dump()}]}
        response = await client.post(SPECIALIST_URL, json={
            "jsonrpc": "2.0", "method": "message/send", "id": message_id, "params": {"message": message},
        })
        response.raise_for_status()
        envelope = response.json()
        if "error" in envelope:
            raise ValueError("Specialist could not finish the assignment. Check its terminal.")
        return Handoff.model_validate(envelope["result"]["parts"][0]["data"])

