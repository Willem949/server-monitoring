import os
import dash
from dash import dcc, html
import plotly.graph_objs as go
import requests
import pandas as pd
from datetime import datetime
import socket
import paramiko


# Configuration des serveurs
servers_config = [
    {"nickname": "Kadoc", "hostname": "kadoc.telecomste.net", "ssh_port": 22107, "ssh_password": os.environ.get("KADOC_SSH_PASSWORD", "")},
    {"nickname": "Poulette", "hostname": "poulette.telecomste.net", "ssh_port": 22108,"ssh_password": os.environ.get("POULETTE_SSH_PASSWORD", "") },
]

# Résolution d'IP
def resolve_ip(hostname):
    try:
        return socket.gethostbyname(hostname)
    except socket.gaierror:
        return "Unresolved"

# Préparation des serveurs
servers = []
for config in servers_config:
    server = {
        "nickname": config["nickname"],
        "hostname": config["hostname"],
        "ssh_port": config["ssh_port"],
        "ssh_user": "grudu",
        "ssh_password": config["ssh_password"],

        "ip": resolve_ip(config["hostname"]),
        "api_urls": {
            "cpu_usage": f"http://{config['hostname']}:8080/metrics/v1/cpu/usage",
            "cpu_core": f"http://{config['hostname']}:8080/metrics/v1/cpu/core",
            "ram_usage": f"http://{config['hostname']}:8080/metrics/v1/ram/usage",
            "disk_usage": f"http://{config['hostname']}:8080/metrics/v1/disk/usage",
        },
    }
    ip = resolve_ip(server["hostname"])
    server["ip"] = ip if ip else "Unresolved"
    servers.append(server)

# Récupération des données API
def fetch_data(url):
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        print(f"Données reçues depuis {url}: {data}")

        # Si les données contiennent une clé 'usage'
        if isinstance(data, dict) and "usage" in data:
            return {"usage": float(data["usage"])}  # Convertir "usage" en float

        # Si les données contiennent une clé 'number'
        if isinstance(data, dict) and "number" in data:
            return {"number": int(data["number"])}  # Convertir "number" en entier

        # Si les données sont une liste
        if isinstance(data, list) and len(data) > 0:
            usage = data[0].get("usage", "0")
            return {"usage": float(usage)}

        # Structure inattendue
        print(f"Structure inattendue des données : {data}")
        return {}

    except Exception as e:
        print(f"Erreur lors de la récupération des données depuis {url}: {e}")
        return {}



def fetch_top_processes_via_top(server):
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(
            hostname=server["hostname"],
            port=server["ssh_port"],
            username=server["ssh_user"],
            password=server["ssh_password"]
        )
        # Commande pour récupérer les processus les plus consommateurs
        command = "top -b -n 1 | head -n 12"
        stdin, stdout, stderr = ssh.exec_command(command)
        output = stdout.read().decode("utf-8").strip()
        ssh.close()

        # Parser les résultats
        lines = output.split("\n")[7:]  # Ignorer les premières lignes descriptives
        processes = []
        for line in lines:
            parts = line.split()
            if len(parts) >= 9:  # Assurez-vous qu'il y a assez de colonnes
                processes.append({
                    "pid": parts[0],  # PID
                    "user": parts[1],  # Utilisateur
                    "cpu": float(parts[8]),  # Utilisation CPU
                    "ram": float(parts[9]),  # Utilisation RAM
                })
        return processes
    except Exception as e:
        print(f"Erreur lors de la récupération des processus via top : {e}")
        return []





def check_health(hostname):
    """Check if the server is reachable."""
    try:
        response = requests.get(f"http://{hostname}:8080/health", timeout=5)
        return "Reachable" if response.status_code == 200 else "Unreachable"
    except Exception as e:
        print(f"Erreur lors de la vérification de l'état de santé du serveur {hostname} : {e}")
        return "Unreachable"

def fetch_static_info_via_ssh(server):
    """Fetch static information like processor name, cores, and RAM via SSH."""
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(
            hostname=server["hostname"],
            port=server["ssh_port"],
            username=server["ssh_user"],
            password=server["ssh_password"],
        )

        # Commandes pour récupérer les informations
        commands = {
            "processor": "cat /proc/cpuinfo | grep 'model name' | uniq",
            "cores": "nproc",
            "frequency": "lscpu | grep 'MHz' | awk '{print $3}'",
            "ram": "free -h | grep 'Mem:' | awk '{print $2}'"
        }

        static_info = {}
        for key, cmd in commands.items():
            stdin, stdout, stderr = ssh.exec_command(cmd)
            output = stdout.read().decode().strip()
            static_info[key] = output

        ssh.close()
        return static_info

    except Exception as e:
        print(f"Erreur lors de la récupération des informations statiques : {e}")
        return {
            "processor": "N/A",
            "cores": "N/A",
            "frequency": "N/A",
            "ram": "N/A",
        }

# Mise à jour des serveurs avec les informations statiques
for server in servers:
    static_info = fetch_static_info_via_ssh(server)
    server.update(static_info)


# Application Dash
app = dash.Dash(__name__, suppress_callback_exceptions=True)

# Layout
app = dash.Dash(__name__, suppress_callback_exceptions=True)

app.layout = html.Div([

    # Sidebar section
    html.Div([
        html.H2("Details servers", style={"textAlign": "center", "color": "#000000", "fontSize": "24px", "marginBottom": "20px"}),
        html.Ul([
            html.Li(html.A("Home", href="http://localhost:8040/", style={"color": "#000000", "textDecoration": "none", "fontSize": "18px", "padding": "10px 0", "display": "block"})),
            html.Li(html.A("Logs", href="http://localhost:8030", style={"color": "#000000", "textDecoration": "none", "fontSize": "18px", "padding": "10px 0", "display": "block"})),

        ], style={"listStyleType": "none", "padding": "0", "margin": "0"}),
    ], style={
        "width": "15%",  # Sidebar width
        "backgroundColor": "#F0F9F1",
        "height": "100vh",
        "position": "fixed",
        "top": "0",
        "left": "0",
        "padding": "20px",
        "boxShadow": "4px 0px 10px rgba(0, 0, 0, 0.2)",
    }),

    # Main content section
    html.Div([

        html.H1("Tableau de Bord des Serveurs", style={"textAlign": "center"}),

        # Stockage des données pour chaque serveur
        dcc.Store(id="data-store", storage_type='session', data={server["nickname"]: {"cpu": [], "ram": [], "disk": []} for server in servers}),

        dcc.Tabs([

            dcc.Tab(label=server["nickname"], children=[
                html.Div([
                    html.H3(f"Statique Informations pour {server['nickname']}"),
                    html.Ul([
                        html.Li(f"Nickname: {server['nickname']}"),
                        html.Li(f"Hostname : {server['hostname']}"),
                        html.Li(f"Adresse IP : {server['ip']}"),
                        html.Li(f"State: {'Reachable' if check_health(server['hostname']) == 'Reachable' else 'Unreachable'}"),
                        html.Li(f"Processor: {server.get('processor', 'N/A')}"),
                        html.Li(f"Cores: {server.get('cores', 'N/A')}"),
                        html.Li(f"Frequency: {server.get('frequency', 'N/A')} MHz"),
                        html.Li(f"RAM Total: {server.get('ram', 'N/A')}"),

                        html.Li(f"Nombre de coeurs CPU : {fetch_data(server['api_urls']['cpu_core']).get('number', 'N/A')}"),
                        html.H3("Top Processus"),
                        html.Div(id=f"{server['nickname']}-top-processes"),
                    ]),
                    html.H3("Graphiques Dynamiques"),
                    dcc.Graph(id=f"{server['nickname']}-cpu-graph"),
                    dcc.Graph(id=f"{server['nickname']}-ram-graph"),
                    dcc.Graph(id=f"{server['nickname']}-ram-pie"),

                    dcc.Graph(id=f"{server['nickname']}-disk-graph"),
                    dcc.Graph(id=f"{server['nickname']}-disk-pie"),

                ])
            ]) for server in servers
        ]),
        dcc.Interval(id="interval-component", interval=6000, n_intervals=0),
    ], style={"marginLeft": "22%", "padding": "20px"}),  # Adjusting margin-left to fit the sidebar

])

# Callback pour mettre à jour les données dans le store
@app.callback(
    dash.dependencies.Output("data-store", "data"),
    dash.dependencies.Input("interval-component", "n_intervals"),
    dash.dependencies.State("data-store", "data")
)
def update_data(n_intervals, store_data):
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    max_points = 1000  # Limite de points à stocker


    for server in servers:
        try:
            cpu_data = fetch_data(server["api_urls"]["cpu_usage"])
            ram_data = fetch_data(server["api_urls"]["ram_usage"])
            disk_data = fetch_data(server["api_urls"]["disk_usage"])
            top_processes = fetch_top_processes_via_top(server)



            # Mise à jour des données dans le store
            max_points = 1000  # Nombre maximum de points à stocker
            store_data[server["nickname"]]["cpu"].append({"timestamp": timestamp, "usage": cpu_data["usage"]})
            store_data[server["nickname"]]["ram"].append({"timestamp": timestamp, "usage": ram_data["usage"]})
            store_data[server["nickname"]]["disk"].append({"timestamp": timestamp, "usage": disk_data["usage"]})
            store_data[server["nickname"]]["processes"] = top_processes


            # Ajoutez ces lignes pour déboguer
            print(f"CPU Data for {server['nickname']}: {store_data[server['nickname']]['cpu']}")
            print(f"RAM Data for {server['nickname']}: {store_data[server['nickname']]['ram']}")
            print(f"Disk Data for {server['nickname']}: {store_data[server['nickname']]['disk']}")

            # Limitation à max_points
            for key in ["cpu", "ram", "disk"]:
                store_data[server["nickname"]][key] = store_data[server["nickname"]][key][-max_points:]
        except Exception as e:
            print(f"Erreur pour {server['nickname']}: {e}")

    return store_data


# Callbacks pour mettre à jour les graphiques
for server in servers:
    @app.callback(
    dash.dependencies.Output(f"{server['nickname']}-cpu-graph", "figure"),
    dash.dependencies.Input("data-store", "data")
    )
    def update_cpu_graph(store_data, nickname=server["nickname"]):
        data = store_data.get(nickname, {}).get("cpu", [])
        if not data:
            return go.Figure(layout=go.Layout(title="Données CPU indisponibles"))

        df = pd.DataFrame(data)
        # Vérifier si les données sont correctement mises à jour
        print(f"Data pour {nickname}: {data}")  # Débogage

        return go.Figure(
            data=[go.Scatter(x=df["timestamp"], y=df["usage"], mode="lines+markers", name="CPU Usage")],
            layout=go.Layout(title=f"Usage CPU - {nickname}", xaxis=dict(title="Temps"), yaxis=dict(title="Usage (%)"))
        )



    @app.callback(
        dash.dependencies.Output(f"{server['nickname']}-ram-pie", "figure"),
        dash.dependencies.Input("data-store", "data")
    )
    def update_ram_pie(store_data, nickname=server["nickname"]):
        data = store_data.get(nickname, {}).get("ram", [])
        if not data:
            return go.Figure(layout=go.Layout(title="Données RAM indisponibles"))

        # Dernière donnée pour RAM
        last_entry = data[-1] if data else {"usage": 0}
        used_ram = last_entry.get("usage", 0)
        total_ram = 100  # Si vous avez une valeur fixe pour RAM totale (ajustez selon votre cas)

        labels = ["Utilisé", "Libre"]
        values = [used_ram, total_ram - used_ram]
        colors = ["#ff7f0e", "#1f77b4"]  # Exemple de couleurs (orange pour "Utilisé", bleu pour "Libre")


        return go.Figure(
            data=[go.Pie(labels=labels, values=values, hole=0.4)],
            layout=go.Layout(title=f"Répartition RAM - {nickname}")
        )

    @app.callback(
        dash.dependencies.Output(f"{server['nickname']}-disk-pie", "figure"),
        dash.dependencies.Input("data-store", "data")
    )
    def update_disk_pie(store_data, nickname=server["nickname"]):
        data = store_data.get(nickname, {}).get("disk", [])
        if not data:
            return go.Figure(layout=go.Layout(title="Données disque indisponibles"))

        latest_data = data[-1]  # Dernier point disque
        used = latest_data.get("usage", 0)
        available = 100 - used

        # Définir les couleurs personnalisées pour les secteurs
        colors = ["#ff7f0e", "#1f77b4"]  # Exemple de couleurs (rouge pour "Used", vert pour "Available")

        return go.Figure(
            data=[go.Pie(
                labels=["Used", "Available"],
                values=[used, available],
                hole=0.4,  # Donut-style
                marker=dict(colors=colors),  # Application des couleurs personnalisées
                name="Disk Usage"
            )],
            layout=go.Layout(title=f"Disk Usage - {nickname}")
        )


    @app.callback(
        dash.dependencies.Output(f"{server['nickname']}-ram-graph", "figure"),
        dash.dependencies.Input("data-store", "data")
    )
    def update_ram_graph(store_data, nickname=server["nickname"]):
        data = store_data.get(nickname, {}).get("ram", [])
        print(f"Updating RAM graph for {nickname}, data: {data}")  # Debug
        if not data:
            return go.Figure(layout=go.Layout(title="Données RAM indisponibles"))

        df = pd.DataFrame(data)
        return go.Figure(
            data=[go.Scatter(x=df["timestamp"], y=df["usage"], mode="lines+markers", name="RAM Usage")],
            layout=go.Layout(title=f"Usage RAM - {nickname}", xaxis=dict(title="Temps"), yaxis=dict(title="Usage (%)"))
        )

    @app.callback(
        dash.dependencies.Output(f"{server['nickname']}-disk-graph", "figure"),
        dash.dependencies.Input("data-store", "data")
    )
    def update_disk_graph(store_data, nickname=server["nickname"]):
        data = store_data.get(nickname, {}).get("disk", [])
        print(f"Updating Disk graph for {nickname}, data: {data}")  # Debug
        if not data:
            return go.Figure(layout=go.Layout(title="Données Disque indisponibles"))

        df = pd.DataFrame(data)
        return go.Figure(
            data=[go.Scatter(x=df["timestamp"], y=df["usage"], mode="lines+markers", name="Disk Usage")],
            layout=go.Layout(title=f"Usage Disque - {nickname}", xaxis=dict(title="Temps"), yaxis=dict(title="Usage (%)"))
        )

    @app.callback(
        dash.dependencies.Output(f"{server['nickname']}-top-processes", "children"),
        dash.dependencies.Input("data-store", "data")
    )
    def update_top_processes(store_data):
        processes = store_data[server["nickname"]].get("processes", [])
        if not processes:
            return html.Div("Aucune donnée disponible pour les processus.")

        return html.Ul([
            html.Li(f"PID: {proc['pid']}, Utilisateur: {proc['user']}, CPU: {proc['cpu']}%, RAM: {proc['ram']}%")
            for proc in processes
        ])

if __name__ == "__main__":
    app.run_server(debug=True)
