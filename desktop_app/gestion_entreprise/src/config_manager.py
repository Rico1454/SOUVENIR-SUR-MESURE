import json
from .models import Configuration

CONFIG_FILE = "config.json"

def sauvegarder_config(config: Configuration):
    """Sauvegarde l'objet configuration dans un fichier JSON."""
    with open(CONFIG_FILE, "w") as f:
        json.dump(config.__dict__, f, indent=4)

def charger_config() -> Configuration:
    """Charge la configuration depuis un fichier JSON, ou retourne une config par défaut."""
    try:
        with open(CONFIG_FILE, "r") as f:
            data = json.load(f)
            return Configuration(**data)
    except (FileNotFoundError, TypeError):
        # Si le fichier n'existe pas ou est mal formé, on retourne les valeurs par défaut
        return Configuration()
