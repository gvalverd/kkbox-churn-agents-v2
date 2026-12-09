"""Servidor MCP: la misma puntuación como herramienta para agentes (Claude, Cursor...).

Ejecutar por stdio:  python -m kkbox.mcp_server
En Claude Code:      claude mcp add kkbox -- python -m kkbox.mcp_server

El SDK de MCP para Python cambió de nombre en la versión 2: FastMCP pasó a
llamarse MCPServer. Este import funciona con las dos.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from .schema import Customer
from .service import score

try:  # mcp >= 2
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

server = _Server("kkbox")


@server.tool()
def predict_churn_risk(customer: dict[str, Any]) -> dict[str, Any]:
    """Probabilidad de baja de un cliente y si compensa contactarle.

    `customer` sigue el contrato de kkbox.schema.Customer (sin identificadores ni género).
    Devuelve churn_probability, contact, expected_saving_eur y model_version.
    """
    try:
        return score(Customer.model_validate(customer)).model_dump()
    except ValidationError as exc:
        return {"error": "entrada fuera de contrato", "details": exc.errors(include_url=False)}


if __name__ == "__main__":
    server.run()
