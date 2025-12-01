# Utiliser une image Python officielle comme base
FROM python:3.9-slim

# Définir le répertoire de travail dans le conteneur
WORKDIR /app

# Copier le fichier des dépendances
COPY requirements.txt requirements.txt

# Installer les dépendances
RUN pip install --no-cache-dir -r requirements.txt

# Copier tout le code de l'application web
COPY ./webapp /app

# Exposer le port sur lequel l'application va tourner
EXPOSE 8080

# La commande pour lancer l'application quand le conteneur démarre
CMD ["python", "app.py"]
