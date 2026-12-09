import os
import dash
from dash import dcc, html
import paramiko

# Configuration des serveurs
servers_config = [
    {"nickname": "Kadoc", "hostname": "kadoc.telecomste.net", "ssh_port": 22107, "ssh_password": os.environ.get("KADOC_SSH_PASSWORD", ""), "domain": "https://kadoc.telecomste.net"},
    {"nickname": "Poulette", "hostname": "poulette.telecomste.net", "ssh_port": 22108, "ssh_password": os.environ.get("POULETTE_SSH_PASSWORD", ""), "domain": "https://poulette.telecomste.net"},
]

# Fichiers logs à analyser
LOG_FILES = {
    "error_logs": "/var/log/apache2/error.log",
    "access_logs": "/var/log/apache2/other_vhosts_access.log",
}

# Fonction pour lire les logs
def fetch_logs_via_ssh(server, log_type):
    logs = []
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(
            hostname=server["hostname"],
            port=server["ssh_port"],
            username="grudu",
            password=server["ssh_password"],
        )

        # Lire les logs spécifiés
        if log_type == "error_logs":
            command = f"tail -n 100 /var/log/apache2/error.log"  # Récupère les 100 dernières lignes
        elif log_type == "access_logs":
            command = f"tail -n 100 /var/log/apache2/other_vhosts_access.log"
        else:
            raise ValueError(f"Type de log inconnu : {log_type}")

        stdin, stdout, stderr = ssh.exec_command(command)
        logs = stdout.read().decode("utf-8").splitlines()

        ssh.close()
        print(f"{len(logs)} lignes récupérées pour {log_type} depuis {server['nickname']}")
    except Exception as e:
        print(f"Erreur lors de la récupération des logs {log_type} depuis {server['nickname']} : {e}")
    return logs

# Fonction pour analyser les logs d'erreurs
def analyze_error_logs(log_lines):
    if not log_lines:
        print("Aucune ligne de log d'erreur à analyser.")
        return 0, []
    error_count = 0
    last_5_errors = []
    for line in log_lines:
        if "error" in line.lower():  # Identifier les lignes d'erreur
            error_count += 1
            if len(last_5_errors) < 5:
                last_5_errors.append(line)
    return error_count, last_5_errors

# Fonction pour analyser les logs d'accès
# Ajouter le domaine complet
def analyze_access_logs(log_lines, domain):
    if not log_lines:
        print("Aucune ligne de log d'accès à analyser.")
        return "Aucune page consultée"

    page_views = {}
    print("Analyse des logs d'accès...")

    for line in log_lines:
        try:
            # Exemple : localhost:80 192.168.240.50 - - [12/Jan/2025:20:10:25 +0000] "GET / HTTP/1.0" 200 15067 "-"
            parts = line.split('"')  # Diviser par guillemets pour capturer les requêtes
            if len(parts) > 1:
                request = parts[1]  # Exemple : GET / HTTP/1.0
                request_parts = request.split()
                if len(request_parts) > 1:
                    url = request_parts[1]  # Exemple : / ou /?page_id=2
                    # Ignorer les requêtes internes spécifiques
                    if url.startswith("/wp-cron.php") or url.startswith("/favicon.ico"):
                        continue
                    page_views[url] = page_views.get(url, 0) + 1
        except Exception as e:
            print(f"Erreur lors de l'analyse de la ligne : {line}. Erreur : {e}")
            continue

    if not page_views:
        print("Aucune page consultée trouvée dans les logs.")
        return "Aucune page consultée"

    # Identifier la page la plus consultée
    most_viewed_page = max(page_views, key=page_views.get)
    most_viewed_count = page_views[most_viewed_page]

    # Enrichir les URLs avec le domaine
    enriched_most_viewed_page = f"{domain}{most_viewed_page}"

    print(f"Page la plus consultée : {enriched_most_viewed_page}")
    return enriched_most_viewed_page


# Dash Layout
app = dash.Dash(__name__, suppress_callback_exceptions=True)

app.layout = html.Div([

    # Sidebar section
    html.Div([
        html.H2("Logs Details", style={"textAlign": "center", "color": "#000000", "fontSize": "24px", "marginBottom": "20px"}),
        html.Ul([
            html.Li(html.A("Home", href="http://localhost:8040/", style={"color": "#000000", "textDecoration": "none", "fontSize": "18px", "padding": "10px 0", "display": "block"})),
            *[
                html.Li(
                    html.A(
                        f"Details for {server['nickname']}",
                        href=f"http://127.0.0.1:8050",
                        style={"color": "#000000", "textDecoration": "none", "fontSize": "18px", "padding": "10px 0", "display": "block"}
                    )
                ) for server in servers_config
            ]
        ], style={"listStyleType": "none", "padding": "0", "margin": "0"}),
    ], style={
        "width": "20%",  # Sidebar width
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
        html.H1("Statistiques des Logs WordPress", style={"textAlign": "center"}),

        dcc.Tabs(
            id="tabs",
            value=servers_config[0]["nickname"],
            children=[
                dcc.Tab(label=server["nickname"], value=server["nickname"]) for server in servers_config
            ]
        ),

        html.Div(id="tab-content"),

        dcc.Interval(id="update-interval", interval=10000, n_intervals=0),
    ], style={"marginLeft": "22%", "padding": "20px"}),  # Adjusting margin-left to fit the sidebar

])

# Callback pour mettre à jour les statistiques des logs dynamiquement
@app.callback(
    dash.dependencies.Output("tab-content", "children"),
    [
        dash.dependencies.Input("tabs", "value"),
        dash.dependencies.Input("update-interval", "n_intervals")
    ]
)
def update_logs(nickname, n_intervals):
    print(f"=== Mise à jour des logs pour {nickname} (Intervalle : {n_intervals}) ===")
    print(f"Onglet sélectionné : {nickname}")
    # Trouver le serveur correspondant
    server = next((s for s in servers_config if s["nickname"] == nickname), None)
    if not server:
        print(f"Serveur {nickname} non trouvé.")
        return html.Div("Serveur non trouvé.")

    # Récupération des logs
    error_logs = fetch_logs_via_ssh(server, "error_logs")
    access_logs = fetch_logs_via_ssh(server, "access_logs")

    # Analyse des logs
    error_count, last_5_errors = analyze_error_logs(error_logs)
    most_viewed_page = analyze_access_logs(access_logs, server["domain"])  # Passer le domaine ici

    # Affichage des résultats
    return html.Div([
        html.H3(f"Statistiques des Logs - {nickname}"),
        html.P(f"Nombre d'erreurs : {error_count}"),
        html.P("Derniers 5 logs d'erreurs :"),
        html.Ul([html.Li(error) for error in last_5_errors]),
        html.P(f"Page la plus consultée : {most_viewed_page}"),
    ])

# Lancer l'application
if __name__ == "__main__":
    print("Lancement de l'application Dash...")
    app.run_server(debug=True, host="localhost", port=8030)
