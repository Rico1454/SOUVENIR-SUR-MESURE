from flask import Flask, render_template, abort, request, redirect, url_for, flash
from database import lister_ressources, initialiser_db, get_ressource_by_id, ajouter_ressource, mettre_a_jour_ressource, supprimer_ressource
from models import Ressource

# Initialiser la base de données au démarrage (si nécessaire)
try:
    initialiser_db()
except Exception as e:
    print(f"ATTENTION: Impossible d'initialiser la base de données : {e}")
    print("Veuillez vous assurer que PostgreSQL est lancé et que les identifiants sont corrects.")


import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'une-cle-defaut-pour-le-dev')

@app.route('/')
def index():
    # Plus tard, cette page affichera le vrai tableau de bord
    return render_template('base.html')

@app.route('/ressources')
def page_ressources():
    try:
        ressources = lister_ressources()
        return render_template('ressources.html', ressources=ressources)
    except Exception as e:
        # Si la base de données n'est pas accessible, on affiche une erreur
        print(f"Erreur lors de la récupération des ressources : {e}")
        abort(500, description="Impossible de se connecter à la base de données pour récupérer les ressources.")

@app.route('/ressources/ajouter', methods=['GET', 'POST'])
def ajouter_ressource_route():
    if request.method == 'POST':
        # Créer un objet Ressource à partir des données du formulaire
        nouvelle_ressource = Ressource(id=0, **request.form)
        ajouter_ressource(nouvelle_ressource)
        flash('Ressource ajoutée avec succès!', 'success')
        return redirect(url_for('page_ressources'))
    return render_template('form_ressource.html', title='Ajouter une Ressource')

@app.route('/ressources/edit/<int:id>', methods=['GET', 'POST'])
def edit_ressource_route(id):
    ressource = get_ressource_by_id(id)
    if not ressource:
        abort(404)

    if request.method == 'POST':
        # Mettre à jour l'objet ressource
        for key, value in request.form.items():
            setattr(ressource, key, value)
        mettre_a_jour_ressource(ressource)
        flash('Ressource mise à jour avec succès!', 'success')
        return redirect(url_for('page_ressources'))

    return render_template('form_ressource.html', title='Éditer la Ressource', ressource=ressource)

@app.route('/ressources/delete/<int:id>', methods=['POST']) # Utiliser POST pour la suppression
def delete_ressource_route(id):
    try:
        supprimer_ressource(id)
        flash('Ressource supprimée avec succès!', 'success')
    except Exception as e:
        flash(f'Erreur lors de la suppression: {e}', 'danger')
    return redirect(url_for('page_ressources'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
