import psycopg2
import os
from typing import List, Optional, Dict
from models import Ressource, Achat, Produit, Vente, RecetteItem, CategorieFiscale, Client
from werkzeug.security import generate_password_hash

# --- Configuration de la connexion ---
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "gestion_sur_mesure")
DB_USER = os.environ.get("DB_USER", "user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "password")

def get_db_connection():
    """Établit et retourne une connexion à la base de données PostgreSQL."""
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD)
    return conn

def initialiser_db():
    """Crée toutes les tables de la base de données PostgreSQL si elles n'existent pas."""
    conn = get_db_connection()
    cursor = conn.cursor()

    tables = [
        """
        CREATE TABLE IF NOT EXISTS ressources (
            id SERIAL PRIMARY KEY, nom TEXT NOT NULL, fournisseur TEXT, url_fournisseur TEXT DEFAULT '',
            prix_achat_lot REAL DEFAULT 0, longueur_lot_cm REAL DEFAULT 1, largeur_lot_cm REAL DEFAULT 1,
            unites_par_lot INTEGER DEFAULT 1, stock REAL DEFAULT 0
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS produits (
            id SERIAL PRIMARY KEY, nom TEXT NOT NULL, prix_de_vente REAL NOT NULL, categorie_fiscale TEXT NOT NULL,
            temps_machine_minutes REAL DEFAULT 0, temps_main_oeuvre_minutes REAL DEFAULT 0
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS recette_items (
            id SERIAL PRIMARY KEY, produit_id INTEGER REFERENCES produits(id) ON DELETE CASCADE,
            ressource_id INTEGER REFERENCES ressources(id) ON DELETE RESTRICT, quantite REAL NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS achats (
            id SERIAL PRIMARY KEY, ressource_id INTEGER REFERENCES ressources(id), quantite INTEGER NOT NULL,
            date_achat DATE NOT NULL, cout_total REAL NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS ventes (
            id SERIAL PRIMARY KEY, produit_id INTEGER REFERENCES produits(id), client_id INTEGER REFERENCES clients(id),
            quantite INTEGER NOT NULL, date_vente DATE NOT NULL, prix_total REAL NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS utilisateurs (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS clients (
            id SERIAL PRIMARY KEY,
            nom TEXT NOT NULL,
            email TEXT,
            telephone TEXT,
            adresse TEXT
        )
        """
    ]

    for table_sql in tables:
        cursor.execute(table_sql)

    # Créer un utilisateur admin par défaut si la table est vide
    cursor.execute("SELECT id FROM utilisateurs LIMIT 1")
    if cursor.fetchone() is None:
        print("Aucun utilisateur trouvé, création de l'admin par défaut...")
        username = os.environ.get('ADMIN_USERNAME', 'admin')
        password = os.environ.get('ADMIN_PASSWORD', 'password')
        password_hash = generate_password_hash(password)
        cursor.execute("INSERT INTO utilisateurs (username, password_hash) VALUES (%s, %s)", (username, password_hash))
        print(f"Utilisateur '{username}' créé.")
    else:
        print("La table des utilisateurs contient déjà des données.")

    conn.commit()
    cursor.close()
    conn.close()

# --- Fonctions pour les Produits ---

def lister_produits() -> List[Produit]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, prix_de_vente, categorie_fiscale, temps_machine_minutes, temps_main_oeuvre_minutes FROM produits ORDER BY nom")
    produits_rows = cursor.fetchall()

    produits = []
    for p_row in produits_rows:
        produit = Produit(id=p_row[0], nom=p_row[1], prix_de_vente=p_row[2], categorie_fiscale=CategorieFiscale(p_row[3]),
                          temps_machine_minutes=p_row[4], temps_main_oeuvre_minutes=p_row[5])

        cursor.execute("SELECT ressource_id, quantite FROM recette_items WHERE produit_id = %s", (produit.id,))
        recette_rows = cursor.fetchall()
        produit.recette = [RecetteItem(ressource_id=r_row[0], quantite=r_row[1]) for r_row in recette_rows]
        produits.append(produit)

    cursor.close()
    conn.close()
    return produits

def ajouter_produit(produit: Produit):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO produits (nom, prix_de_vente, categorie_fiscale, temps_machine_minutes, temps_main_oeuvre_minutes)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
        """,
        (produit.nom, produit.prix_de_vente, produit.categorie_fiscale.value, produit.temps_machine_minutes, produit.temps_main_oeuvre_minutes)
    )
    produit.id = cursor.fetchone()[0]

    for item in produit.recette:
        cursor.execute("INSERT INTO recette_items (produit_id, ressource_id, quantite) VALUES (%s, %s, %s)",
                       (produit.id, item.ressource_id, item.quantite))

    conn.commit()
    cursor.close()
    conn.close()

def mettre_a_jour_produit(produit: Produit):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE produits SET nom = %s, prix_de_vente = %s, categorie_fiscale = %s,
        temps_machine_minutes = %s, temps_main_oeuvre_minutes = %s WHERE id = %s
        """,
        (produit.nom, produit.prix_de_vente, produit.categorie_fiscale.value, produit.temps_machine_minutes, produit.temps_main_oeuvre_minutes, produit.id)
    )

    cursor.execute("DELETE FROM recette_items WHERE produit_id = %s", (produit.id,))
    for item in produit.recette:
        cursor.execute("INSERT INTO recette_items (produit_id, ressource_id, quantite) VALUES (%s, %s, %s)",
                       (produit.id, item.ressource_id, item.quantite))

    conn.commit()
    cursor.close()
    conn.close()

def supprimer_produit(produit_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM produits WHERE id = %s", (produit_id,)) # ON DELETE CASCADE s'occupe de la recette
    conn.commit()
    cursor.close()
    conn.close()

# --- Fonctions pour les Utilisateurs ---

def lister_utilisateurs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username FROM utilisateurs")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return users

def ajouter_utilisateur(username, password):
    password_hash = generate_password_hash(password)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO utilisateurs (username, password_hash) VALUES (%s, %s)", (username, password_hash))
    conn.commit()
    cursor.close()
    conn.close()

def supprimer_utilisateur(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM utilisateurs WHERE id = %s AND username != 'admin'", (user_id,)) # Sécurité pour ne pas supprimer l'admin
    conn.commit()
    cursor.close()
    conn.close()

# --- Fonctions pour les Clients ---

def lister_clients() -> List[Client]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, email, telephone, adresse FROM clients ORDER BY nom")
    clients = [Client(id=row[0], nom=row[1], email=row[2], telephone=row[3], adresse=row[4]) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return clients

def ajouter_client(client: Client):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO clients (nom, email, telephone, adresse) VALUES (%s, %s, %s, %s)",
                   (client.nom, client.email, client.telephone, client.adresse))
    conn.commit()
    cursor.close()
    conn.close()

def get_client_by_id(client_id: int) -> Optional[Client]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, email, telephone, adresse FROM clients WHERE id = %s", (client_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return Client(id=row[0], nom=row[1], email=row[2], telephone=row[3], adresse=row[4])
    return None

def mettre_a_jour_client(client: Client):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE clients SET nom = %s, email = %s, telephone = %s, adresse = %s WHERE id = %s",
                   (client.nom, client.email, client.telephone, client.adresse, client.id))
    conn.commit()
    cursor.close()
    conn.close()

def supprimer_client(client_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clients WHERE id = %s", (client_id,))
    conn.commit()
    cursor.close()
    conn.close()


# --- Fonctions pour les Ventes ---

def get_vente_by_id(vente_id: int) -> Optional[Vente]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, produit_id, client_id, quantite, date_vente, prix_total FROM ventes WHERE id = %s", (vente_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return Vente(id=row[0], produit_id=row[1], client_id=row[2], quantite=row[3], date_vente=str(row[4]), prix_total=row[5])
    return None

def lister_ventes() -> List[Dict]:
    """Retourne une liste de ventes enrichies avec le nom du produit et du client."""
    conn = get_db_connection()
    cursor = conn.cursor()
    # Utiliser LEFT JOIN pour ne pas exclure les ventes sans client
    cursor.execute("""
        SELECT v.id, v.date_vente, p.nom, v.quantite, v.prix_total, c.nom, v.client_id
        FROM ventes v
        JOIN produits p ON v.produit_id = p.id
        LEFT JOIN clients c ON v.client_id = c.id
        ORDER BY v.date_vente DESC
    """)
    ventes_enrichies = []
    for row in cursor.fetchall():
        ventes_enrichies.append({
            'id': row[0],
            'date_vente': row[1],
            'produit_nom': row[2],
            'quantite': row[3],
            'prix_total': row[4],
            'client_nom': row[5] or "N/A", # Afficher N/A si pas de client
            'client_id': row[6]
        })
    cursor.close()
    conn.close()
    return ventes_enrichies

def ajouter_vente(vente: Vente):
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Enregistrer la vente
    cursor.execute(
        "INSERT INTO ventes (produit_id, quantite, date_vente, prix_total) VALUES (%s, %s, %s, %s)",
        (vente.produit_id, vente.quantite, vente.date_vente, vente.prix_total)
    )

    # 2. Mettre à jour les stocks des ressources
    produit = get_produit_by_id(vente.produit_id)
    if produit:
        for item in produit.recette:
            stock_a_deduire = item.quantite * vente.quantite
            cursor.execute("UPDATE ressources SET stock = stock - %s WHERE id = %s", (stock_a_deduire, item.ressource_id))

    conn.commit()
    cursor.close()
    conn.close()

# --- Fonctions pour les Achats ---

def ajouter_achat(achat: Achat):
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Ajouter l'achat
    cursor.execute(
        "INSERT INTO achats (ressource_id, quantite, date_achat, cout_total) VALUES (%s, %s, %s, %s)",
        (achat.ressource_id, achat.quantite, achat.date_achat, achat.cout_total)
    )

    # 2. Mettre à jour le stock (logique à copier/adapter depuis l'ancienne version)
    cursor.execute("SELECT unites_par_lot, longueur_lot_cm, largeur_lot_cm FROM ressources WHERE id = %s", (achat.ressource_id,))
    res_data = cursor.fetchone()

    if res_data:
        unites_par_lot, longueur, largeur = res_data
        if longueur > 1 or largeur > 1:
            stock_ajoute = achat.quantite * longueur * largeur
        else:
            stock_ajoute = achat.quantite * unites_par_lot
        cursor.execute("UPDATE ressources SET stock = stock + %s WHERE id = %s", (stock_ajoute, achat.ressource_id))

    conn.commit()
    cursor.close()
    conn.close()

# --- Fonctions pour Rapports ---

def lister_ventes_par_periode(date_debut: str, date_fin: str) -> List[Vente]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, produit_id, quantite, date_vente, prix_total FROM ventes WHERE date_vente BETWEEN %s AND %s", (date_debut, date_fin))
    ventes = [Vente(id=row[0], produit_id=row[1], quantite=row[2], date_vente=str(row[3]), prix_total=row[4]) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return ventes

def lister_achats_par_periode(date_debut: str, date_fin: str) -> List[Achat]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, ressource_id, quantite, date_achat, cout_total FROM achats WHERE date_achat BETWEEN %s AND %s", (date_debut, date_fin))
    achats = [Achat(id=row[0], ressource_id=row[1], quantite=row[2], date_achat=str(row[3]), cout_total=row[4]) for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return achats

def get_produit_by_id(produit_id: int) -> Optional[Produit]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, prix_de_vente, categorie_fiscale, temps_machine_minutes, temps_main_oeuvre_minutes FROM produits WHERE id = %s", (produit_id,))
    p_row = cursor.fetchone()

    if not p_row:
        cursor.close()
        conn.close()
        return None

    produit = Produit(id=p_row[0], nom=p_row[1], prix_de_vente=p_row[2], categorie_fiscale=CategorieFiscale(p_row[3]),
                      temps_machine_minutes=p_row[4], temps_main_oeuvre_minutes=p_row[5])

    cursor.execute("SELECT ressource_id, quantite FROM recette_items WHERE produit_id = %s", (produit.id,))
    recette_rows = cursor.fetchall()
    produit.recette = [RecetteItem(ressource_id=r_row[0], quantite=r_row[1]) for r_row in recette_rows]

    cursor.close()
    conn.close()
    return produit

def get_ca_par_mois(date_debut: str, date_fin: str) -> Dict[str, float]:
    """Retourne le chiffre d'affaires total aggrégé par mois pour PostgreSQL."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT to_char(date_vente, 'YYYY-MM') as mois, SUM(prix_total)
        FROM ventes
        WHERE date_vente BETWEEN %s AND %s
        GROUP BY mois
        ORDER BY mois
    """, (date_debut, date_fin))

    resultats = cursor.fetchall()
    cursor.close()
    conn.close()
    return dict(resultats)

# --- Fonctions CRUD complètes ---

def lister_ressources() -> List[Ressource]:
    """Retourne la liste de toutes les ressources depuis PostgreSQL."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, fournisseur, url_fournisseur, prix_achat_lot, longueur_lot_cm, largeur_lot_cm, unites_par_lot, stock FROM ressources ORDER BY nom")
    rows = cursor.fetchall()

    ressources = []
    for row in rows:
        r = Ressource(id=row[0], nom=row[1], fournisseur=row[2], url_fournisseur=row[3], prix_achat_lot=row[4], longueur_lot_cm=row[5], largeur_lot_cm=row[6], unites_par_lot=row[7])
        r.stock = row[8]
        ressources.append(r)

    cursor.close()
    conn.close()
    return ressources

# Je vais ajouter une fonction qui n'existait pas mais qui est utile pour le web :
def get_ressource_by_id(ressource_id: int) -> Optional[Ressource]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, fournisseur, url_fournisseur, prix_achat_lot, longueur_lot_cm, largeur_lot_cm, unites_par_lot, stock FROM ressources WHERE id = %s", (ressource_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        r = Ressource(id=row[0], nom=row[1], fournisseur=row[2], url_fournisseur=row[3], prix_achat_lot=row[4], longueur_lot_cm=row[5], largeur_lot_cm=row[6], unites_par_lot=row[7])
        r.stock = row[8]
        return r
    return None

def ajouter_ressource(ressource: Ressource):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO ressources (nom, fournisseur, url_fournisseur, prix_achat_lot, longueur_lot_cm, largeur_lot_cm, unites_par_lot)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (ressource.nom, ressource.fournisseur, ressource.url_fournisseur, ressource.prix_achat_lot, ressource.longueur_lot_cm, ressource.largeur_lot_cm, ressource.unites_par_lot)
    )
    conn.commit()
    cursor.close()
    conn.close()

def mettre_a_jour_ressource(ressource: Ressource):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE ressources SET nom = %s, fournisseur = %s, url_fournisseur = %s, prix_achat_lot = %s,
        longueur_lot_cm = %s, largeur_lot_cm = %s, unites_par_lot = %s WHERE id = %s
        """,
        (ressource.nom, ressource.fournisseur, ressource.url_fournisseur, ressource.prix_achat_lot, ressource.longueur_lot_cm, ressource.largeur_lot_cm, ressource.unites_par_lot, ressource.id)
    )
    conn.commit()
    cursor.close()
    conn.close()

def supprimer_ressource(ressource_id: int):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM ressources WHERE id = %s", (ressource_id,))
    conn.commit()
    cursor.close()
    conn.close()
