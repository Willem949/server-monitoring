import dash
from dash import dcc, html, Input, Output
import plotly.graph_objects as go
import requests
import numpy as np
import psutil
import socket
import time
import threading
import datetime

# Initialize the Dash app
app = dash.Dash(__name__)

# Shared cache for storing metrics
data_cache = {
    "timestamps": [],
    "cpu_usage": [],
    "cpu_avg": [],
    "ram_usage": [],
    "disk_usage": [],
    "num_cores": 0
}

# Function to fetch metrics
def get_cpu_usage():
    try:
        usage_response = requests.get("http://localhost:8000/metrics/v1/cpu/usage")
        usage_data = usage_response.json()

        core_response = requests.get("http://localhost:8000/metrics/v1/cpu/core")
        core_data = core_response.json()

        # Ensure data is numeric
        cpu_usage = [float(core["usage"]) for core in usage_data]
        return cpu_usage, int(core_data["number"])
    except Exception as e:
        print(f"Error fetching CPU data: {e}")
        return [], 0

def get_ram_usage():
    try:
        ram_response = requests.get("http://localhost:8000/metrics/v1/ram/usage")
        ram_data = ram_response.json()
        return float(ram_data.get("usage", 0))
    except Exception as e:
        print(f"Error fetching RAM data: {e}")
        return 0

def get_disk_usage():
    try:
        disk_response = requests.get("http://localhost:8000/metrics/v1/disk/usage")
        disk_data = disk_response.json()
        return float(disk_data.get("usage", 0))
    except Exception as e:
        print(f"Error fetching Disk data: {e}")
        return 0

# Function to fetch static server information
def get_server_info():
    nickname = "Server-1"
    hostname = socket.gethostname()
    ip_address = socket.gethostbyname(hostname)
    ram_total = psutil.virtual_memory().total
    ram_available = psutil.virtual_memory().available
    cpu_freq = psutil.cpu_freq().current
    cpu_count = psutil.cpu_count(logical=False)
    return nickname, hostname, ip_address, ram_total, ram_available, cpu_count, cpu_freq

# Function to create donut charts
def create_donut_chart(usage, title):
    return go.Figure(go.Pie(
        labels=['Used', 'Free'],
        values=[usage, 100 - usage],
        hole=0.4,
        textinfo='percent',
        title=title
    ))

# Add this function to create a combined graph for Memory and CPU
def create_memory_cpu_graph(timestamps, memory_usage, cpu_usage):
    fig = go.Figure()

    # Memory usage trace (blue line)
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=memory_usage,
        mode='lines+markers',
        name='Memory',
        line=dict(color='blue'),
        yaxis='y1'  # Maps to the first y-axis
    ))

    # CPU usage trace (red line)
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=cpu_usage,
        mode='lines+markers',
        name='CPU',
        line=dict(color='red'),
        yaxis='y2'  # Maps to the second y-axis
    ))

    # Update layout for dual axes
    fig.update_layout(
        title='Memory / CPU',
        xaxis=dict(title='Time'),
        yaxis=dict(
            title='Memory Usage (GB)',
            titlefont=dict(color='blue'),
            tickfont=dict(color='blue')
        ),
        yaxis2=dict(
            title='CPU Usage (%)',
            titlefont=dict(color='red'),
            tickfont=dict(color='red'),
            overlaying='y',
            side='right'
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    return fig

# Function to fetch data periodically and store it in the cache
def fetch_data_periodically():
    while True:
        try:
            # Fetch CPU data
            cpu_usage, num_cores = get_cpu_usage()
            ram_usage = get_ram_usage()
            disk_usage = get_disk_usage()

            # Calculate average CPU usage
            if cpu_usage:
                avg_cpu_usage = sum(cpu_usage) / len(cpu_usage)
            else:
                avg_cpu_usage = 0

            # Append data to cache
            data_cache["timestamps"].append(datetime.datetime.now().strftime('%H:%M:%S'))
            data_cache["cpu_usage"].append(cpu_usage)
            data_cache["cpu_avg"].append(avg_cpu_usage)
            data_cache["ram_usage"].append(ram_usage)
            data_cache["disk_usage"].append(disk_usage)
            data_cache["num_cores"] = num_cores

        except Exception as e:
            print(f"Error fetching data: {e}")

        # Update every second
        time.sleep(1)

# Start the background thread for data fetching
data_thread = threading.Thread(target=fetch_data_periodically, daemon=True)
data_thread.start()

# App layout
app.layout = html.Div([
    html.H1("Server Health Dashboard", style={'text-align': 'center'}),

    html.Div([
        html.H3("Server Static Information", style={'text-align': 'center'}),
        html.Div(id='server-info'),
    ], style={'margin-bottom': '20px'}),

    html.Div([
        html.H3("CPU and Memory Metrics", style={'text-align': 'center'}),
        dcc.Graph(id='memory-cpu'),  # New Memory/CPU graph
        dcc.Graph(id='cpu-usage'),  # Graph for average CPU usage (historical)
        dcc.Graph(id='ram-usage'),
        dcc.Graph(id='disk-usage'),
        html.Div(id='cpu-cores', style={'text-align': 'center'}),
        dcc.Interval(id='graph-update', interval=1000, n_intervals=0)
    ])
])

@app.callback(
    [Output('memory-cpu', 'figure'),
     Output('cpu-usage', 'figure'),
     Output('ram-usage', 'figure'),
     Output('disk-usage', 'figure'),
     Output('server-info', 'children'),
     Output('cpu-cores', 'children')],
    [Input('graph-update', 'n_intervals')]
)
def update_graph(n):
    # Fetch data from the cache
    cpu_avg = data_cache["cpu_avg"]
    ram_usage = data_cache["ram_usage"]
    disk_usage = data_cache["disk_usage"]
    timestamps = data_cache["timestamps"]
    num_cores = data_cache["num_cores"]
    memory_usage = [r * 16 / 100 for r in ram_usage]  # Simulated conversion to GB
    cpu_usage = cpu_avg  # Simulated CPU usage


    # Fetch static server info
    nickname, hostname, ip_address, ram_total, ram_available, cpu_count, cpu_freq = get_server_info()

    server_info = html.Div([
        html.P(f"Nickname: {nickname}"),
        html.P(f"Hostname: {hostname}"),
        html.P(f"IP Address: {ip_address}"),
        html.P(f"RAM: {ram_total / (1024 ** 3):.2f} GB Total, {ram_available / (1024 ** 3):.2f} GB Available"),
        html.P(f"CPU: {cpu_count} cores, {cpu_freq} MHz frequency")
    ])

    # Create the Memory/CPU graph
    memory_cpu_graph = create_memory_cpu_graph(timestamps, memory_usage, cpu_usage)

    # Create CPU graph with average load
    cpu_graph = go.Figure()
    cpu_graph.add_trace(go.Scatter(
        x=timestamps,  # Use timestamps for the x-axis
        y=cpu_avg,     # Average CPU usage
        mode='lines+markers',
        name='Average CPU Usage'
    ))
    cpu_graph.update_layout(title='Average CPU Usage (%)',
                            xaxis_title='Time',
                            yaxis_title='CPU Usage (%)')

    # Create RAM and Disk donut charts
    ram_donut_chart = create_donut_chart(ram_usage[-1] if ram_usage else 0, 'RAM Usage')
    disk_donut_chart = create_donut_chart(disk_usage[-1] if disk_usage else 0, 'Disk Usage')

    # Cores text
    cores_text = f"Number of CPU Cores: {num_cores}"

    return memory_cpu_graph, cpu_graph, ram_donut_chart, disk_donut_chart, server_info, cores_text

# Run the server
if __name__ == '__main__':
    app.run_server(debug=True)