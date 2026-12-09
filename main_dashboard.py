import dash
from dash import dcc, html, dash_table
import requests
import pandas as pd
import socket

# Configuration des serveurs
servers_config = [
    {"nickname": "Kadoc", "hostname": "kadoc.telecomste.net"},
    {"nickname": "Poulette", "hostname": "poulette.telecomste.net"},
]

# Ajouter dynamiquement l'IP et les URLs pour chaque serveur
for server in servers_config:
    server["ip"] = socket.gethostbyname(server["hostname"]) if socket.gethostbyname(server["hostname"]) else "Unresolved"
    server["api_urls"] = {
        "cpu_usage": f"http://{server['hostname']}:8080/metrics/v1/cpu/usage",
        "cpu_core": f"http://{server['hostname']}:8080/metrics/v1/cpu/core",
        "ram_usage": f"http://{server['hostname']}:8080/metrics/v1/ram/usage",
        "disk_usage": f"http://{server['hostname']}:8080/metrics/v1/disk/usage",
    }

# Stockage des moyennes historiques
server_history = {server["nickname"]: {"cpu": [], "ram": [], "disk": []} for server in servers_config}

# Helper Functions
def fetch_data(url):
    """Fetch data from an API."""
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"Error fetching data from {url}: {e}")
        return {}

def check_health(hostname):
    """Check the health of the server."""
    try:
        response = requests.get(f"http://{hostname}:8080/health", timeout=5)
        return "Reachable" if response.status_code == 200 else "Unreachable"
    except Exception as e:
        print(f"Error checking health for {hostname}: {e}")
        return "Unreachable"

def get_server_summary():
    """Generate a summary for all servers."""
    data = []
    for server in servers_config:
        health = check_health(server["hostname"])
        cpu_usage, ram_usage, disk_usage = 0, 0, 0

        if health == "Reachable":
            cpu_data = fetch_data(server["api_urls"]["cpu_usage"])
            if isinstance(cpu_data, list) and len(cpu_data) > 0:
                current_cpu_usage = sum(float(core.get("usage", 0)) for core in cpu_data if "usage" in core) / len(cpu_data)
                server_history[server["nickname"]]["cpu"].append(current_cpu_usage)
                cpu_usage = sum(server_history[server["nickname"]]["cpu"]) / len(server_history[server["nickname"]]["cpu"])

            ram_data = fetch_data(server["api_urls"]["ram_usage"])
            if "usage" in ram_data:
                current_ram_usage = float(ram_data["usage"])
                server_history[server["nickname"]]["ram"].append(current_ram_usage)
                ram_usage = sum(server_history[server["nickname"]]["ram"]) / len(server_history[server["nickname"]]["ram"])

            disk_data = fetch_data(server["api_urls"]["disk_usage"])
            if "usage" in disk_data:
                current_disk_usage = float(disk_data["usage"])
                server_history[server["nickname"]]["disk"].append(current_disk_usage)
                disk_usage = sum(server_history[server["nickname"]]["disk"]) / len(server_history[server["nickname"]]["disk"])

        data.append({
            "Nickname": server["nickname"],
            "Hostname": server["hostname"],
            "IP": server["ip"],
            "Health": health,
            "Average CPU Usage (%)": round(cpu_usage, 2),
            "Average RAM Usage (%)": round(ram_usage, 2),
            "Disk Usage (%)": round(disk_usage, 2),
        })
    return pd.DataFrame(data)

# Layout for Main Dashboard
def main_dashboard_layout():
    return html.Div([
        # Sidebar section
        html.Div([
            html.H2("Server Monitoring", style={"textAlign": "center", "color": "#003366", "fontSize": "28px", "fontWeight": "600", "marginBottom": "30px"}),
            html.Ul([
                html.Li(
                    html.A(
                        f"Details for {server['nickname']}",
                        href=f"http://127.0.0.1:8050",
                        style={"color": "#003366", "textDecoration": "none", "fontSize": "20px", "display": "block", "padding": "10px 0", "borderBottom": "1px solid #444", "transition": "background-color 0.3s"},
                        title=f"Click to view details for {server['nickname']}"
                    ),
                    style={"listStyleType": "none", "margin": "0"}
                ) for server in servers_config
            ],
            style={"padding": "0", "fontSize": "18px", "marginTop": "20px"}),

            html.Li(
                html.A(
                    "Logs",
                    href="http://localhost:8030",
                    target="_blank",
                    style={"color": "#003366", "textDecoration": "none", "fontSize": "20px", "display": "block", "padding": "10px 0", "borderBottom": "1px solid #444", "transition": "background-color 0.3s"},
                    title="View system logs"
                ),
                style={"listStyleType": "none", "margin": "0"}
            ),
        ], style={
            "width": "15%",
            "backgroundColor": "#F0F9F1",
            "padding": "40px",
            "height": "100vh",
            "boxShadow": "4px 0px 15px rgba(0, 0, 0, 0.1)",
            "borderRadius": "10px",
            "position": "fixed",
            "top": "0",
            "left": "0",
            "zIndex": "10",
            "transition": "all 0.3s ease-in-out"
        }),

        # Main content section
        html.Div([
            html.H1("Main Server Monitoring Dashboard", style={"textAlign": "center", "color": "#003366", "fontSize": "32px", "marginTop": "50px"}),
            dash_table.DataTable(
                id="server-table",
                columns=[
                    {"name": "Nickname", "id": "Nickname"},
                    {"name": "Hostname", "id": "Hostname"},
                    {"name": "IP", "id": "IP"},
                    {"name": "Health", "id": "Health"},
                    {"name": "Average CPU Usage (%)", "id": "Average CPU Usage (%)"},
                    {"name": "Average RAM Usage (%)", "id": "Average RAM Usage (%)"},
                    {"name": "Disk Usage (%)", "id": "Disk Usage (%)"},
                ],
                style_table={"width": "100%", "marginTop": "20px", "borderRadius": "8px", "boxShadow": "0px 2px 10px rgba(0, 0, 0, 0.1)", "padding": "15px"},
                style_cell={"textAlign": "center", "padding": "15px", "fontSize": "16px"},
                style_header={"fontWeight": "bold", "backgroundColor": "#4CAF50", "color": "white", "fontSize": "18px"},
                style_data_conditional=[
                    {"if": {"column_id": "Health", "filter_query": "{Health} = 'Unreachable'"}, "backgroundColor": "#FFCCCC", "color": "red", "fontWeight": "bold"},
                    {"if": {"column_id": "Health", "filter_query": "{Health} = 'Reachable'"}, "backgroundColor": "#CCFFCC", "color": "green", "fontWeight": "bold"},
                    {"if": {"column_id": "Average CPU Usage (%)", "filter_query": "{Average CPU Usage (%)} > 80"}, "backgroundColor": "#FFEB3B", "color": "black"},
                    {"if": {"column_id": "Average RAM Usage (%)", "filter_query": "{Average RAM Usage (%)} > 80"}, "backgroundColor": "#FFEB3B", "color": "black"},
                    {"if": {"column_id": "Disk Usage (%)", "filter_query": "{Disk Usage (%)} > 80"}, "backgroundColor": "#FFEB3B", "color": "black"},
                ],
                data=get_server_summary().to_dict("records"),  # Initial data load
            ),
            dcc.Interval(id="update-interval", interval=5000, n_intervals=0),
        ], style={"width": "80%", "marginLeft": "20%", "padding": "20px", "backgroundColor": "#fff", "boxShadow": "0px 2px 10px rgba(0, 0, 0, 0.1)", "borderRadius": "8px", "position": "relative"}),
    ], style={"display": "flex", "flexDirection": "row", "marginTop": "20px", "paddingTop": "50px"})

# Dash app configuration
app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.layout = main_dashboard_layout

@app.callback(
    dash.dependencies.Output("server-table", "data"),
    [dash.dependencies.Input("update-interval", "n_intervals")],
)
def update_main_dashboard(n_intervals):
    df = get_server_summary()
    return df.to_dict("records")

if __name__ == "__main__":
    app.run_server(debug=True, host="0.0.0.0", port=8040) 
