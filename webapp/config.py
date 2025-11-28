from dataclasses import dataclass

@dataclass
class Configuration:
    """Stocke les paramètres globaux de l'application."""
    # Coûts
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
