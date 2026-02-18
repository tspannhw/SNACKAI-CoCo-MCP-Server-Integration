-- Recreate MCP Server with warehouse configured for SQL execution
CREATE OR REPLACE MCP SERVER DEMO.DEMO.THERMAL_SENSOR_SEMANTIC_VIEW_MCP
FROM SPECIFICATION $$
{
  "version": 1,
  "tools": [
    {
      "name": "thermal_sensor_semantic_view",
      "type": "CORTEX_ANALYST_MESSAGE",
      "identifier": "DEMO.DEMO.THERMAL_SENSOR_SEMANTIC_VIEW",
      "title": "THERMAL_SENSOR_SEMANTIC_VIEW Semantic View",
      "description": "Semantic view for querying thermal sensor data using natural language."
    },
    {
      "name": "sql_exec_tool",
      "type": "SYSTEM_EXECUTE_SQL",
      "title": "SQL Execution Tool",
      "description": "A tool to execute SQL queries against the connected Snowflake database.",
      "config": {
        "warehouse": "MCPWH"
      }
    }
  ]
}
$$;

-- Verify the MCP server was created
DESCRIBE MCP SERVER DEMO.DEMO.THERMAL_SENSOR_SEMANTIC_VIEW_MCP;
