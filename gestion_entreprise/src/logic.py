from typing import Dict
from .models import Produit, CategorieFiscale
from .config import Configuration
from .database import lister_ressources, lister_ventes_par_periode, lister_achats_par_periode, get_produit_par_id

def calculer_cout_revient(produit: Produit, config: Configuration) -> float:
    """
    Calcule le coût de revient d'un produit en se basant sur sa recette,
    le temps machine et le temps de main d'œuvre.
    """

    # 1. Calculer le coût des matières premières
    cout_matieres = 0.0

    # Pour éviter de multiples appels à la DB, on charge les ressources une fois
    ressources_db = {r.id: r for r in lister_ressources()}

    for item in produit.recette:
        ressource = ressources_db.get(item.ressource_id)
        if ressource:
            cout_matieres += item.quantite * ressource.prix_unitaire

    # 2. Calculer le coût de la machine
    cout_machine = produit.temps_machine_minutes * config.cout_minute_machine

    # 3. Calculer le coût de la main d'œuvre
    cout_main_oeuvre = produit.temps_main_oeuvre_minutes * config.cout_minute_main_oeuvre

    # 4. Sommer le tout
    cout_total = cout_matieres + cout_machine + cout_main_oeuvre

    return cout_total

def generer_rapport_activite(date_debut: str, date_fin: str, config: Configuration) -> Dict:
    """Génère un rapport financier et fiscal pour une période donnée."""

    # 1. Récupérer les données
    ventes = lister_ventes_par_periode(date_debut, date_fin)
    achats = lister_achats_par_periode(date_debut, date_fin)

    # 2. Calculer le chiffre d'affaires (CA) par catégorie
    ca_ventes = 0.0
    ca_services = 0.0

    for vente in ventes:
        produit = get_produit_par_id(vente.produit_id)
        if produit:
            if produit.categorie_fiscale == CategorieFiscale.VENTE_MARCHANDISES:
                ca_ventes += vente.prix_total
            else:
                ca_services += vente.prix_total

    ca_total = ca_ventes + ca_services

    # 3. Calculer les cotisations sociales
    cotisations_ventes = ca_ventes * (config.taux_cotisations_vente / 100)
    cotisations_services = ca_services * (config.taux_cotisations_service / 100)
    total_cotisations = cotisations_ventes + cotisations_services

    # 4. Calculer le versement libératoire (si activé)
    impot_liberatoire = 0.0
    if config.appliquer_versement_liberatoire:
        impot_ventes = ca_ventes * (config.taux_versement_liberatoire_vente / 100)
        impot_services = ca_services * (config.taux_versement_liberatoire_service / 100)
        impot_liberatoire = impot_ventes + impot_services

    # 5. Calculer le total des charges
    total_charges = total_cotisations + impot_liberatoire

    # 6. Calculer le total des dépenses
    total_depenses = sum(achat.cout_total for achat in achats)

    # 7. Calculer le bénéfice net
    benefice_net = ca_total - total_depenses - total_charges

    # 8. Construire le rapport
    rapport = {
        "période": f"Du {date_debut} au {date_fin}",
        "chiffre_affaires_total": ca_total,
        "ca_ventes_marchandises": ca_ventes,
        "ca_prestations_services": ca_services,
        "total_depenses": total_depenses,
        "cotisations_sociales": total_cotisations,
        "impot_versement_liberatoire": impot_liberatoire,
        "total_charges_a_payer": total_charges,
        "benefice_net_estime": benefice_net
    }

    return rapport
