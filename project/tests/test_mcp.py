"""HU-04: herramienta MCP. Filtro: -k mcp."""

import asyncio


def test_mcp_tool_scores_customer(trained, customer):
    from kkbox.mcp_server import predict_churn_risk

    out = predict_churn_risk(customer)
    assert 0 <= out["churn_probability"] <= 1


def test_mcp_tool_rejects_out_of_contract(trained, customer):
    from kkbox.mcp_server import predict_churn_risk

    customer["tenure"] = -3
    assert predict_churn_risk(customer)["error"] == "entrada fuera de contrato"


def test_mcp_server_exposes_tool(trained):
    from kkbox.mcp_server import server

    tools = asyncio.run(server.list_tools())
    assert "predict_churn_risk" in [t.name for t in tools]
