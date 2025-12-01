from flask import Flask, render_template, abort, request, redirect, url_for, flash, make_response
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from database import lister_ressources, initialiser_db, get_ressource_by_id, ajouter_ressource, mettre_a_jour_ressource, supprimer_ressource, lister_produits, lister_ventes, ajouter_produit, mettre_a_jour_produit, supprimer_produit, ajouter_achat, get_produit_by_id, ajouter_vente, lister_utilisateurs, ajouter_utilisateur, supprimer_utilisateur, get_vente_by_id, lister_clients, ajouter_client, get_client_by_id, mettre_a_jour_client, supprimer_client
from models import Ressource, Achat, Configuration, Produit, RecetteItem, CategorieFiscale, Vente, Client
from pdf_generator import generer_facture_pdf
from logic import generer_rapport_activite, calculer_cout_revient
from user import get_user_by_id, get_user_by_username
from datetime import date, timedelta
import io
import base64
from matplotlib.figure import Figure
from database import get_ca_par_mois

# Initialiser la base de données au démarrage (si nécessaire)
try:
    print("Tentative d'initialisation de la base de données...")
    initialiser_db()
    print("Initialisation de la base de données réussie.")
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
    plot_url = None
    if date_debut_str and date_fin_str:
        config = Configuration()
        rapport = generer_rapport_activite(date_debut_str, date_fin_str, config)

        # Générer le graphique
        donnees_ca = get_ca_par_mois(date_debut_str, date_fin_str)
        if donnees_ca:
            fig = Figure()
            ax = fig.add_subplot(1, 1, 1)
            ax.bar(donnees_ca.keys(), donnees_ca.values())
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            plot_url = base64.b64encode(buf.getbuffer()).decode("ascii")

    return render_template('dashboard.html', rapport=rapport, date_debut=date_debut_str, date_fin=date_fin_str, plot_url=plot_url)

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
        config = Configuration() # Utilisation de la config par défaut pour l'instant

        # Enrichir chaque produit avec son coût et sa marge
        produits_enrichis = []
        for p in produits:
            cout = calculer_cout_revient(p, config)
            marge = p.prix_de_vente - cout
            produits_enrichis.append({'produit': p, 'cout': cout, 'marge': marge})

        return render_template('produits.html', produits_enrichis=produits_enrichis)
    except Exception as e:
        print(f"Erreur lors de la récupération des produits : {e}")
        abort(500, description="Impossible de se connecter à la base de données pour récupérer les produits.")

@app.route('/achats/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_achat_route():
    if request.method == 'POST':
        try:
            # Créer un objet Achat en validant les types
            nouvel_achat = Achat(
                id=0,
                ressource_id=int(request.form['ressource_id']),
                quantite=int(request.form['quantite']),
                cout_total=float(request.form['cout_total']),
                date_achat=request.form['date_achat']
            )
            ajouter_achat(nouvel_achat)
            flash('Achat enregistré avec succès! Le stock a été mis à jour.', 'success')
            return redirect(url_for('page_ressources'))
        except (ValueError, TypeError) as e:
            flash(f"Erreur de saisie. Veuillez vérifier que les nombres sont corrects. ({e})", 'danger')
            ressources = lister_ressources()
            return render_template('form_achat.html', toutes_les_ressources=ressources)

    ressources = lister_ressources()
    return render_template('form_achat.html', toutes_les_ressources=ressources)

@app.route('/ressources/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_ressource_route():
    if request.method == 'POST':
        try:
            # Créer un objet Ressource en validant les types
            nouvelle_ressource = Ressource(
                id=0,
                nom=request.form['nom'],
                fournisseur=request.form.get('fournisseur', ''),
                url_fournisseur=request.form.get('url_fournisseur', ''),
                prix_achat_lot=float(request.form.get('prix_achat_lot', 0)),
                longueur_lot_cm=float(request.form.get('longueur_lot_cm', 1)),
                largeur_lot_cm=float(request.form.get('largeur_lot_cm', 1)),
                unites_par_lot=int(request.form.get('unites_par_lot', 1))
            )
            ajouter_ressource(nouvelle_ressource)
            flash('Ressource ajoutée avec succès!', 'success')
            return redirect(url_for('page_ressources'))
        except (ValueError, TypeError) as e:
            flash(f"Erreur de saisie. Veuillez vérifier que les nombres sont corrects. ({e})", 'danger')
            return render_template('form_ressource.html', title='Ajouter une Ressource')
    return render_template('form_ressource.html', title='Ajouter une Ressource')

@app.route('/ressources/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_ressource_route(id):
    ressource = get_ressource_by_id(id)
    if not ressource:
        abort(404)

    if request.method == 'POST':
        try:
            # Mettre à jour l'objet ressource en validant les types
            ressource.nom = request.form['nom']
            ressource.fournisseur = request.form.get('fournisseur', '')
            ressource.url_fournisseur = request.form.get('url_fournisseur', '')
            ressource.prix_achat_lot = float(request.form.get('prix_achat_lot', 0))
            ressource.longueur_lot_cm = float(request.form.get('longueur_lot_cm', 1))
            ressource.largeur_lot_cm = float(request.form.get('largeur_lot_cm', 1))
            ressource.unites_par_lot = int(request.form.get('unites_par_lot', 1))

            mettre_a_jour_ressource(ressource)
            flash('Ressource mise à jour avec succès!', 'success')
            return redirect(url_for('page_ressources'))
        except (ValueError, TypeError) as e:
            flash(f"Erreur de saisie. Veuillez vérifier que les nombres sont corrects. ({e})", 'danger')
            return render_template('form_ressource.html', title='Éditer la Ressource', ressource=ressource)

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
        try:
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
        except (ValueError, TypeError) as e:
            flash(f"Erreur de saisie. Veuillez vérifier que les nombres sont corrects. ({e})", 'danger')
            # Recharger les ressources pour réafficher le formulaire
            ressources = lister_ressources()
            return render_template('form_produit.html', title='Ajouter un Produit', toutes_les_ressources=ressources)

    ressources = lister_ressources()
    return render_template('form_produit.html', title='Ajouter un Produit', toutes_les_ressources=ressources)

@app.route('/produits/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_produit_route(id):
    produit = get_produit_by_id(id)
    if not produit:
        abort(404)

    if request.method == 'POST':
        try:
            produit.nom = request.form['nom']
            produit.prix_de_vente = float(request.form['prix_de_vente'])
            produit.categorie_fiscale = CategorieFiscale(request.form['categorie_fiscale'])
            produit.temps_machine_minutes = float(request.form.get('temps_machine_minutes', 0))
            produit.temps_main_oeuvre_minutes = float(request.form.get('temps_main_oeuvre_minutes', 0))
            produit.recette = _extraire_recette_du_form(request.form)

            mettre_a_jour_produit(produit)
            flash('Produit mis à jour avec succès!', 'success')
            return redirect(url_for('page_produits'))
        except (ValueError, TypeError) as e:
            flash(f"Erreur de saisie. Veuillez vérifier que les nombres sont corrects. ({e})", 'danger')
            ressources = lister_ressources()
            ressources_map = {r.id: r.nom for r in ressources}
            return render_template('form_produit.html', title='Éditer le Produit', produit=produit, toutes_les_ressources=ressources, ressources_map=ressources_map)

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

# --- Routes pour les Ventes ---

@app.route('/ventes')
@login_required
def page_ventes():
    ventes = lister_ventes()
    return render_template('ventes.html', ventes=ventes)

@app.route('/ventes/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_vente_route():
    if request.method == 'POST':
        try:
            produit_id = int(request.form['produit_id'])
            quantite = int(request.form['quantite'])
            produit = get_produit_by_id(produit_id)

            if produit:
                prix_total = produit.prix_de_vente * quantite
                client_id_str = request.form.get('client_id')
                client_id = int(client_id_str) if client_id_str and client_id_str.isdigit() else None

                nouvelle_vente = Vente(
                    id=0, produit_id=produit_id, quantite=quantite,
                    date_vente=request.form['date_vente'], prix_total=prix_total,
                    client_id=client_id
                )
                ajouter_vente(nouvelle_vente)
                flash('Vente enregistrée avec succès! Le stock a été mis à jour.', 'success')
                return redirect(url_for('page_ressources')) # Rediriger vers les ressources pour voir le stock changer
        except (ValueError, TypeError) as e:
            flash(f"Erreur de saisie. Veuillez vérifier que les nombres sont corrects. ({e})", 'danger')
            produits = lister_produits()
            return render_template('form_vente.html', tous_les_produits=produits)

    produits = lister_produits()
    clients = lister_clients()
    return render_template('form_vente.html', tous_les_produits=produits, tous_les_clients=clients)

# --- Routes pour les Utilisateurs ---

@app.route('/utilisateurs')
@login_required
def page_utilisateurs():
    if current_user.username != 'admin':
        abort(403) # Accès interdit
    utilisateurs = lister_utilisateurs()
    return render_template('utilisateurs.html', utilisateurs=utilisateurs)

@app.route('/utilisateurs/ajouter', methods=['POST'])
@login_required
def ajouter_utilisateur_route():
    if current_user.username != 'admin':
        abort(403)

    username = request.form['username']
    password = request.form['password']
    # Ajouter validation plus tard (ex: complexité mdp)
    ajouter_utilisateur(username, password)
    flash(f"L'utilisateur '{username}' a été ajouté.", 'success')
    return redirect(url_for('page_utilisateurs'))

@app.route('/utilisateurs/supprimer/<int:id>', methods=['POST'])
@login_required
def supprimer_utilisateur_route(id):
    if current_user.username != 'admin':
        abort(403)

    supprimer_utilisateur(id)
    flash("L'utilisateur a été supprimé.", 'success')
    return redirect(url_for('page_utilisateurs'))

# --- Route pour la Facture ---

@app.route('/ventes/<int:id>/facture')
@login_required
def facture_vente_route(id):
    vente = get_vente_by_id(id)
    if not vente:
        abort(404)

    produit = get_produit_by_id(vente.produit_id)
    client = None
    if vente.client_id:
        client = get_client_by_id(vente.client_id)

    config = Configuration() # Utilise la configuration par défaut
    pdf_data = generer_facture_pdf(vente, produit, client, config)

    response = make_response(pdf_data)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=facture_{id}.pdf'
    return response

# --- Routes pour les Clients ---

@app.route('/clients')
@login_required
def page_clients():
    clients = lister_clients()
    return render_template('clients.html', clients=clients)

@app.route('/clients/ajouter', methods=['GET', 'POST'])
@login_required
def ajouter_client_route():
    if request.method == 'POST':
        nouveau_client = Client(id=0, **request.form)
        ajouter_client(nouveau_client)
        flash('Client ajouté avec succès!', 'success')
        return redirect(url_for('page_clients'))
    return render_template('form_client.html', title='Ajouter un Client')

@app.route('/clients/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_client_route(id):
    client = get_client_by_id(id)
    if not client:
        abort(404)
    if request.method == 'POST':
        for key, value in request.form.items():
            setattr(client, key, value)
        mettre_a_jour_client(client)
        flash('Client mis à jour avec succès!', 'success')
        return redirect(url_for('page_clients'))
    return render_template('form_client.html', title='Éditer le Client', client=client)

@app.route('/clients/delete/<int:id>', methods=['POST'])
@login_required
def delete_client_route(id):
    supprimer_client(id)
    flash('Client supprimé avec succès!', 'success')
    return redirect(url_for('page_clients'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
