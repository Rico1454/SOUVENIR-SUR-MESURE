import sqlite3
from typing import List, Optional, Dict
from .models import Ressource, Achat, Produit, Vente, RecetteItem, CategorieFiscale

DB_PATH = "gestion_entreprise.db"

def initialiser_db():
    """Crée les tables de la base de données si elles n'existent pas."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Table pour les ressources
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ressources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT NOT NULL,
        fournisseur TEXT,
        url_fournisseur TEXT DEFAULT '',
        prix_achat_lot REAL DEFAULT 0,
        longueur_lot_cm REAL DEFAULT 1,
        largeur_lot_cm REAL DEFAULT 1,
        unites_par_lot INTEGER DEFAULT 1,
        stock REAL DEFAULT 0
    )
    """)

    # Table pour les achats
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS achats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ressource_id INTEGER,
        quantite INTEGER NOT NULL,
        date_achat TEXT NOT NULL,
        cout_total REAL NOT NULL,
        FOREIGN KEY (ressource_id) REFERENCES ressources (id)
    )
    """)

    # Table pour les produits
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS produits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom TEXT NOT NULL,
        prix_de_vente REAL NOT NULL,
        categorie_fiscale TEXT NOT NULL,
        temps_machine_minutes REAL DEFAULT 0,
        temps_main_oeuvre_minutes REAL DEFAULT 0
    )
    """)

    # Table pour la recette des produits (lien plusieurs-à-plusieurs)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS recette_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produit_id INTEGER,
        ressource_id INTEGER,
        quantite REAL NOT NULL,
        FOREIGN KEY (produit_id) REFERENCES produits (id),
        FOREIGN KEY (ressource_id) REFERENCES ressources (id)
    )
    """)

    # Table pour les ventes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ventes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        produit_id INTEGER,
        quantite INTEGER NOT NULL,
        date_vente TEXT NOT NULL,
        prix_total REAL NOT NULL,
        FOREIGN KEY (produit_id) REFERENCES produits (id)
    )
    """)

    conn.commit()
    conn.close()

# --- Fonctions pour les produits ---

def ajouter_produit(produit: Produit) -> Produit:
    """Ajoute un produit et sa recette à la base de données."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Ajouter le produit principal
    cursor.execute("""
        INSERT INTO produits (nom, prix_de_vente, categorie_fiscale, temps_machine_minutes, temps_main_oeuvre_minutes)
        VALUES (?, ?, ?, ?, ?)
    """, (produit.nom, produit.prix_de_vente, produit.categorie_fiscale.value, produit.temps_machine_minutes, produit.temps_main_oeuvre_minutes))
    produit.id = cursor.lastrowid

    # 2. Ajouter les éléments de la recette
    for item in produit.recette:
        cursor.execute("""
            INSERT INTO recette_items (produit_id, ressource_id, quantite)
            VALUES (?, ?, ?)
        """, (produit.id, item.ressource_id, item.quantite))

    conn.commit()
    conn.close()
    return produit

def mettre_a_jour_produit(produit: Produit):
    """Met à jour les informations d'un produit existant ET sa recette."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # 1. Mettre à jour les infos principales du produit
    cursor.execute("""
        UPDATE produits
        SET nom = ?, prix_de_vente = ?, categorie_fiscale = ?,
            temps_machine_minutes = ?, temps_main_oeuvre_minutes = ?
        WHERE id = ?
    """, (produit.nom, produit.prix_de_vente, produit.categorie_fiscale.value,
          produit.temps_machine_minutes, produit.temps_main_oeuvre_minutes, produit.id))

    # 2. Mettre à jour la recette (supprimer l'ancienne, insérer la nouvelle)
    cursor.execute("DELETE FROM recette_items WHERE produit_id = ?", (produit.id,))
    for item in produit.recette:
        cursor.execute("""
            INSERT INTO recette_items (produit_id, ressource_id, quantite)
            VALUES (?, ?, ?)
        """, (produit.id, item.ressource_id, item.quantite))

    conn.commit()
    conn.close()

def lister_produits() -> List[Produit]:
    """Retourne la liste de tous les produits avec leur recette."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT id, nom, prix_de_vente, categorie_fiscale, temps_machine_minutes, temps_main_oeuvre_minutes FROM produits")
    produits_rows = cursor.fetchall()

    produits = []
    for p_row in produits_rows:
        produit = Produit(
            id=p_row[0],
            nom=p_row[1],
            prix_de_vente=p_row[2],
            categorie_fiscale=CategorieFiscale(p_row[3]), # Conversion de str en Enum
            temps_machine_minutes=p_row[4],
            temps_main_oeuvre_minutes=p_row[5]
        )

        # Récupérer la recette pour ce produit
        cursor.execute("SELECT ressource_id, quantite FROM recette_items WHERE produit_id = ?", (produit.id,))
        recette_rows = cursor.fetchall()
        produit.recette = [RecetteItem(ressource_id=r_row[0], quantite=r_row[1]) for r_row in recette_rows]
        produits.append(produit)

    conn.close()
    return produits

def supprimer_produit(produit_id: int):
    """Supprime un produit et sa recette de la base de données."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # 1. Supprimer les items de la recette
    cursor.execute("DELETE FROM recette_items WHERE produit_id = ?", (produit_id,))
    # 2. Supprimer le produit lui-même
    cursor.execute("DELETE FROM produits WHERE id = ?", (produit_id,))
    conn.commit()
    conn.close()

def get_ca_par_mois(date_debut: str, date_fin: str) -> Dict[str, float]:
    """Retourne le chiffre d'affaires total aggrégé par mois."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT strftime('%Y-%m', date_vente) as mois, SUM(prix_total)
        FROM ventes
        WHERE date_vente BETWEEN ? AND ?
        GROUP BY mois
        ORDER BY mois
    """, (date_debut, date_fin))

    resultats = cursor.fetchall()
    conn.close()
    return dict(resultats)

# --- Fonctions pour les ventes ---

def ajouter_vente(vente: Vente):
    """Ajoute une vente et met à jour le stock des ressources utilisées."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Enregistrer la vente
    cursor.execute("""
        INSERT INTO ventes (produit_id, quantite, date_vente, prix_total)
        VALUES (?, ?, ?, ?)
    """, (vente.produit_id, vente.quantite, vente.date_vente, vente.prix_total))

    # 2. Mettre à jour les stocks des ressources
    # On récupère la recette du produit vendu
    cursor.execute("SELECT ressource_id, quantite FROM recette_items WHERE produit_id = ?", (vente.produit_id,))
    recette_items = cursor.fetchall()

    for item in recette_items:
        ressource_id, quantite_par_produit = item
        stock_a_deduire = quantite_par_produit * vente.quantite
        cursor.execute("UPDATE ressources SET stock = stock - ? WHERE id = ?", (stock_a_deduire, ressource_id))

    conn.commit()
    conn.close()

def lister_ventes_par_periode(date_debut: str, date_fin: str) -> List[Vente]:
    """Récupère toutes les ventes dans une période donnée."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, produit_id, quantite, date_vente, prix_total
        FROM ventes
        WHERE date_vente BETWEEN ? AND ?
    """, (date_debut, date_fin))
    ventes = [Vente(id=row[0], produit_id=row[1], quantite=row[2], date_vente=row[3], prix_total=row[4]) for row in cursor.fetchall()]
    conn.close()
    return ventes

def lister_achats_par_periode(date_debut: str, date_fin: str) -> List[Achat]:
    """Récupère tous les achats dans une période donnée."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, ressource_id, quantite, date_achat, cout_total
        FROM achats
        WHERE date_achat BETWEEN ? AND ?
    """, (date_debut, date_fin))
    achats = [Achat(id=row[0], ressource_id=row[1], quantite=row[2], date_achat=row[3], cout_total=row[4]) for row in cursor.fetchall()]
    conn.close()
    return achats

def get_produit_par_id(produit_id: int) -> Optional[Produit]:
    # Cette fonction est un peu redondante avec lister_produits mais utile pour la simplicité
    # Dans une application plus grande, on optimiserait
    for p in lister_produits():
        if p.id == produit_id:
            return p
    return None

# --- Fonctions pour les ressources ---

def ajouter_ressource(ressource: Ressource) -> Ressource:
    """Ajoute une ressource à la base de données."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO ressources (nom, fournisseur, url_fournisseur, prix_achat_lot, longueur_lot_cm, largeur_lot_cm, unites_par_lot)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (ressource.nom, ressource.fournisseur, ressource.url_fournisseur, ressource.prix_achat_lot, ressource.longueur_lot_cm, ressource.largeur_lot_cm, ressource.unites_par_lot))
    ressource.id = cursor.lastrowid
    conn.commit()
    conn.close()
    return ressource

def mettre_a_jour_ressource(ressource: Ressource):
    """Met à jour les informations d'une ressource existante."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE ressources
        SET nom = ?, fournisseur = ?, url_fournisseur = ?, prix_achat_lot = ?,
            longueur_lot_cm = ?, largeur_lot_cm = ?, unites_par_lot = ?
        WHERE id = ?
    """, (ressource.nom, ressource.fournisseur, ressource.url_fournisseur,
          ressource.prix_achat_lot, ressource.longueur_lot_cm,
          ressource.largeur_lot_cm, ressource.unites_par_lot, ressource.id))
    conn.commit()
    conn.close()

def supprimer_ressource(ressource_id: int):
    """Supprime une ressource de la base de données."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # On pourrait ajouter une vérification pour s'assurer qu'elle n'est pas utilisée dans une recette
    cursor.execute("DELETE FROM ressources WHERE id = ?", (ressource_id,))
    conn.commit()
    conn.close()

def lister_ressources() -> List[Ressource]:
    """Retourne la liste de toutes les ressources."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, nom, fournisseur, url_fournisseur, prix_achat_lot, longueur_lot_cm, largeur_lot_cm, unites_par_lot, stock FROM ressources")
    rows = cursor.fetchall()
    conn.close()

    ressources = []
    for row in rows:
        r = Ressource(id=row[0], nom=row[1], fournisseur=row[2], url_fournisseur=row[3], prix_achat_lot=row[4], longueur_lot_cm=row[5], largeur_lot_cm=row[6], unites_par_lot=row[7])
        r.stock = row[8]
        ressources.append(r)
    return ressources

# --- Fonctions pour les achats ---

def ajouter_achat(achat: Achat):
    """Ajoute un achat et met à jour le stock de la ressource."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Ajouter l'achat
    cursor.execute("""
        INSERT INTO achats (ressource_id, quantite, date_achat, cout_total)
        VALUES (?, ?, ?, ?)
    """, (achat.ressource_id, achat.quantite, achat.date_achat, achat.cout_total))

    # 2. Mettre à jour le stock de la ressource
    # On suppose que la 'quantite' dans Achat est le nombre de lots
    cursor.execute("SELECT unites_par_lot, longueur_lot_cm, largeur_lot_cm FROM ressources WHERE id = ?", (achat.ressource_id,))
    res_data = cursor.fetchone()

    if res_data:
        unites_par_lot, longueur, largeur = res_data
        if longueur > 1 or largeur > 1:
            # Ressource au cm², on ajoute la surface
            stock_ajoute = achat.quantite * longueur * largeur
        else:
            # Ressource à l'unité, on ajoute le nombre d'unités
            stock_ajoute = achat.quantite * unites_par_lot

        cursor.execute("UPDATE ressources SET stock = stock + ? WHERE id = ?", (stock_ajoute, achat.ressource_id))

    conn.commit()
    conn.close()
