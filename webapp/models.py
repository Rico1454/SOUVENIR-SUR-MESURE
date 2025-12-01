from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional

class CategorieFiscale(Enum):
    VENTE_MARCHANDISES = "Vente de marchandises"
    PRESTATION_SERVICES = "Prestation de services"

@dataclass
class Ressource:
    """Représente une matière première ou un consommable."""
    id: int
    nom: str
    fournisseur: str
    url_fournisseur: str = ""
    # Pour les matières premières (calcul au cm²)
    prix_achat_lot: float = 0.0
    longueur_lot_cm: float = 1.0
    largeur_lot_cm: float = 1.0
    # Pour les consommables (calcul à l'unité)
    unites_par_lot: int = 1
    stock: float = 0.0

    @property
    def prix_unitaire(self) -> float:
        """Calcule le prix soit au cm² soit à l'unité."""
        if self.longueur_lot_cm > 1 or self.largeur_lot_cm > 1:
            surface_totale = self.longueur_lot_cm * self.largeur_lot_cm
            if surface_totale > 0:
                return self.prix_achat_lot / surface_totale
            return 0.0
        else:
            if self.unites_par_lot > 0:
                return self.prix_achat_lot / self.unites_par_lot
            return 0.0

@dataclass
class Achat:
    """Représente un achat de ressources."""
    id: int
    ressource_id: int
    quantite: int # Nombre de lots achetés
    date_achat: str
    cout_total: float

@dataclass
class RecetteItem:
    """Un élément de la recette d'un produit."""
    ressource_id: int
    quantite: float # soit en cm², soit en unités

@dataclass
class Produit:
    """Représente un produit fini."""
    id: int
    nom: str
    prix_de_vente: float
    categorie_fiscale: CategorieFiscale
    recette: List[RecetteItem] = field(default_factory=list)
    temps_machine_minutes: float = 0.0
    temps_main_oeuvre_minutes: float = 0.0

@dataclass
class Client:
    """Représente un client."""
    id: int
    nom: str
    email: str
    telephone: str
    adresse: str

@dataclass
class Vente:
    """Représente une vente d'un produit."""
    id: int
    produit_id: int
    client_id: Optional[int]
    quantite: int
    date_vente: str
    prix_total: float

@dataclass
class Configuration:
    """Représente la configuration globale et unifiée de l'application."""
    # Informations sur l'entreprise pour les factures
    nom_entreprise: str = "Votre Entreprise"
    adresse_entreprise: str = "Votre Adresse\nVotre Ville"
    email_entreprise: str = "contact@votre-entreprise.com"
    siret: str = "Votre SIRET"

    # Paramètres de coût
    seuil_stock_faible: float = 10.0
    tarif_horaire_main_oeuvre: float = 20.0  # en €/heure
    consommation_laser_kwh: float = 1.5     # en kWh
    prix_kwh: float = 0.25                  # en €

    # Taux de cotisations sociales (en pourcentage)
    taux_cotisations_vente: float = 12.3
    taux_cotisations_service: float = 21.2

    # Option pour le versement libératoire (en pourcentage du CA)
    appliquer_versement_liberatoire: bool = False
    taux_versement_liberatoire_vente: float = 1.0
    taux_versement_liberatoire_service: float = 1.7

    # Sauvegardes
    activer_sauvegardes_auto: bool = True

    @property
    def cout_minute_machine(self) -> float:
        """Calcule le coût d'utilisation de la machine par minute."""
        cout_horaire = self.consommation_laser_kwh * self.prix_kwh
        return cout_horaire / 60

    @property
    def cout_minute_main_oeuvre(self) -> float:
        """Calcule le coût de la main d'œuvre par minute."""
        return self.tarif_horaire_main_oeuvre / 60
