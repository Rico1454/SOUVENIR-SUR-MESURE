from fpdf import FPDF
from models import Vente, Produit, Client, Configuration

class PDF(FPDF):
    def __init__(self, config: Configuration):
        super().__init__()
        self.config = config

    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'FACTURE', 0, 1, 'C')
        self.set_font('Arial', '', 10)
        self.multi_cell(0, 5, f"{self.config.nom_entreprise}\n{self.config.adresse_entreprise}\n{self.config.email_entreprise}\nSIRET: {self.config.siret}")
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def generer_facture_pdf(vente: Vente, produit: Produit, client: Client, config: Configuration):
    pdf = PDF(config)
    pdf.add_page()
    pdf.set_font('Arial', '', 12)

    # Informations du client
    if client:
        pdf.cell(0, 10, f"Facturé à : {client.nom}", 0, 1)
        pdf.cell(0, 10, client.adresse, 0, 1)
    pdf.ln(10)

    # Détails de la facture
    pdf.cell(0, 10, f"Date de la vente : {vente.date_vente}", 0, 1)
    pdf.cell(0, 10, f"Facture N° : {vente.id}", 0, 1)
    pdf.ln(10)

    # Tableau des produits
    pdf.cell(100, 10, 'Description', 1)
    pdf.cell(30, 10, 'Quantité', 1)
    pdf.cell(30, 10, 'Prix Unitaire', 1)
    pdf.cell(30, 10, 'Total', 1, 1)

    pdf.cell(100, 10, produit.nom, 1)
    pdf.cell(30, 10, str(vente.quantite), 1)
    pdf.cell(30, 10, f"{produit.prix_de_vente:.2f} EUR", 1)
    pdf.cell(30, 10, f"{vente.prix_total:.2f} EUR", 1, 1)
    pdf.ln(10)

    # Total
    pdf.cell(160, 10, 'TOTAL', 0, 0, 'R')
    pdf.cell(30, 10, f"{vente.prix_total:.2f} EUR", 1, 1)

    # Retourne le PDF en tant que bytes
    return pdf.output(dest='S').encode('latin-1')
