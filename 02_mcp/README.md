# 2. MCP

Serves the network tools over MCP (Model Context Protocol), so the agent reaches the network through a standard
server instead of calling it directly.

**Uses:** [1. Network](../01_network/) for the tools · **Used by:** [4. Agent](../04_agent/), through `MCPBridge` in [`agentkit.py`](../04_agent/agentkit.py).

## Files

| File | Role |
|---|---|
| [`network_mcp.py`](network_mcp.py) | MCP server for the 13 network tools of `network.py` (stdio, or HTTP with `--http`) |

![MCP](mcp.svg)

## How it works

The server runs as its own process on the same database as the agent. The agent asks it for its tools (`tools/list`)
and gets each tool's description and allowed values, then calls them. Errors come back as readable messages, so the
model can correct a call.

## Tools

| Tool | What it does | Type |
|---|---|---|
| `get_overview` · `check_intents` | alarms by severity; which goals are violated and by which assets | read |
| `list_assets` · `get_asset` | inventory, and the full status of one asset | read |
| `trace_path` · `impact_of` | path from an asset to the core; everything that depends on it | read |
| `search_logs` · `forecast` | today's logs; state later today | read |
| `get_drive_test` · `get_cell_parameters` | drive-test rows and nearby cells (TeleLogs cases) | read |
| `update_config` · `restart_asset` · `tune_cell` | change a setting, restart a site or gateway, tune one radio parameter | change, needs approval |

Three more tools stay local in the agent: `search_knowledge` ([3. Knowledge](../03_knowledge/)), `open_ticket` and `list_tickets`.
