# Logiciel de Gestion Sur Mesure

Ce logiciel a été développé pour aider à la gestion d'une micro-entreprise de gravure personnalisée.

## Fonctionnalités

*   Gestion des ressources (matières premières, consommables)
*   Gestion des produits et de leurs recettes de fabrication
*   Suivi des achats et des ventes
*   Calcul du coût de revient et des marges
*   Tableau de bord financier avec calcul des charges sociales (spécifique micro-entreprise)
*   Export des rapports en CSV
*   Alertes de stock faible
*   Et bien plus...

## Comment lancer l'application

1.  Assurez-vous d'avoir Python 3 installé sur votre ordinateur.
2.  Ouvrez un terminal ou une invite de commande.
3.  Installez les dépendances nécessaires avec la commande :
    `pip install ttkbootstrap`
4.  Placez-vous dans le répertoire du projet et lancez l'application avec la commande :
    `python -m gestion_entreprise.src.main`

## Comment créer l'exécutable (.exe)

Pour créer une application indépendante que vous pouvez lancer sans installer Python, suivez ces étapes :

1.  Installez `pyinstaller` :
    `pip install pyinstaller`
2.  Depuis la racine du projet, lancez la commande suivante :
    `pyinstaller --windowed --onefile --name "GestionSurMesure" gestion_entreprise/src/main.py`
3.  Une fois la commande terminée, vous trouverez votre application (`GestionSurMesure.exe` sur Windows) dans un nouveau dossier nommé `dist`.
