# Thermal Sensor MCP Server Client

A Python client for interacting with the Snowflake MCP Server `THERMAL_SENSOR_SEMANTIC_VIEW_MCP`.

## Overview

This client provides programmatic access to thermal sensor data via Snowflake's Model Context Protocol (MCP) server. It supports natural language queries through Cortex Analyst and direct SQL execution.

## Prerequisites

- Python 3.8+
- Snowflake account with MCP server access
- Personal Access Token (PAT) with appropriate permissions

## Installation

```bash
pip install requests
```

## Configuration

Set your Snowflake PAT token as an environment variable:

```bash
export SNOWFLAKE_PAT_TOKEN="your_pat_token_here"
```

Or pass it directly to functions via the `pat_token` parameter.

## MCP Server Details

| Property | Value |
|----------|-------|
| Database | `DEMO` |
| Schema | `DEMO` |
| Server Name | `THERMAL_SENSOR_SEMANTIC_VIEW_MCP` |
| Endpoint | `https://sfsenorthamerica_tspann_aws1.snowflakecomputing.com/api/v2/databases/DEMO/schemas/DEMO/mcp-servers/THERMAL_SENSOR_SEMANTIC_VIEW_MCP` |

### Available Tools

| Tool Name | Type | Description |
|-----------|------|-------------|
| `thermal_sensor_semantic_view` | CORTEX_ANALYST_MESSAGE | Natural language queries against thermal sensor data |
| `sql_exec_tool` | SYSTEM_EXECUTE_SQL | Execute raw SQL queries |

## Usage

### Run the Demo

```bash
python3 thermal_sensor_mcp_client.py
```

### Import as a Module

```python
from thermal_sensor_mcp_client import (
    list_tools,
    query_thermal_sensors,
    execute_sql
)

# List available tools
tools = list_tools()

# Natural language query via Cortex Analyst
result = query_thermal_sensors("What is the average temperature?")

# Direct SQL execution
result = execute_sql("SELECT * FROM DEMO.DEMO.THERMAL_SENSORS LIMIT 10")
```

## API Reference

### `list_tools(pat_token=None)`

Lists all available tools on the MCP server.

**Returns:** JSON-RPC response with tool definitions

### `query_thermal_sensors(question, pat_token=None)`

Queries the thermal sensor semantic view using natural language.

**Parameters:**
- `question` (str): Natural language question about thermal sensor data

**Returns:** JSON-RPC response with query results

### `execute_sql(sql_query, pat_token=None)`

Executes a raw SQL query against Snowflake.

**Parameters:**
- `sql_query` (str): SQL statement to execute

**Returns:** JSON-RPC response with query results

### `call_mcp_server(tool_name, arguments, pat_token=None)`

Low-level function to call any MCP tool.

**Parameters:**
- `tool_name` (str): Name of the MCP tool
- `arguments` (dict): Tool-specific arguments

**Returns:** JSON-RPC response

## Example Queries

```python
# Temperature analytics
query_thermal_sensors("What is the maximum temperature recorded today?")
query_thermal_sensors("Show me sensors with temperatures above 80 degrees")
query_thermal_sensors("What is the average temperature by sensor location?")

# Direct SQL
execute_sql("SELECT sensor_id, temperature, timestamp FROM DEMO.DEMO.THERMAL_SENSORS ORDER BY timestamp DESC LIMIT 5")
```

## Troubleshooting

| Error | Solution |
|-------|----------|
| `SNOWFLAKE_PAT_TOKEN environment variable required` | Set the PAT token environment variable or pass it to functions |
| `401 Unauthorized` | Verify your PAT token is valid and has MCP server access |
| `404 Not Found` | Verify the MCP server exists in `DEMO.DEMO` |

## License

MIT
