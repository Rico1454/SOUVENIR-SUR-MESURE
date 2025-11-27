from typing import Dict
from .models import Configuration, CategorieFiscale
from .database import lister_ventes_par_periode, lister_achats_par_periode, get_produit_by_id

def generer_rapport_activite(date_debut: str, date_fin: str, config: Configuration) -> Dict:
    """Génère un rapport financier et fiscal complet pour une période donnée."""

    ventes = lister_ventes_par_periode(date_debut, date_fin)
    achats = lister_achats_par_periode(date_debut, date_fin)

    ca_ventes = 0.0
    ca_services = 0.0

    for vente in ventes:
        produit = get_produit_by_id(vente.produit_id)
        if produit:
            if produit.categorie_fiscale == CategorieFiscale.VENTE_MARCHANDISES:
                ca_ventes += vente.prix_total
            else:
                ca_services += vente.prix_total

    ca_total = ca_ventes + ca_services

    cotisations_ventes = ca_ventes * (config.taux_cotisations_vente / 100)
    cotisations_services = ca_services * (config.taux_cotisations_service / 100)
    total_cotisations = cotisations_ventes + cotisations_services

    impot_liberatoire = 0.0
    if config.appliquer_versement_liberatoire:
        impot_ventes = ca_ventes * (config.taux_versement_liberatoire_vente / 100)
        impot_services = ca_services * (config.taux_versement_liberatoire_service / 100)
        impot_liberatoire = impot_ventes + impot_services

    total_charges = total_cotisations + impot_liberatoire
    total_depenses = sum(achat.cout_total for achat in achats)
    benefice_net = ca_total - total_depenses - total_charges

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
