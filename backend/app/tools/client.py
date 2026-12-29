"""How the agent calls the bank tools: through a real MCP client, never by importing the functions.

The server runs inside the app by default. Set MCP_SERVER_URL to use a separate server, for example
a bank's own, without changing the agent.
"""

import json
import os
from typing import Any

import anyio
from mcp import Client

from app.tools.server import server


class ToolFailure(Exception):
    """A tool could not answer. The agent reports this instead of guessing."""


async def _call(name: str, arguments: dict[str, Any]) -> Any:  # noqa: ANN401
    target = os.environ.get("MCP_SERVER_URL") or server
    async with Client(target, read_timeout_seconds=20) as client:
        result = await client.call_tool(name, arguments)
    if result.is_error:
        raise ToolFailure(f"{name}: {result.content[0].text if result.content else 'no details'}")
    data = result.structured_content
    if data is None:
        return json.loads(result.content[0].text)
    # The SDK wraps lists as {"result": [...]}.
    return data["result"] if set(data) == {"result"} else data


def call_tool(name: str, **arguments: Any) -> Any:  # noqa: ANN401
    """Call one bank tool and return plain data. Any failure becomes a ToolFailure."""
    try:
        return anyio.run(_call, name, arguments)
    except ToolFailure:
        raise
    except Exception as error:
        raise ToolFailure(f"{name}: {type(error).__name__}") from error
