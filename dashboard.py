import streamlit as st
import pandas as pd
import os
import json
import requests
from typing import Optional, Tuple

st.set_page_config(
    page_title="Thermal Sensor Dashboard",
    page_icon="🌡️",
    layout="wide"
)

st.markdown("""
<style>
    /* Blade Runner dark neon theme */
    .stApp {
        background: linear-gradient(135deg, #0a0a0f 0%, #1a1a2e 50%, #0f0f1a 100%);
    }
    
    /* Main content area */
    .main .block-container {
        background: transparent;
    }
    
    /* Metrics with neon glow */
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #16213e 0%, #1a1a2e 100%);
        border: 1px solid #ff2a6d;
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 0 15px rgba(255, 42, 109, 0.3), inset 0 0 20px rgba(5, 217, 232, 0.1);
    }
    
    [data-testid="stMetricLabel"] {
        color: #05d9e8 !important;
        text-shadow: 0 0 10px #05d9e8;
    }
    
    [data-testid="stMetricValue"] {
        color: #ff2a6d !important;
        text-shadow: 0 0 15px #ff2a6d;
    }
    
    /* Headers with neon effect */
    h1, h2, h3 {
        color: #05d9e8 !important;
        text-shadow: 0 0 20px #05d9e8, 0 0 40px #05d9e8;
    }
    
    /* Subheaders */
    .stSubheader {
        color: #d1f7ff !important;
    }
    
    /* Container borders with neon */
    [data-testid="stVerticalBlock"] > div:has(> [data-testid="stContainer"]) {
        border-color: #ff2a6d !important;
    }
    
    /* Sidebar dark theme */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a0a0f 0%, #16213e 100%);
        border-right: 1px solid #05d9e8;
    }
    
    [data-testid="stSidebar"] h2 {
        color: #ff2a6d !important;
        text-shadow: 0 0 10px #ff2a6d;
    }
    
    /* Text colors */
    p, span, label {
        color: #d1f7ff !important;
    }
    
    /* Dataframe styling */
    .stDataFrame {
        border: 1px solid #05d9e8;
        border-radius: 5px;
        box-shadow: 0 0 10px rgba(5, 217, 232, 0.3);
    }
    
    /* Buttons with neon */
    .stButton > button {
        background: linear-gradient(145deg, #16213e 0%, #1a1a2e 100%);
        border: 1px solid #ff2a6d;
        color: #05d9e8 !important;
        box-shadow: 0 0 10px rgba(255, 42, 109, 0.4);
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        box-shadow: 0 0 20px rgba(255, 42, 109, 0.8), 0 0 30px rgba(5, 217, 232, 0.5);
        border-color: #05d9e8;
    }
    
    /* Input fields */
    .stTextInput > div > div > input {
        background: #16213e !important;
        border: 1px solid #05d9e8 !important;
        color: #d1f7ff !important;
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background: #16213e !important;
        border: 1px solid #05d9e8 !important;
        color: #05d9e8 !important;
    }
    
    /* Code blocks */
    .stCodeBlock {
        border: 1px solid #ff2a6d;
        box-shadow: 0 0 10px rgba(255, 42, 109, 0.3);
    }
    
    /* Charts */
    .stBarChart {
        filter: hue-rotate(180deg) saturate(1.5);
    }
    
    /* Spinner */
    .stSpinner > div {
        border-color: #ff2a6d transparent transparent transparent !important;
    }
    
    /* Warning/Info boxes */
    .stAlert {
        background: #16213e !important;
        border: 1px solid #ff2a6d !important;
    }
    
    /* Container with border */
    [data-testid="stContainer"] {
        border-color: #05d9e8 !important;
        background: rgba(22, 33, 62, 0.5);
    }
</style>
""", unsafe_allow_html=True)

SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "")
MCP_SERVER_PATH = os.getenv("MCP_SERVER_PATH", "")

def get_mcp_endpoint():
    account_url = SNOWFLAKE_ACCOUNT.lower()
    return f"https://{account_url}.snowflakecomputing.com/{MCP_SERVER_PATH}"

def call_mcp_server(tool_name: str, arguments: dict, pat_token: str):
    endpoint = get_mcp_endpoint()
    headers = {
        "Authorization": f"Bearer {pat_token}",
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

def extract_sql_from_response(response: dict) -> Optional[str]:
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
                    elif isinstance(data, dict) and "statement" in data:
                        return data["statement"]
    except (json.JSONDecodeError, KeyError, TypeError):
        pass
    return None

def extract_results_from_response(response: dict) -> Tuple[list, list]:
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
    except (json.JSONDecodeError, KeyError, TypeError, IndexError):
        pass
    return headers, rows

def query_semantic_view(question: str, pat_token: str):
    return call_mcp_server("thermal_sensor_semantic_view", {"message": question}, pat_token)

def execute_sql(sql: str, pat_token: str):
    return call_mcp_server("sql_exec_tool", {"sql": sql}, pat_token)

def query_and_execute(question: str, pat_token: str) -> Tuple[list, list, Optional[str]]:
    semantic_response = query_semantic_view(question, pat_token)
    sql = extract_sql_from_response(semantic_response)
    if sql:
        sql_response = execute_sql(sql, pat_token)
        headers, rows = extract_results_from_response(sql_response)
        return headers, rows, sql
    return [], [], sql

@st.cache_data(ttl=60)
def fetch_dashboard_data(pat_token: str):
    data = {}
    
    headers, rows, sql = query_and_execute("What is the average temperature in celsius?", pat_token)
    if rows:
        data["avg_temp"] = float(rows[0][2]) if len(rows[0]) > 2 else None
        data["start_date"] = rows[0][0] if rows[0][0] else None
        data["end_date"] = rows[0][1] if len(rows[0]) > 1 else None
    
    headers, rows, sql = query_and_execute("How many total sensor readings are there?", pat_token)
    if rows:
        data["total_readings"] = int(rows[0][0]) if rows[0][0] else 0
    
    headers, rows, sql = query_and_execute("What is the minimum temperature in celsius?", pat_token)
    if rows:
        for i, h in enumerate(headers):
            if "MIN" in h.upper() or "TEMP" in h.upper():
                try:
                    val = float(rows[0][i]) if rows[0][i] else None
                    if val and val > 0:
                        data["min_temp"] = val
                        break
                except (ValueError, TypeError):
                    pass
    
    headers, rows, sql = query_and_execute("What is the maximum temperature in celsius?", pat_token)
    if rows:
        for i, h in enumerate(headers):
            if "MAX" in h.upper() or "TEMP" in h.upper():
                try:
                    val = float(rows[0][i]) if rows[0][i] else None
                    if val:
                        data["max_temp"] = val
                        break
                except (ValueError, TypeError):
                    pass
    
    headers, rows, sql = query_and_execute("What is the average CPU usage percentage?", pat_token)
    if rows:
        for i, h in enumerate(headers):
            if "CPU" in h.upper() or "AVG" in h.upper():
                try:
                    data["avg_cpu"] = float(rows[0][i]) if rows[0][i] else None
                    break
                except (ValueError, TypeError):
                    pass
    
    headers, rows, sql = query_and_execute("What is the average memory usage percentage?", pat_token)
    if rows:
        for i, h in enumerate(headers):
            if "MEMORY" in h.upper() or "AVG" in h.upper():
                try:
                    data["avg_memory"] = float(rows[0][i]) if rows[0][i] else None
                    break
                except (ValueError, TypeError):
                    pass
    
    headers, rows, sql = query_and_execute("How many unique sensors are there?", pat_token)
    if rows:
        try:
            data["sensor_count"] = int(rows[0][0]) if rows[0][0] else 0
        except (ValueError, TypeError):
            data["sensor_count"] = 0
    
    return data

@st.cache_data(ttl=60)
def fetch_recent_readings(pat_token: str) -> pd.DataFrame:
    headers, rows, sql = query_and_execute("Show me the 10 most recent sensor readings", pat_token)
    if headers and rows:
        return pd.DataFrame(rows, columns=headers)
    return pd.DataFrame()

@st.cache_data(ttl=60)
def fetch_hottest_readings(pat_token: str) -> pd.DataFrame:
    headers, rows, sql = query_and_execute("Show me the top 5 hottest sensor readings", pat_token)
    if headers and rows:
        return pd.DataFrame(rows, columns=headers)
    return pd.DataFrame()

pat_token = os.getenv("SNOWFLAKE_PAT_TOKEN", "")

st.title("🌡️ Thermal Sensor Dashboard")
st.caption("Real-time thermal sensor monitoring powered by Snowflake MCP Server")

with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("""
    This dashboard queries live data via the **Snowflake MCP Server**.
    
    **Data Source:**
    - `DEMO.DEMO.THERMAL_SENSOR_DATA`
    - `DEMO.DEMO.THERMAL_SENSOR_SEMANTIC_VIEW`
    
    **MCP Server:**
    - `THERMAL_SENSOR_SEMANTIC_VIEW_MCP`
    """)
    
    st.divider()
    
    if not pat_token:
        st.warning("⚠️ PAT token not found. Set SNOWFLAKE_PAT_TOKEN in .env file.")
    else:
        st.success("✅ Authenticated")
    
    st.divider()
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()

if not pat_token:
    st.error("No PAT token configured. Please set SNOWFLAKE_PAT_TOKEN in the .env file.")
    st.stop()

with st.spinner("Fetching live data from MCP Server..."):
    try:
        data = fetch_dashboard_data(pat_token)
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        st.stop()

avg_temp = data.get("avg_temp", 0) or 0
min_temp = data.get("min_temp", 0) or 0
max_temp = data.get("max_temp", 0) or 0
total_readings = data.get("total_readings", 0) or 0
sensor_count = data.get("sensor_count", 0) or 0
avg_cpu = data.get("avg_cpu", 0) or 0
avg_memory = data.get("avg_memory", 0) or 0
start_date = data.get("start_date", "N/A")
end_date = data.get("end_date", "N/A")

st.subheader("Key Metrics")
with st.container(horizontal=True):
    st.metric(
        "Avg Temperature (°C)",
        f"{avg_temp:.2f}°C",
        help="Live query via semantic view",
        border=True
    )
    st.metric("Min Temperature", f"{min_temp:.2f}°C", border=True)
    st.metric("Max Temperature", f"{max_temp:.2f}°C", border=True)
    st.metric("Total Readings", f"{total_readings:,}", border=True)

with st.container(horizontal=True):
    st.metric("Active Sensors", sensor_count, border=True)
    st.metric("Avg CPU (%)", f"{avg_cpu:.1f}%", border=True)
    st.metric("Avg Memory (%)", f"{avg_memory:.1f}%", border=True)

col1, col2 = st.columns(2)

with col1:
    with st.container(border=True):
        st.subheader("📈 Temperature Overview")
        if avg_temp or min_temp or max_temp:
            temp_data = pd.DataFrame({
                "Metric": ["Average", "Minimum", "Maximum"],
                "Temperature (°C)": [avg_temp, min_temp, max_temp]
            })
            st.bar_chart(temp_data.set_index("Metric"), use_container_width=True)
        else:
            st.info("No temperature data available")

with col2:
    with st.container(border=True):
        st.subheader("📊 Data Range")
        st.write(f"**First Reading:** {start_date}")
        st.write(f"**Last Reading:** {end_date}")
        if max_temp and min_temp:
            temp_range = max_temp - min_temp
            st.write(f"**Temperature Range:** {temp_range:.2f}°C")

with st.container(border=True):
    st.subheader("🔥 Top 5 Hottest Readings")
    try:
        hot_df = fetch_hottest_readings(pat_token)
        if not hot_df.empty:
            display_cols = [c for c in hot_df.columns if "START_DATE" not in c and "END_DATE" not in c]
            st.dataframe(hot_df[display_cols], hide_index=True, use_container_width=True)
        else:
            st.info("No data available")
    except Exception as e:
        st.error(f"Error: {e}")

with st.container(border=True):
    st.subheader("💬 Ask a Question")
    user_question = st.text_input("Ask about thermal sensor data:", placeholder="e.g., What is the average temperature today?")
    if user_question:
        with st.spinner("Querying MCP Server..."):
            try:
                headers, rows, sql = query_and_execute(user_question, pat_token)
                if sql:
                    with st.expander("Generated SQL", expanded=False):
                        st.code(sql, language="sql")
                if headers and rows:
                    result_df = pd.DataFrame(rows, columns=headers)
                    st.dataframe(result_df, hide_index=True, use_container_width=True)
                else:
                    st.warning("No results returned")
            except Exception as e:
                st.error(f"Error: {e}")
