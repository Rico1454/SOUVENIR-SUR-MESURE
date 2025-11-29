# Application Web - Gestion Sur Mesure (pour NAS Synology)

Ce guide explique comment installer et lancer l'application web de gestion sur votre NAS Synology en utilisant Docker.

## Prérequis

1.  **Avoir un NAS Synology.**
2.  **Installer le paquet "Docker"** :
    *   Ouvrez le "Centre de paquets" sur votre Synology.
    *   Cherchez "Docker" et installez-le.

## Instructions d'Installation et de Lancement

Suivez ces étapes pour la première installation. L'avantage de Docker est que c'est très simple !

**Étape 1 : Préparer les fichiers de configuration**

1.  Sur votre ordinateur, naviguez jusqu'au dossier `webapp`.
2.  Copiez le fichier `.env.example` et renommez la copie en `.env`.
3.  Ouvrez le fichier `.env` et modifiez les identifiants (en particulier `POSTGRES_PASSWORD` et `SECRET_KEY`) avec des valeurs sécurisées de votre choix.

**Étape 2 : Copier les fichiers sur votre NAS**

1.  Connectez-vous à votre NAS.
2.  Ouvrez "File Station" et créez un nouveau dossier pour l'application. Par exemple, créez un dossier `gestion-sur-mesure` à l'intérieur de votre dossier partagé `docker`.
3.  Copiez les fichiers et dossiers suivants de ce projet dans ce nouveau dossier :
    *   `docker-compose.yml`
    *   `Dockerfile`
    *   `requirements.txt`
    *   Le dossier complet `webapp/` (qui contient maintenant votre fichier `.env`)

**Étape 2 : Activer SSH sur votre NAS (si ce n'est pas déjà fait)**

1.  Allez dans "Panneau de configuration" > "Terminal & SNMP".
2.  Cochez la case "Activer le service SSH".

**Étape 3 : Lancer l'application**

1.  **Connectez-vous en SSH** à votre NAS. Sur Windows, vous pouvez utiliser PowerShell ; sur Mac, utilisez le Terminal. La commande est :
    `ssh <votre_nom_utilisateur>@<adresse_ip_de_votre_nas>`
2.  **Naviguez jusqu'au dossier** où vous avez copié les fichiers. Par exemple :
    `cd /volume1/docker/gestion-sur-mesure`
3.  **Lancez l'application** avec la commande suivante :
    `sudo docker-compose up -d`

    *   `sudo` est nécessaire pour avoir les droits d'administrateur.
    *   `docker-compose up` lit le fichier `docker-compose.yml`, construit l'image de votre application, et lance l'application et la base de données.
    *   `-d` signifie "detached", cela lance tout en arrière-plan.

Le premier lancement peut prendre quelques minutes, le temps de tout télécharger et construire.

## Accès à l'Application

Une fois l'application lancée, ouvrez votre navigateur web et allez à l'adresse suivante :

**`http://<adresse_ip_de_votre_nas>:8080`**

Votre application de gestion est maintenant en ligne et prête à être utilisée !

## Mise à jour de l'application

Pour mettre à jour l'application après que j'ai apporté des modifications au code, il vous suffira de :
1.  Remplacer les anciens fichiers sur votre NAS par les nouveaux.
2.  Vous connecter en SSH et naviguer jusqu'au dossier.
3.  Lancer la commande :
    `sudo docker-compose up -d --build`

Cette commande reconstruira l'application avec les dernières modifications et la relancera. Vos données seront conservées.
