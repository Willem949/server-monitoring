# Utiliser une image Python officielle
FROM python:3.9-slim

# Définir le répertoire de travail
WORKDIR /app

# Copier les fichiers du projet dans le conteneur
COPY . /app

# Installer les dépendances
RUN pip install --no-cache-dir -r requirements.txt

# Exposer le port pour l'application Dash
EXPOSE 8040

# Démarrer l'application Dash
CMD ["python", "main_dashboard.py"]

LABEL maintainer="group3" \
      registry="devops.telecomste.fr" \
      namespace="printerfaceadmin/2024-25/group3" \
      Name=pragent \
      Version=1.0.0 \
      environment="development"