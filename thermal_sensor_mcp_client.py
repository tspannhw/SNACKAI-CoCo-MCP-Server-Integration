#!/usr/bin/env python3
import os
import json
import requests
import re
from typing import Optional, Tuple, Any
from tabulate import tabulate

SNOWFLAKE_ACCOUNT = "SFSENORTHAMERICA-TSPANN-AWS1"
MCP_SERVER_PATH = "api/v2/databases/DEMO/schemas/DEMO/mcp-servers/THERMAL_SENSOR_SEMANTIC_VIEW_MCP"

def get_mcp_endpoint():
    account_url = SNOWFLAKE_ACCOUNT.lower()
    return f"https://{account_url}.snowflakecomputing.com/{MCP_SERVER_PATH}"

def call_mcp_server(tool_name: str, arguments: dict, pat_token: Optional[str] = None):
    token = pat_token or os.getenv("SNOWFLAKE_PAT_TOKEN")
    if not token:
        raise ValueError("SNOWFLAKE_PAT_TOKEN environment variable required")
    
    endpoint = get_mcp_endpoint()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments
        }
    }
    
    response = requests.post(endpoint, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()

def list_tools(pat_token: Optional[str] = None):
    token = pat_token or os.getenv("SNOWFLAKE_PAT_TOKEN")
    if not token:
        raise ValueError("SNOWFLAKE_PAT_TOKEN environment variable required")
    
    endpoint = get_mcp_endpoint()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "tools/list"
    }
    
    response = requests.post(endpoint, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()

def extract_sql_from_response(response: dict) -> Optional[str]:
    """Extract SQL query from semantic view response."""
    try:
        if "result" in response:
            content = response["result"].get("content", [])
            for item in content:
                if item.get("type") == "text":
                    text = item.get("text", "")
                    data = json.loads(text)
                    if isinstance(data, list):
                        for entry in data:
                            if "statement" in entry:
                                return entry["statement"]
                            if "sql" in entry:
                                return entry["sql"]
                    elif isinstance(data, dict):
                        if "statement" in data:
                            return data["statement"]
                        if "sql" in data:
                            return data["sql"]
                        if "generated_sql" in data:
                            return data["generated_sql"]
    except (json.JSONDecodeError, KeyError, TypeError):
        pass
    return None

def extract_results_from_response(response: dict) -> Tuple[list, list]:
    """Extract column headers and data rows from SQL execution response."""
    headers = []
    rows = []
    try:
        if "result" in response:
            content = response["result"].get("content", [])
            for item in content:
                if item.get("type") == "text":
                    text = item.get("text", "")
                    data = json.loads(text)
                    if "result_set" in data:
                        result_set = data["result_set"]
                        if "resultSetMetaData" in result_set and "rowType" in result_set["resultSetMetaData"]:
                            headers = [col["name"] for col in result_set["resultSetMetaData"]["rowType"]]
                        if "data" in result_set:
                            rows = result_set["data"]
                        return headers, rows
                    if isinstance(data, list) and len(data) > 0:
                        headers = list(data[0].keys())
                        rows = [list(row.values()) for row in data]
                    elif isinstance(data, dict):
                        if "data" in data:
                            rows_data = data["data"]
                            if rows_data:
                                headers = list(rows_data[0].keys())
                                rows = [list(row.values()) for row in rows_data]
                        elif "columns" in data and "rows" in data:
                            headers = data["columns"]
                            rows = data["rows"]
    except (json.JSONDecodeError, KeyError, TypeError, IndexError):
        pass
    return headers, rows

def format_results_table(headers: list, rows: list) -> str:
    """Format results as a human-readable table."""
    if not headers or not rows:
        return "No data returned."
    return tabulate(rows, headers=headers, tablefmt="pretty", floatfmt=".4f")

def format_results_summary(headers: list, rows: list) -> str:
    """Format results with summary statistics."""
    if not headers or not rows:
        return "No data returned."
    
    output = []
    output.append("=" * 60)
    output.append("QUERY RESULTS")
    output.append("=" * 60)
    output.append(f"Rows returned: {len(rows)}")
    output.append(f"Columns: {', '.join(headers)}")
    output.append("-" * 60)
    
    output.append(tabulate(rows[:20], headers=headers, tablefmt="pretty", floatfmt=".4f"))
    
    if len(rows) > 20:
        output.append(f"\n... and {len(rows) - 20} more rows")
    
    output.append("-" * 60)
    
    for i, header in enumerate(headers):
        try:
            values = [row[i] for row in rows if row[i] is not None]
            numeric_values = [float(v) for v in values if isinstance(v, (int, float)) or (isinstance(v, str) and v.replace('.', '').replace('-', '').isdigit())]
            if numeric_values:
                output.append(f"\n{header} Statistics:")
                output.append(f"  Min: {min(numeric_values):.4f}")
                output.append(f"  Max: {max(numeric_values):.4f}")
                output.append(f"  Avg: {sum(numeric_values)/len(numeric_values):.4f}")
        except (ValueError, TypeError):
            pass
    
    return "\n".join(output)

def query_thermal_sensors(question: str, pat_token: Optional[str] = None):
    """Query the thermal sensor semantic view."""
    return call_mcp_server(
        tool_name="thermal_sensor_semantic_view",
        arguments={"message": question},
        pat_token=pat_token
    )

def execute_sql(sql_query: str, pat_token: Optional[str] = None):
    """Execute a SQL query via the MCP server."""
    return call_mcp_server(
        tool_name="sql_exec_tool",
        arguments={"sql": sql_query},
        pat_token=pat_token
    )

def query_and_execute(question: str, pat_token: Optional[str] = None, verbose: bool = True) -> dict:
    """
    Query semantic view, extract generated SQL, execute it, and return formatted results.
    
    Args:
        question: Natural language question for the semantic view
        pat_token: Personal Access Token (optional, uses env var if not provided)
        verbose: Print progress messages
    
    Returns:
        Dictionary with question, generated_sql, raw_response, headers, rows, formatted_output
    """
    result = {
        "question": question,
        "generated_sql": None,
        "semantic_response": None,
        "sql_response": None,
        "headers": [],
        "rows": [],
        "formatted_output": "",
        "error": None
    }
    
    if verbose:
        print(f"\n{'='*60}")
        print(f"QUESTION: {question}")
        print('='*60)
    
    try:
        if verbose:
            print("\n[1] Querying semantic view...")
        semantic_response = query_thermal_sensors(question, pat_token)
        result["semantic_response"] = semantic_response
        
        sql = extract_sql_from_response(semantic_response)
        result["generated_sql"] = sql
        
        if verbose:
            if sql:
                print(f"\n[2] Generated SQL:\n{sql}")
            else:
                print("\n[2] No SQL extracted from semantic view response.")
                print("    Raw response:")
                print(json.dumps(semantic_response, indent=2))
        
        if sql:
            if verbose:
                print("\n[3] Executing SQL...")
            sql_response = execute_sql(sql, pat_token)
            result["sql_response"] = sql_response
            
            headers, rows = extract_results_from_response(sql_response)
            result["headers"] = headers
            result["rows"] = rows
            
            formatted = format_results_summary(headers, rows)
            result["formatted_output"] = formatted
            
            if verbose:
                print(f"\n{formatted}")
        else:
            headers, rows = extract_results_from_response(semantic_response)
            if headers and rows:
                result["headers"] = headers
                result["rows"] = rows
                formatted = format_results_summary(headers, rows)
                result["formatted_output"] = formatted
                if verbose:
                    print(f"\n{formatted}")
            else:
                result["formatted_output"] = "Could not extract structured results."
                if verbose:
                    print("\nCould not extract structured results from response.")
                    
    except Exception as e:
        result["error"] = str(e)
        if verbose:
            print(f"\nERROR: {e}")
    
    return result

def interactive_mode(pat_token: Optional[str] = None):
    """Run in interactive mode, allowing multiple questions."""
    print("\n" + "="*60)
    print("THERMAL SENSOR MCP CLIENT - Interactive Mode")
    print("="*60)
    print("Type your questions about thermal sensor data.")
    print("Commands: 'quit' to exit, 'tools' to list available tools")
    print("="*60)
    
    while True:
        try:
            question = input("\n> ").strip()
            if not question:
                continue
            if question.lower() in ('quit', 'exit', 'q'):
                print("Goodbye!")
                break
            if question.lower() == 'tools':
                tools = list_tools(pat_token)
                print("\nAvailable Tools:")
                for tool in tools.get("result", {}).get("tools", []):
                    print(f"  - {tool.get('name')}: {tool.get('description', 'No description')}")
                continue
            
            query_and_execute(question, pat_token)
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    import sys
    
    print("=" * 60)
    print("THERMAL SENSOR MCP SERVER CLIENT")
    print("=" * 60)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_mode()
    else:
        print("\n1. Listing available tools...")
        try:
            tools = list_tools()
            for tool in tools.get("result", {}).get("tools", []):
                print(f"   - {tool.get('name')}: {tool.get('description', '')[:60]}...")
        except Exception as e:
            print(f"   Error: {e}")
        
        print("\n2. Querying semantic view and executing generated SQL...")
        questions = [
            "What is the average temperature in celsius?",
            "Show me the top 5 hottest sensor readings",
            "How many total sensor readings are there?"
        ]
        
        for q in questions:
            query_and_execute(q)
        
        print("\n" + "="*60)
        print("Run with --interactive for interactive mode")
        print("="*60)
