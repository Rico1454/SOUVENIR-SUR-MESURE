import psycopg2
import os
from typing import List, Optional, Dict
from .models import Ressource, Achat, Produit, Vente, RecetteItem, CategorieFiscale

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
            id SERIAL PRIMARY KEY, produit_id INTEGER REFERENCES produits(id), quantite INTEGER NOT NULL,
            date_vente DATE NOT NULL, prix_total REAL NOT NULL
        )
        """
    ]

    for table_sql in tables:
        cursor.execute(table_sql)

    conn.commit()
    cursor.close()
    conn.close()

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
