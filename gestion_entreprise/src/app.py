import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.dialogs import Messagebox
from .database import initialiser_db, ajouter_ressource, lister_ressources, ajouter_produit, lister_produits, ajouter_achat, ajouter_vente, supprimer_ressource, supprimer_produit, mettre_a_jour_ressource, mettre_a_jour_produit
from .models import Ressource, Configuration, Produit, RecetteItem, CategorieFiscale, Achat, Vente
from .logic import generer_rapport_activite
from .config_manager import charger_config, sauvegarder_config
from datetime import date
import csv
from tkinter import filedialog
import webbrowser
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from .database import get_ca_par_mois
import os
import shutil

class App(ttk.Window):
    def __init__(self):
        super().__init__(themename="litera", title="Gestion d'Entreprise", size=(1200, 800))
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=BOTH, expand=YES, padx=10, pady=10)

        # Charger la configuration
        self.config = charger_config()

        # Créer les onglets
        self.creer_onglet_dashboard()
        self.creer_onglet_ressources()
        self.creer_onglet_produits()
        self.creer_onglet_ventes()
        self.creer_onglet_achats()
        self.creer_onglet_parametres()

        # Lier la fermeture
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def creer_onglet_dashboard(self):
        dashboard_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(dashboard_frame, text="📊 Tableau de Bord")

        # --- Frame de sélection de la période ---
        period_frame = ttk.Frame(dashboard_frame)
        period_frame.pack(fill=X, pady=10)

        ttk.Label(period_frame, text="Date de début:").pack(side=LEFT, padx=5)
        self.date_debut_entry = ttk.DateEntry(period_frame, bootstyle=PRIMARY)
        self.date_debut_entry.pack(side=LEFT, padx=5)

        ttk.Label(period_frame, text="Date de fin:").pack(side=LEFT, padx=5)
        self.date_fin_entry = ttk.DateEntry(period_frame, bootstyle=PRIMARY)
        self.date_fin_entry.pack(side=LEFT, padx=5)

        generate_button = ttk.Button(period_frame, text="📊 Générer Rapport", command=self.afficher_rapport)
        generate_button.pack(side=LEFT, padx=20)

        export_button = ttk.Button(period_frame, text="📄 Exporter en CSV", command=self.exporter_rapport_csv)
        export_button.pack(side=LEFT, padx=5)

        # --- Frame pour afficher le rapport ---
        self.rapport_frame = ttk.Frame(dashboard_frame, padding=10)
        self.rapport_frame.pack(fill=BOTH, expand=YES)

    def afficher_rapport(self):
        """Génère et affiche le rapport d'activité sous forme de graphique."""
        for widget in self.rapport_frame.winfo_children():
            widget.destroy()

        date_debut = self.date_debut_entry.entry.get()
        date_fin = self.date_fin_entry.entry.get()

        # Afficher le graphique
        self.afficher_graphique_ca(date_debut, date_fin)

    def afficher_graphique_ca(self, date_debut, date_fin):
        donnees_ca = get_ca_par_mois(date_debut, date_fin)

        if not donnees_ca:
            ttk.Label(self.rapport_frame, text="Aucune donnée de vente pour cette période.").pack()
            return

        fig = Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)

        mois = donnees_ca.keys()
        ca = donnees_ca.values()

        ax.bar(mois, ca, color='skyblue')
        ax.set_title('Chiffre d\'Affaires Mensuel')
        ax.set_ylabel('Chiffre d\'Affaires (€)')
        ax.set_xlabel('Mois')
        fig.autofmt_xdate() # Rotation des dates

        canvas = FigureCanvasTkAgg(fig, master=self.rapport_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=YES)

    def creer_onglet_ressources(self):
        ressources_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(ressources_frame, text="📦 Ressources")
        # --- Contenu de l'onglet ---
        # Frame pour le formulaire d'ajout
        form_frame = ttk.Frame(ressources_frame)
        form_frame.pack(fill=X, padx=5, pady=5)

        ttk.Label(form_frame, text="Nom:").grid(row=0, column=0, padx=5, pady=5, sticky=W)
        self.nom_ressource_entry = ttk.Entry(form_frame)
        self.nom_ressource_entry.grid(row=0, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Fournisseur:").grid(row=1, column=0, padx=5, pady=5, sticky=W)
        self.fournisseur_ressource_entry = ttk.Entry(form_frame)
        self.fournisseur_ressource_entry.grid(row=1, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="URL Fournisseur:").grid(row=2, column=0, padx=5, pady=5, sticky=W)
        self.url_fournisseur_entry = ttk.Entry(form_frame)
        self.url_fournisseur_entry.grid(row=2, column=1, padx=5, pady=5, sticky=EW)

        self.url_fournisseur_entry.grid(row=2, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Prix du lot (€):").grid(row=3, column=0, padx=5, pady=5, sticky=W)
        self.prix_lot_entry = ttk.Entry(form_frame)
        self.prix_lot_entry.grid(row=3, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Dimensions (L x l en cm):").grid(row=4, column=0, padx=5, pady=5, sticky=W)
        self.longueur_lot_entry = ttk.Entry(form_frame)
        self.longueur_lot_entry.grid(row=4, column=1, padx=5, pady=5, sticky=W)
        self.largeur_lot_entry = ttk.Entry(form_frame)
        self.largeur_lot_entry.grid(row=4, column=2, padx=5, pady=5, sticky=W)

        ttk.Label(form_frame, text="Unités par lot (si pas de cm²):").grid(row=5, column=0, padx=5, pady=5, sticky=W)
        self.unites_lot_entry = ttk.Entry(form_frame)
        self.unites_lot_entry.grid(row=5, column=1, padx=5, pady=5, sticky=EW)

        add_button = ttk.Button(form_frame, text="➕ Ajouter Ressource", command=self.ajouter_nouvelle_ressource)
        add_button.grid(row=6, column=0, columnspan=3, pady=10)

        # Frame pour le tableau
        table_frame = ttk.Frame(ressources_frame)
        table_frame.pack(fill=BOTH, expand=YES, pady=10)

        colonnes = ("id", "nom", "stock", "fournisseur", "url", "prix_cm2_unite")
        self.ressources_tree = ttk.Treeview(table_frame, columns=colonnes, show="headings")

        self.ressources_tree.heading("id", text="ID")
        self.ressources_tree.heading("nom", text="Nom")
        for col in colonnes:
            self.ressources_tree.heading(col, text=col.replace('_', ' ').capitalize(), command=lambda _col=col: self.trier_treeview(self.ressources_tree, _col, False))

        self.ressources_tree.column("id", width=50, anchor=CENTER)
        self.ressources_tree.column("stock", width=100, anchor=E)

        self.ressources_tree.pack(side=LEFT, fill=BOTH, expand=YES)

        # --- Barre latérale avec boutons d'action ---
        sidebar = ttk.Frame(table_frame)
        sidebar.pack(side=LEFT, fill=Y, padx=10)

        delete_button = ttk.Button(sidebar, text="❌ Supprimer", command=self.supprimer_ressource_selectionnee)
        delete_button.pack(pady=5)

        # Lier le double-clic à l'édition
        self.ressources_tree.bind("<Double-1>", self.ouvrir_fenetre_edition_ressource)

        self.rafraichir_liste_ressources()

    def ajouter_nouvelle_ressource(self):
        """Récupère les données du formulaire, crée et ajoute une ressource."""
        try:
            nom = self.nom_ressource_entry.get()
            fournisseur = self.fournisseur_ressource_entry.get()
            url_fournisseur = self.url_fournisseur_entry.get()
            prix_lot = float(self.prix_lot_entry.get() or 0)
            longueur = float(self.longueur_lot_entry.get() or 1)
            largeur = float(self.largeur_lot_entry.get() or 1)
            unites = int(self.unites_lot_entry.get() or 1)

            if not nom:
                Messagebox.show_error("Le nom est obligatoire.", "Erreur de saisie")
                return

            nouvelle_ressource = Ressource(
                id=0, nom=nom, fournisseur=fournisseur, url_fournisseur=url_fournisseur,
                prix_achat_lot=prix_lot, longueur_lot_cm=longueur,
                largeur_lot_cm=largeur, unites_par_lot=unites
            )

            ajouter_ressource(nouvelle_ressource)
            Messagebox.show_info(f"La ressource '{nom}' a été ajoutée avec succès.", "Succès")

            # Vider les champs
            self.nom_ressource_entry.delete(0, END)
            self.fournisseur_ressource_entry.delete(0, END)
            self.url_fournisseur_entry.delete(0, END)
            self.prix_lot_entry.delete(0, END)
            self.longueur_lot_entry.delete(0, END)
            self.largeur_lot_entry.delete(0, END)
            self.unites_lot_entry.delete(0, END)

            self.rafraichir_liste_ressources()

        except ValueError:
            Messagebox.show_error("Veuillez vérifier que les valeurs numériques sont correctes.", "Erreur de format")
        except Exception as e:
            Messagebox.show_error(f"Une erreur est survenue: {e}", "Erreur")

    def rafraichir_liste_ressources(self):
        """Vide et remplit le tableau des ressources avec les données de la DB."""
        # Vider le tableau
        for item in self.ressources_tree.get_children():
            self.ressources_tree.delete(item)

        # Remplir avec les nouvelles données
        ressources = lister_ressources()
        for res in ressources:
            prix_str = f"{res.prix_unitaire:.4f}"
            stock_str = f"{res.stock:.2f}"

            tags = ()
            if res.stock <= self.config.seuil_stock_faible:
                tags = ('stock_faible',)

            self.ressources_tree.insert("", END, values=(res.id, res.nom, stock_str, res.fournisseur, res.url_fournisseur, prix_str), tags=tags)

    def supprimer_ressource_selectionnee(self):
        selection = self.ressources_tree.selection()
        if not selection:
            Messagebox.show_warning("Aucune sélection", "Veuillez sélectionner une ressource à supprimer.")
            return

        item = self.ressources_tree.item(selection[0])
        ressource_id = item['values'][0]
        nom_ressource = item['values'][1]

        if Messagebox.ask_yes_no("Confirmer la suppression", f"Êtes-vous sûr de vouloir supprimer '{nom_ressource}' ?"):
            try:
                supprimer_ressource(ressource_id)
                self.rafraichir_liste_ressources()
                Messagebox.showinfo("Succès", "La ressource a été supprimée.")
            except Exception as e:
                Messagebox.showerror("Erreur", f"Impossible de supprimer la ressource. Elle est peut-être utilisée dans une recette.\n{e}")

    def ouvrir_fenetre_edition_ressource(self, event):
        selection = self.ressources_tree.selection()
        if not selection:
            return

        item = self.ressources_tree.item(selection[0])
        ressource_id = item['values'][0]

        # On récupère l'objet complet
        ressource_a_editer = next((r for r in lister_ressources() if r.id == ressource_id), None)
        if not ressource_a_editer:
            return

        # Création de la fenêtre
        win = ttk.Toplevel(self, title="Éditer la ressource")
        win.geometry("400x400")

        form_frame = ttk.Frame(win, padding=20)
        form_frame.pack(expand=YES, fill=BOTH)

        # Création des champs (similaire au formulaire d'ajout)
        fields = ["nom", "fournisseur", "url_fournisseur", "prix_achat_lot", "longueur_lot_cm", "largeur_lot_cm", "unites_par_lot"]
        entries = {}
        for i, field in enumerate(fields):
            ttk.Label(form_frame, text=f"{field.replace('_', ' ').capitalize()}:").grid(row=i, column=0, sticky=W, pady=5)
            entry = ttk.Entry(form_frame)
            entry.insert(0, getattr(ressource_a_editer, field))
            entry.grid(row=i, column=1, sticky=EW, pady=5)
            entries[field] = entry

        def sauvegarder():
            try:
                # Mettre à jour l'objet ressource avec les nouvelles valeurs
                for field, entry in entries.items():
                    setattr(ressource_a_editer, field, type(getattr(ressource_a_editer, field))(entry.get()))

                mettre_a_jour_ressource(ressource_a_editer)
                self.rafraichir_liste_ressources()
                win.destroy()
                Messagebox.showinfo("Succès", "Ressource mise à jour.")
            except Exception as e:
                Messagebox.showerror("Erreur", f"Impossible de sauvegarder: {e}", parent=win)

        def ouvrir_url():
            url = entries["url_fournisseur"].get()
            if url and not url.startswith("http"):
                url = "http://" + url
            if url:
                webbrowser.open_new_tab(url)

        url_button = ttk.Button(form_frame, text="🔗 Visiter le site", command=ouvrir_url)
        url_button.grid(row=len(fields), column=0, columnspan=2, pady=5)

        save_button = ttk.Button(form_frame, text="💾 Enregistrer", command=sauvegarder)
        save_button.grid(row=len(fields) + 1, column=0, columnspan=2, pady=20)

    def creer_onglet_produits(self):
        produits_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(produits_frame, text="✨ Produits")
        # --- Contenu de l'onglet ---
        # Frame principale divisée en 2
        main_frame = ttk.Frame(produits_frame)
        main_frame.pack(fill=BOTH, expand=YES)
        form_frame = ttk.Frame(main_frame, padding=10)
        form_frame.pack(side=LEFT, fill=Y, padx=5, pady=5)
        table_frame = ttk.Frame(main_frame)
        table_frame.pack(side=LEFT, fill=BOTH, expand=YES, padx=5, pady=5)

        # --- Formulaire ---
        ttk.Label(form_frame, text="Nom du produit:").pack(anchor=W)
        self.nom_produit_entry = ttk.Entry(form_frame)
        self.nom_produit_entry.pack(fill=X, pady=2)

        ttk.Label(form_frame, text="Prix de vente (€):").pack(anchor=W)
        self.prix_produit_entry = ttk.Entry(form_frame)
        self.prix_produit_entry.pack(fill=X, pady=2)

        ttk.Label(form_frame, text="Catégorie Fiscale:").pack(anchor=W)
        self.categorie_produit_combo = ttk.Combobox(form_frame, values=["Vente de marchandises", "Prestation de services"])
        self.categorie_produit_combo.pack(fill=X, pady=2)

        ttk.Label(form_frame, text="Temps machine (min):").pack(anchor=W)
        self.temps_machine_entry = ttk.Entry(form_frame)
        self.temps_machine_entry.pack(fill=X, pady=2)

        ttk.Label(form_frame, text="Temps main d'œuvre (min):").pack(anchor=W)
        self.temps_main_oeuvre_entry = ttk.Entry(form_frame)
        self.temps_main_oeuvre_entry.pack(fill=X, pady=2)

        # --- Section Recette ---
        recette_frame = ttk.Labelframe(form_frame, text="Recette du produit", padding=10)
        recette_frame.pack(fill=X, pady=10)

        ttk.Label(recette_frame, text="Ressource:").pack(anchor=W)
        self.recette_ressource_combo = ttk.Combobox(recette_frame)
        self.recette_ressource_combo.pack(fill=X, pady=2)

        ttk.Label(recette_frame, text="Quantité (cm² ou unité):").pack(anchor=W)
        self.recette_quantite_entry = ttk.Entry(recette_frame)
        self.recette_quantite_entry.pack(fill=X, pady=2)

        ttk.Button(recette_frame, text="➕ Ajouter à la recette").pack(pady=5)

        self.recette_listbox = ttk.Treeview(recette_frame, columns=("nom", "qte"), show="headings", height=4)
        self.recette_listbox.heading("nom", text="Ressource")
        self.recette_listbox.heading("qte", text="Quantité")
        self.recette_listbox.pack(fill=X, pady=5)

        ttk.Button(form_frame, text="💾 Enregistrer le Produit").pack(pady=10)

        # --- Tableau des produits ---
        colonnes = ("id", "nom", "prix", "categorie")
        self.produits_tree = ttk.Treeview(table_frame, columns=colonnes, show="headings")
        for col in colonnes:
            self.produits_tree.heading(col, text=col.replace('_', ' ').capitalize(), command=lambda _col=col: self.trier_treeview(self.produits_tree, _col, False))
        self.produits_tree.pack(side=LEFT, fill=BOTH, expand=YES)

        # --- Barre latérale ---
        sidebar = ttk.Frame(table_frame)
        sidebar.pack(side=LEFT, fill=Y, padx=10)
        delete_button = ttk.Button(sidebar, text="❌ Supprimer", command=self.supprimer_produit_selectionne)
        delete_button.pack(pady=5)

        # Lier le double-clic
        self.produits_tree.bind("<Double-1>", self.ouvrir_fenetre_edition_produit)

        # Logique interne
        self._recette_actuelle = []
        self._ressources_map = {}
        self.rafraichir_combobox_ressources()
        self.rafraichir_liste_produits()

        # Connecter les boutons
        form_frame.children['!button2'].config(command=self.enregistrer_nouveau_produit) # Bouton "Enregistrer"
        recette_frame.children['!button'].config(command=self.ajouter_item_recette) # Bouton "Ajouter à la recette"

    def rafraichir_combobox_ressources(self):
        ressources = lister_ressources()
        self._ressources_map = {r.nom: r.id for r in ressources}
        ressource_names = list(self._ressources_map.keys())
        self.recette_ressource_combo['values'] = ressource_names
        self.achat_ressource_combo['values'] = ressource_names

    def ajouter_item_recette(self):
        nom_ressource = self.recette_ressource_combo.get()
        quantite_str = self.recette_quantite_entry.get()

        if not nom_ressource or not quantite_str:
            Messagebox.show_warning("Veuillez sélectionner une ressource et entrer une quantité.", "Info manquante")
            return

        try:
            quantite = float(quantite_str)
            ressource_id = self._ressources_map[nom_ressource]

            # Ajouter à la liste interne
            self._recette_actuelle.append(RecetteItem(ressource_id=ressource_id, quantite=quantite))

            # Mettre à jour l'affichage de la recette
            self.recette_listbox.insert("", END, values=(nom_ressource, quantite))

            # Vider les champs
            self.recette_quantite_entry.delete(0, END)
            self.recette_ressource_combo.set('')

        except (ValueError, KeyError):
            Messagebox.show_error("Données de recette invalides.", "Erreur")

    def enregistrer_nouveau_produit(self):
        try:
            # Récupérer les données du formulaire
            nom = self.nom_produit_entry.get()
            prix = float(self.prix_produit_entry.get())
            categorie_str = self.categorie_produit_combo.get()
            temps_machine = float(self.temps_machine_entry.get() or 0)
            temps_main_oeuvre = float(self.temps_main_oeuvre_entry.get() or 0)

            if not nom or not prix or not categorie_str:
                Messagebox.show_error("Nom, prix et catégorie sont obligatoires.", "Erreur")
                return

            categorie = CategorieFiscale(categorie_str)

            nouveau_produit = Produit(
                id=0, nom=nom, prix_de_vente=prix, categorie_fiscale=categorie,
                recette=self._recette_actuelle,
                temps_machine_minutes=temps_machine,
                temps_main_oeuvre_minutes=temps_main_oeuvre
            )

            ajouter_produit(nouveau_produit)
            Messagebox.show_info(f"Produit '{nom}' ajouté!", "Succès")

            # Réinitialiser le formulaire
            self.nom_produit_entry.delete(0, END)
            self.prix_produit_entry.delete(0, END)
            self.categorie_produit_combo.set('')
            self.temps_machine_entry.delete(0, END)
            self.temps_main_oeuvre_entry.delete(0, END)
            self.recette_listbox.delete(*self.recette_listbox.get_children())
            self._recette_actuelle = []

            # Mettre à jour la liste
            self.rafraichir_liste_produits()

        except Exception as e:
            Messagebox.show_error(f"Erreur lors de l'enregistrement: {e}", "Erreur")

    def rafraichir_liste_produits(self):
        for item in self.produits_tree.get_children():
            self.produits_tree.delete(item)

        produits = lister_produits()
        for p in produits:
            self.produits_tree.insert("", END, values=(p.id, p.nom, f"{p.prix_de_vente:.2f} €", p.categorie_fiscale.value))

    def supprimer_produit_selectionne(self):
        selection = self.produits_tree.selection()
        if not selection:
            Messagebox.show_warning("Aucune sélection", "Veuillez sélectionner un produit à supprimer.")
            return

        item = self.produits_tree.item(selection[0])
        produit_id = item['values'][0]
        nom_produit = item['values'][1]

        if Messagebox.ask_yes_no("Confirmer la suppression", f"Êtes-vous sûr de vouloir supprimer '{nom_produit}' ?"):
            supprimer_produit(produit_id)
            self.rafraichir_liste_produits()
            Messagebox.showinfo("Succès", "Le produit a été supprimé.")

    def ouvrir_fenetre_edition_produit(self, event):
        selection = self.produits_tree.selection()
        if not selection:
            return

        item = self.produits_tree.item(selection[0])
        produit_id = item['values'][0]

        produit_a_editer = next((p for p in lister_produits() if p.id == produit_id), None)
        if not produit_a_editer:
            return

        win = ttk.Toplevel(self, title="Éditer le produit")
        form_frame = ttk.Frame(win, padding=20)
        form_frame.pack(expand=YES, fill=BOTH)

        fields = ["nom", "prix_de_vente", "temps_machine_minutes", "temps_main_oeuvre_minutes"]
        entries = {}
        for i, field in enumerate(fields):
            ttk.Label(form_frame, text=f"{field.replace('_', ' ').capitalize()}:").grid(row=i, column=0, sticky=W, pady=5)
            entry = ttk.Entry(form_frame)
            entry.insert(0, getattr(produit_a_editer, field))
            entry.grid(row=i, column=1, sticky=EW, pady=5)
            entries[field] = entry

        # Cas spécial pour la catégorie (Combobox)
        ttk.Label(form_frame, text="Catégorie Fiscale:").grid(row=len(fields), column=0, sticky=W, pady=5)
        combo = ttk.Combobox(form_frame, values=["Vente de marchandises", "Prestation de services"])
        combo.set(produit_a_editer.categorie_fiscale.value)
        combo.grid(row=len(fields), column=1, sticky=EW, pady=5)

        # --- Section Recette ---
        recette_frame = ttk.Labelframe(form_frame, text="Recette", padding=10)
        recette_frame.grid(row=len(fields) + 1, column=0, columnspan=2, pady=10, sticky=EW)

        # --- Contrôles pour ajouter un item ---
        add_item_frame = ttk.Frame(recette_frame)
        add_item_frame.pack(fill=X)
        recette_ressource_combo = ttk.Combobox(add_item_frame, values=list(self._ressources_map.keys()))
        recette_ressource_combo.pack(side=LEFT, expand=YES, fill=X, padx=2)
        recette_quantite_entry = ttk.Entry(add_item_frame, width=8)
        recette_quantite_entry.pack(side=LEFT, padx=2)

        # --- Tableau de la recette actuelle ---
        recette_tree = ttk.Treeview(recette_frame, columns=("id", "nom", "qte"), show="headings", height=5)
        recette_tree.heading("id", text="ID")
        recette_tree.heading("nom", text="Ressource")
        recette_tree.heading("qte", text="Quantité")
        recette_tree.column("id", width=0, stretch=NO) # Cacher l'ID
        recette_tree.pack(fill=BOTH, expand=YES, pady=5)

        # Pré-remplir la recette
        recette_actuelle_editable = list(produit_a_editer.recette)
        ressources_by_id = {v: k for k, v in self._ressources_map.items()} # Inverser la map pour trouver les noms
        for item in recette_actuelle_editable:
            nom_res = ressources_by_id.get(item.ressource_id, "Inconnue")
            recette_tree.insert("", END, values=(item.ressource_id, nom_res, item.quantite))

        def ajouter():
            nom_res = recette_ressource_combo.get()
            qte = float(recette_quantite_entry.get())
            res_id = self._ressources_map[nom_res]
            recette_actuelle_editable.append(RecetteItem(ressource_id=res_id, quantite=qte))
            recette_tree.insert("", END, values=(res_id, nom_res, qte))
            recette_quantite_entry.delete(0, END)
            recette_ressource_combo.set('')

        def supprimer():
            selection = recette_tree.selection()
            if not selection: return
            selected_item = recette_tree.item(selection[0])
            res_id_to_remove = selected_item['values'][0]
            # Supprimer de la liste interne et de l'affichage
            recette_actuelle_editable[:] = [item for item in recette_actuelle_editable if item.ressource_id != res_id_to_remove]
            recette_tree.delete(selection[0])

        # --- Boutons d'action pour la recette ---
        btn_frame = ttk.Frame(recette_frame)
        btn_frame.pack(fill=X)
        ttk.Button(btn_frame, text="➕", command=ajouter).pack(side=LEFT, padx=2)
        ttk.Button(btn_frame, text="❌", command=supprimer).pack(side=LEFT, padx=2)

        def sauvegarder():
            try:
                for field, entry in entries.items():
                    setattr(produit_a_editer, field, type(getattr(produit_a_editer, field))(entry.get()))
                produit_a_editer.categorie_fiscale = CategorieFiscale(combo.get())
                produit_a_editer.recette = recette_actuelle_editable

                mettre_a_jour_produit(produit_a_editer)
                self.rafraichir_liste_produits()
                win.destroy()
                Messagebox.showinfo("Succès", "Produit mis à jour.")
            except Exception as e:
                Messagebox.showerror("Erreur", f"Impossible de sauvegarder: {e}", parent=win)

        save_button = ttk.Button(form_frame, text="💾 Enregistrer", command=sauvegarder)
        save_button.grid(row=len(fields) + 1, column=0, columnspan=2, pady=20)

    def exporter_rapport_csv(self):
        date_debut = self.date_debut_entry.entry.get()
        date_fin = self.date_fin_entry.entry.get()
        rapport = generer_rapport_activite(date_debut, date_fin, self.config)

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Fichiers CSV", "*.csv"), ("Tous les fichiers", "*.*")],
            title="Enregistrer le rapport CSV"
        )

        if not filepath:
            return # L'utilisateur a annulé

        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['Metrique', 'Valeur']) # En-tête
                for key, value in rapport.items():
                    writer.writerow([key.replace('_', ' ').capitalize(), value])
            Messagebox.showinfo("Succès", f"Rapport exporté avec succès vers\n{filepath}")
        except Exception as e:
            Messagebox.showerror("Erreur d'exportation", f"Une erreur est survenue: {e}")

    def trier_treeview(self, tree, col, reverse):
        """Trie un Treeview par colonne."""
        # Récupérer les données de la colonne
        data = [(tree.set(item, col), item) for item in tree.get_children('')]

        # Tenter de trier numériquement si possible
        try:
            data.sort(key=lambda t: float(t[0]), reverse=reverse)
        except ValueError:
            data.sort(reverse=reverse)

        # Réorganiser les items dans le Treeview
        for index, (val, item) in enumerate(data):
            tree.move(item, '', index)

        # Inverser l'ordre pour le prochain clic
        tree.heading(col, command=lambda: self.trier_treeview(tree, col, not reverse))

    def creer_onglet_ventes(self):
        ventes_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(ventes_frame, text="📈 Ventes")
        # --- Contenu de l'onglet ---
        form_frame = ttk.Frame(ventes_frame, padding=20)
        form_frame.pack(expand=YES)

        ttk.Label(form_frame, text="Produit Vendu:", font=("-size 12")).grid(row=0, column=0, columnspan=2, pady=10, sticky=W)
        self.vente_produit_combo = ttk.Combobox(form_frame, width=40)
        self.vente_produit_combo.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Quantité vendue:").grid(row=2, column=0, padx=5, pady=5, sticky=W)
        self.vente_quantite_entry = ttk.Entry(form_frame)
        self.vente_quantite_entry.grid(row=2, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Date de vente:").grid(row=3, column=0, padx=5, pady=5, sticky=W)
        self.vente_date_entry = ttk.DateEntry(form_frame)
        self.vente_date_entry.grid(row=3, column=1, padx=5, pady=5, sticky=EW)

        save_button = ttk.Button(form_frame, text="💾 Enregistrer la Vente", command=self.enregistrer_nouvelle_vente)
        save_button.grid(row=4, column=0, columnspan=2, pady=20)

        self.rafraichir_combobox_produits()

    def rafraichir_combobox_produits(self):
        produits = lister_produits()
        self._produits_map = {p.nom: p for p in produits}
        self.vente_produit_combo['values'] = list(self._produits_map.keys())

    def enregistrer_nouvelle_vente(self):
        try:
            nom_produit = self.vente_produit_combo.get()
            quantite = int(self.vente_quantite_entry.get())
            date_vente = self.vente_date_entry.entry.get()

            if not nom_produit or quantite <= 0:
                Messagebox.showerror("Données invalides", "Veuillez sélectionner un produit et une quantité.")
                return

            produit_vendu = self._produits_map[nom_produit]
            prix_total = produit_vendu.prix_de_vente * quantite

            nouvelle_vente = Vente(
                id=0, produit_id=produit_vendu.id, quantite=quantite,
                date_vente=date_vente, prix_total=prix_total
            )

            ajouter_vente(nouvelle_vente)
            Messagebox.showinfo("Succès", f"Vente de {quantite}x '{nom_produit}' enregistrée!")

            self.vente_quantite_entry.delete(0, END)
            self.rafraichir_liste_ressources() # Pour mettre à jour le stock

        except Exception as e:
            Messagebox.showerror("Erreur", f"Une erreur est survenue: {e}")

    def creer_onglet_achats(self):
        achats_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(achats_frame, text="🛒 Achats")
        # --- Contenu de l'onglet ---
        form_frame = ttk.Frame(achats_frame, padding=20)
        form_frame.pack(expand=YES)

        ttk.Label(form_frame, text="Ressource Achetée:", font=("-size 12")).grid(row=0, column=0, columnspan=2, pady=10, sticky=W)
        self.achat_ressource_combo = ttk.Combobox(form_frame, width=40)
        self.achat_ressource_combo.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Quantité (nombre de lots):").grid(row=2, column=0, padx=5, pady=5, sticky=W)
        self.achat_quantite_entry = ttk.Entry(form_frame)
        self.achat_quantite_entry.grid(row=2, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Coût Total (€):").grid(row=3, column=0, padx=5, pady=5, sticky=W)
        self.achat_cout_entry = ttk.Entry(form_frame)
        self.achat_cout_entry.grid(row=3, column=1, padx=5, pady=5, sticky=EW)

        ttk.Label(form_frame, text="Date d'achat:").grid(row=4, column=0, padx=5, pady=5, sticky=W)
        self.achat_date_entry = ttk.DateEntry(form_frame)
        self.achat_date_entry.grid(row=4, column=1, padx=5, pady=5, sticky=EW)

        save_button = ttk.Button(form_frame, text="💾 Enregistrer l'Achat", command=self.enregistrer_nouvel_achat)
        save_button.grid(row=5, column=0, columnspan=2, pady=20)

        # Charger les ressources dans le combobox
        self.rafraichir_combobox_ressources() # On réutilise la même méthode que pour les produits

    def enregistrer_nouvel_achat(self):
        try:
            nom_ressource = self.achat_ressource_combo.get()
            quantite = int(self.achat_quantite_entry.get())
            cout_total = float(self.achat_cout_entry.get())
            date_achat = self.achat_date_entry.entry.get()

            if not nom_ressource or quantite <= 0 or cout_total <= 0:
                Messagebox.showerror("Données invalides", "Veuillez remplir tous les champs correctement.")
                return

            ressource_id = self._ressources_map[nom_ressource]

            nouvel_achat = Achat(
                id=0, ressource_id=ressource_id, quantite=quantite,
                date_achat=date_achat, cout_total=cout_total
            )

            ajouter_achat(nouvel_achat)
            Messagebox.showinfo("Succès", "Achat enregistré avec succès!")

            # Vider le formulaire
            self.achat_quantite_entry.delete(0, END)
            self.achat_cout_entry.delete(0, END)

            # Mettre à jour les stocks visibles dans l'onglet Ressources
            self.rafraichir_liste_ressources()

        except Exception as e:
            Messagebox.showerror("Erreur", f"Une erreur est survenue: {e}")

    def creer_onglet_parametres(self):
        params_frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(params_frame, text="⚙️ Paramètres")

        # Configurer le style pour le stock faible
        self.ressources_tree.tag_configure('stock_faible', background='lightcoral')

        # --- Création dynamique des champs ---
        self.params_entries = {}
        for i, (key, value) in enumerate(self.config.__dict__.items()):
            ttk.Label(params_frame, text=f"{key.replace('_', ' ').capitalize()}:").grid(row=i, column=0, sticky=W, padx=5, pady=5)
            if isinstance(value, bool):
                var = ttk.BooleanVar(value=value)
                entry = ttk.Checkbutton(params_frame, variable=var, text="Activer")
                self.params_entries[key] = var
            else:
                var = ttk.StringVar(value=str(value))
                entry = ttk.Entry(params_frame, textvariable=var)
                self.params_entries[key] = var
            entry.grid(row=i, column=1, sticky=EW, padx=5, pady=5)

        save_button = ttk.Button(params_frame, text="💾 Enregistrer les Paramètres", command=self.sauvegarder_parametres)
        save_button.grid(row=len(self.params_entries), column=0, columnspan=2, pady=20)

    def sauvegarder_parametres(self):
        try:
            for key, var in self.params_entries.items():
                new_value = var.get()
                # On essaie de convertir en float si possible, sinon on garde la valeur
                try:
                    setattr(self.config, key, float(new_value))
                except (ValueError, TypeError):
                    setattr(self.config, key, new_value)

            sauvegarder_config(self.config)
            Messagebox.showinfo("Succès", "Paramètres sauvegardés. L'application utilisera les nouvelles valeurs.")
        except Exception as e:
            Messagebox.showerror("Erreur", f"Impossible de sauvegarder les paramètres: {e}")

    def on_closing(self):
        """Appelé à la fermeture de l'application."""
        if self.config.activer_sauvegardes_auto:
            backup_dir = "backups"
            if not os.path.exists(backup_dir):
                os.makedirs(backup_dir)

            db_path = "gestion_entreprise.db"
            if os.path.exists(db_path):
                backup_path = os.path.join(backup_dir, f"backup_{date.today().isoformat()}.db")
                shutil.copy(db_path, backup_path)
                print(f"Sauvegarde effectuée vers {backup_path}")

        self.destroy()

if __name__ == "__main__":
    initialiser_db() # S'assurer que la db est prête
    app = App()
    app.mainloop()
