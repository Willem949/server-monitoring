# Server Monitoring Dashboard

![Tableau de bord en fonctionnement](docs/monitoring.jpg)

Agent Python qui expose les métriques système (CPU par cœur, RAM, disque) sur une API REST, et tableau de bord Dash/Plotly qui les trace en temps réel. Pipeline GitLab CI : lint, analyse statique, tests, puis image Docker publiée dans le registre.

**Projet d'équipe (5 personnes), Télécom Saint-Étienne, 2024-2025.** Les mots de passe SSH se lisent dans les variables d'environnement `KADOC_SSH_PASSWORD` et `POULETTE_SSH_PASSWORD`.

---

# Project UI

## Description
The aim of this project is to provide a graphical interface for displaying information about the servers on which we're going to run our agent.
The various data will be retrieved and displayed in real time.
See the [agent project](https://devops.telecomste.fr/printerfaceadmin/2024-25/group3/pragent).

## Badges
![pipeline](https://devops.telecomste.fr/printerfaceadmin/2024-25/group3/server-dashboard/badges/main/pipeline.svg)

## CI/CD Pipeline
This project uses a automated continuous integration pipeline. Lint checks and static analysis are performed at each commit.
For more details, please refer to [.gitlab-ci.yml](https://devops.telecomste.fr/printerfaceadmin/2024-25/group3/server-dashboard/-/blob/main/.gitlab-ci.yml?ref_type=heads).

## Docker

For each commit, a docker image is built with all the necessary CI dependencies. The pipeline is launched and all jobs are performed.
If it's a merge request (deploy stage) and the pipeline has passed, a docker image of the project is built and pushed into the docker registry. The project can then be run.

## Prerequisites

- Python 3.12
- SSH access to the servers to monitor
- Library (present in requirements.txt)

## Contributing to the project
1. Fork the repository
2. Create a new branch for your feature
```sh
git switch -c feature/<my-feature>
```
3. Commit the changes with a message
```sh
git commit -m "Explanation of the changes"
```
4. Open a Merge Request to add your functionnal feature to the main branch

## Display the dashboard and its different panels
### 1. Clone the project onto your machine
### 2. Navigate to the specified folder:
```sh
cd ./.../server-dashboard
```
### 3. Run the following files using one of the two methods below:

- main_dashboard.py
- logs.py
- app_server.py (this one will take longer to launch compared to the others)
#### 3.1 Using Python in an IDE, press "Run" for each file
#### 3.2 Using Bash, if you followed Step 2, run:
```sh
python3 <nom_du_fichier.py>
```
### 4. Access the dashboard
Once the files are running, open your browser and go to the following address:
    http://localhost:8040
