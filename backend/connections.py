import os
import sys
from contextlib import asynccontextmanager

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

from .settings import DATA, ROOT


@asynccontextmanager
async def tool_session(server, shipment_id, mode="read"):
    env = {"CASE_SHIPMENT": shipment_id, "CASE_MODE": mode, "LOGIRESOLVE_DATA": str(DATA)}
    for name in ["SYSTEMROOT", "TEMP", "TMP", "PATH"]:
        if name in os.environ:
            env[name] = os.environ[name]
    client = MultiServerMCPClient({server: {
        "transport": "stdio", "command": sys.executable,
        "args": ["-m", f"logiresolve.{server}_server"], "cwd": str(ROOT), "env": env,
    }})
    async with client.session(server) as session:
        yield await load_mcp_tools(session)

