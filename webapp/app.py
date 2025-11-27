from flask import Flask, render_template, abort, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from database import lister_ressources, initialiser_db, get_ressource_by_id, ajouter_ressource, mettre_a_jour_ressource, supprimer_ressource, lister_produits, ajouter_produit, mettre_a_jour_produit, supprimer_produit, ajouter_achat, get_produit_by_id
from models import Ressource, Achat, Configuration, Produit, RecetteItem, CategorieFiscale
from logic import generer_rapport_activite
from user import get_user_by_id, get_user_by_username
from datetime import date, timedelta

# Initialiser la base de données au démarrage (si nécessaire)
try:
    initialiser_db()
except Exception as e:
    print(f"ATTENTION: Impossible d'initialiser la base de données : {e}")
    print("Veuillez vous assurer que PostgreSQL est lancé et que les identifiants sont corrects.")


import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'une-cle-defaut-pour-le-dev')

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = get_user_by_username(request.form['username'])
        if user and user.check_password(request.form['password']):
            login_user(user)
            return redirect(url_for('index'))
        flash('Identifiants invalides', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    # Par défaut, on affiche le mois en cours
    date_fin = date.today()
    date_debut = date_fin.replace(day=1)

    # On récupère les dates depuis les paramètres de l'URL si elles existent
    date_debut_str = request.args.get('date_debut', date_debut.isoformat())
    date_fin_str = request.args.get('date_fin', date_fin.isoformat())

    # On ne génère le rapport que si on a des dates
    rapport = None
    if date_debut_str and date_fin_str:
        # La logique de configuration sera à externaliser plus tard
        config = Configuration()
        rapport = generer_rapport_activite(date_debut_str, date_fin_str, config)

    return render_template('dashboard.html', rapport=rapport, date_debut=date_debut_str, date_fin=date_fin_str)

@app.route('/ressources')
@login_required
def page_ressources():
    try:
        ressources = lister_ressources()
        return render_template('ressources.html', ressources=ressources)
    except Exception as e:
        # Si la base de données n'est pas accessible, on affiche une erreur
        print(f"Erreur lors de la récupération des ressources : {e}")
        abort(500, description="Impossible de se connecter à la base de données pour récupérer les ressources.")

@app.route('/produits')
@login_required
def page_produits():
    try:
        produits = lister_produits()
        # Ici, nous devrons aussi calculer le coût de revient et la marge pour chaque produit
        return render_template('produits.html', produits=produits)
    except Exception as e:
        print(f"Erreur lors de la récupération des produits : {e}")
        abort(500, description="Impossible de se connecter à la base de données pour récupérer les produits.")

@app.route('/achats/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_achat_route():
    if request.method == 'POST':
        # Créer un objet Achat à partir des données du formulaire
        nouvel_achat = Achat(id=0, **request.form)
        ajouter_achat(nouvel_achat)
        flash('Achat enregistré avec succès! Le stock a été mis à jour.', 'success')
        return redirect(url_for('page_ressources'))

    ressources = lister_ressources()
    return render_template('form_achat.html', toutes_les_ressources=ressources)

@app.route('/ressources/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_ressource_route():
    if request.method == 'POST':
        # Créer un objet Ressource à partir des données du formulaire
        nouvelle_ressource = Ressource(id=0, **request.form)
        ajouter_ressource(nouvelle_ressource)
        flash('Ressource ajoutée avec succès!', 'success')
        return redirect(url_for('page_ressources'))
    return render_template('form_ressource.html', title='Ajouter une Ressource')

@app.route('/ressources/edit/<int:id>', methods=['GET', 'POST'])
@login_required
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
@login_required
def delete_ressource_route(id):
    try:
        supprimer_ressource(id)
        flash('Ressource supprimée avec succès!', 'success')
    except Exception as e:
        flash(f'Erreur lors de la suppression: {e}', 'danger')
    return redirect(url_for('page_ressources'))

# --- Routes pour les Produits ---

def _extraire_recette_du_form(form):
    recette = []
    ressource_ids = form.getlist('recette-ressource_id')
    quantites = form.getlist('recette-quantite')
    for i in range(len(ressource_ids)):
        recette.append(RecetteItem(ressource_id=int(ressource_ids[i]), quantite=float(quantites[i])))
    return recette

@app.route('/produits/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_produit_route():
    if request.method == 'POST':
        recette = _extraire_recette_du_form(request.form)
        nouveau_produit = Produit(
            id=0, nom=request.form['nom'], prix_de_vente=float(request.form['prix_de_vente']),
            categorie_fiscale=CategorieFiscale(request.form['categorie_fiscale']),
            temps_machine_minutes=float(request.form.get('temps_machine_minutes', 0)),
            temps_main_oeuvre_minutes=float(request.form.get('temps_main_oeuvre_minutes', 0)),
            recette=recette
        )
        ajouter_produit(nouveau_produit)
        flash('Produit ajouté avec succès!', 'success')
        return redirect(url_for('page_produits'))

    ressources = lister_ressources()
    return render_template('form_produit.html', title='Ajouter un Produit', toutes_les_ressources=ressources)

@app.route('/produits/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_produit_route(id):
    produit = get_produit_by_id(id)
    if not produit:
        abort(404)

    if request.method == 'POST':
        produit.nom = request.form['nom']
        produit.prix_de_vente = float(request.form['prix_de_vente'])
        produit.categorie_fiscale = CategorieFiscale(request.form['categorie_fiscale'])
        produit.temps_machine_minutes = float(request.form.get('temps_machine_minutes', 0))
        produit.temps_main_oeuvre_minutes = float(request.form.get('temps_main_oeuvre_minutes', 0))
        produit.recette = _extraire_recette_du_form(request.form)

        mettre_a_jour_produit(produit)
        flash('Produit mis à jour avec succès!', 'success')
        return redirect(url_for('page_produits'))

    ressources = lister_ressources()
    ressources_map = {r.id: r.nom for r in ressources}
    return render_template('form_produit.html', title='Éditer le Produit', produit=produit, toutes_les_ressources=ressources, ressources_map=ressources_map)

@app.route('/produits/delete/<int:id>', methods=['POST'])
@login_required
def delete_produit_route(id):
    try:
        supprimer_produit(id)
        flash('Produit supprimé avec succès!', 'success')
    except Exception as e:
        flash(f'Erreur lors de la suppression: {e}', 'danger')
    return redirect(url_for('page_produits'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
