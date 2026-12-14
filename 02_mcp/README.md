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
| `trace_path` · `impact_of` | path from an asset to the internet, with ducts; what would be cut off or overloaded if it failed | read |
| `search_logs` · `get_change_log` | alarms and device events; changes made by staff | read |
| `get_traffic` | flows through an asset in the last 10 minutes (source, destination, port, volume, what the device did), like NetFlow | read |
| `forecast` | load at a later hour (default the 13:00 peak), batteries and temperatures from their trend | read |
| `save_evidence` | writes the raw log lines, changes, readings and flows of chosen assets to a file (`EVD-0001`) the engineer downloads from the dashboard | read, writes a file |
| `update_config` · `restart_asset` | change a setting (route filter, firewall rule, QoS policy, management access, PCI, gateway traffic, DDoS scrubbing, ...), restart a site, gateway or DNS resolver | change, needs approval |

Three more tools stay local in the agent: `search_knowledge` ([3. Knowledge](../03_knowledge/)), `open_ticket` and `list_tickets`.
