# 2. MCP

| File | Role |
|---|---|
| [`network_mcp.py`](../pulsenet/02_mcp/network_mcp.py) | MCP server for the 13 network tools of `network.py` (stdio, or HTTP with `--http`) |
| [`agentkit.py`](../agentkit.py) | `MCPBridge` and `mcp_to_tool`: the client that turns the server's tools into tools of the agent loop |

![MCP](images/mcp.svg)

| Tool | What it does | Type | Over MCP | Approval |
|---|---|---|---|---|
| `get_overview` | alarms sorted by severity, counts per district | read | ✅ | |
| `check_intents` | which goals are violated, and by which assets | read | ✅ | |
| `list_assets` · `get_asset` | inventory and full status of one asset | read | ✅ | |
| `trace_path` | hop-by-hop path from an asset to the core | read | ✅ | |
| `impact_of` | blast radius: everything that depends on an asset | read | ✅ | |
| `search_logs` | today's logs | read | ✅ | |
| `forecast` | state later today (traffic profile, battery and temperature trends) | read | ✅ | |
| `get_drive_test` · `get_cell_parameters` | drive-test rows and the cells around a site (TeleLogs cases) | read | ✅ | |
| `update_config` | `second_carrier`, `energy_saving`, `state` (backup link), `migrate_to` (workloads), `network_access` (quarantine) | change | ✅ | ✅ |
| `restart_asset` | restart a cell site or IoT gateway; out of service for 5 minutes, may fail on a site with repeated PSU faults | change | ✅ | ✅ |
| `tune_cell` | one radio parameter: `digital_tilt`, `pci`, `handover_hysteresis_db`, `handover_offset_db` | change | ✅ | ✅ |
| `search_knowledge` | hybrid retrieval over runbooks, incidents and standards | read | | |
| `open_ticket` · `list_tickets` | hand work to a field team; avoid duplicates | ticket | | |

Schemas, argument descriptions and allowed values come from the server's `tools/list`. Errors come back as readable
messages, so the model can correct a call. The server runs as its own process over stdio
(`uv run network_mcp.py --workdir ...`) on the same database as the agent.
