import customtkinter as ctk
from interface import style
from tkinter import messagebox
from libs.exceptions import PermissionRefuseeError


class Classement(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        est_orga = self.app.utilisateur.est_organisateur()
        self.barre_actions = ctk.CTkFrame(self)
        self.btn_actualiser = ctk.CTkButton(self.barre_actions, text="Actualiser le classement", command=self.actualiser)
        self.btn_tirage = ctk.CTkButton(self.barre_actions, text="Tirage au sort manuel...", fg_color=style.TIRAGE, command=self.ouvrir_fenetre_tirage)
        if not est_orga:
            self.btn_tirage.configure(state="disabled")
        self.zone_classement = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.cartes = []
        self.zone_classement.bind("<Configure>", self.placer_cartes)

    def placer_widgets(self):
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.btn_actualiser.pack(side="left", padx=style.MARGE, pady=style.MARGE)
        self.btn_tirage.pack(side="left", padx=8, pady=10)
        self.zone_classement.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def actualiser(self):
        for widget in self.zone_classement.winfo_children():
            widget.destroy()
        self.cartes = []
        tableau = self.app.tableau_actif()
        tirages = self.app.tirages_du_tableau_actif()
        if not tableau.poules:
            texte = f"Aucune poule générée pour {tableau.nom}."
            ctk.CTkLabel(self.zone_classement, text=texte).grid(row=0, column=0, columnspan=3, pady=20)
            return

        for poule in tableau.poules:
            lignes, notes = poule.lignes_classement(tirages.get(poule.nom, {}))
            self.creer_carte(poule.nom, lignes, notes)
        self.placer_cartes()

    def placer_cartes(self, event=None):
        if not self.cartes:
            return
        # Jusqu'à trois poules par rangée, selon la largeur disponible.
        largeur = self.zone_classement.winfo_width()
        largeur_carte = max(carte.winfo_reqwidth() for carte in self.cartes) + 16
        colonnes = max(1, min(style.COLONNES, largeur // largeur_carte))
        for i in range(style.COLONNES):
            self.zone_classement.grid_columnconfigure(i, weight=1 if i < colonnes else 0, uniform="poules" if i < colonnes else "")
        for i, carte in enumerate(self.cartes):
            carte.grid(row=i // colonnes, column=i % colonnes, padx=6, pady=6, sticky="new")

    def creer_carte(self, titre, lignes, notes):
        carte = ctk.CTkFrame(self.zone_classement, fg_color=style.COULEUR_CARTE, corner_radius=10)
        self.cartes.append(carte)
        carte.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(carte, text=titre, font=("Segoe UI", 15, "bold"), anchor="w").grid(
            row=0, column=0, columnspan=4, sticky="ew", padx=12, pady=6)

        for colonne, nom in enumerate(["Rang", "Joueur", "Victoires", "Statut"]):
            ctk.CTkLabel(carte, text=nom, text_color="#b2c7dc", fg_color="#293746",
                         anchor="w" if colonne == 1 else "center").grid(row=1, column=colonne, sticky="ew")

        for rang, nom, victoires, statut in lignes:
            fond = "#262b31" if rang % 2 == 1 else "#30353b"
            couleur = style.CHAMPION if statut == "Qualifié" else style.ERREUR
            for colonne, valeur in enumerate([rang, nom, victoires, statut or "—"]):
                texte = couleur if colonne == 3 and statut else "gray90"
                cellule = ctk.CTkLabel(carte, text=valeur, text_color=texte, fg_color=fond,
                                       anchor="w" if colonne == 1 else "center", height=34,
                                       width=[44, 124, 66, 75][colonne], wraplength=124)
                cellule.grid(row=rang + 1, column=colonne, sticky="nsew")

        if notes:
            ctk.CTkLabel(carte, text="\n".join(notes), text_color="#ffc073", wraplength=280,
                         justify="left").grid(columnspan=4, sticky="w", padx=10, pady=6)

    def ouvrir_fenetre_tirage(self):
        tableau = self.app.tableau_actif()
        tirages_tab = self.app.tirages_du_tableau_actif()
        egalites_trouvees = []

        for poule in tableau.poules:
            tirages_poule = tirages_tab.get(poule.nom, {})
            for groupe in poule.recup_egalites_persistantes(tirages_poule, self.app.utilisateur):
                egalites_trouvees.append((poule, groupe))

        if len(egalites_trouvees) == 0:
            messagebox.showinfo("Tirage au sort", f"Aucune égalité parfaite à départager dans {tableau.nom}.")
            return

        poule, groupe = egalites_trouvees[0]
        fenetre = ctk.CTkToplevel(self)
        fenetre.title(f"Tirage manuel - {poule.nom}")
        fenetre.geometry("460x260")
        fenetre.grab_set()

        info = "\n".join(f"- {j.nom_complet} (licence : {j.numero_de_licence})" for j in groupe)
        ctk.CTkLabel(fenetre, text=f"Égalité parfaite dans {poule.nom} :\n{info}", justify="left").pack(pady=15, padx=15)
        ctk.CTkLabel(fenetre, text="Entrez les licences dans l'ordre du tirage (séparées par des virgules) :").pack(padx=15)

        champ = ctk.CTkEntry(fenetre, width=360)
        champ.insert(0, ", ".join(str(j.numero_de_licence) for j in groupe))
        champ.pack(pady=10)

        def valider_tirage():
            ordre = [x.strip() for x in champ.get().split(",") if x.strip()]
            cle = tuple(sorted(str(j.numero_de_licence) for j in groupe))
            if self.app.nom_tableau_actif not in self.app.tirages_manuels:
                self.app.tirages_manuels[self.app.nom_tableau_actif] = {}
            if poule.nom not in self.app.tirages_manuels[self.app.nom_tableau_actif]:
                self.app.tirages_manuels[self.app.nom_tableau_actif][poule.nom] = {}
            self.app.tirages_manuels[self.app.nom_tableau_actif][poule.nom][cle] = ordre
            try:
                poule.recup_classement(self.app.tirages_manuels[self.app.nom_tableau_actif][poule.nom], self.app.utilisateur)
                self.app.sauvegarder_donnees()
                self.actualiser()
                fenetre.destroy()
            except (PermissionRefuseeError, ValueError) as erreur:
                del self.app.tirages_manuels[self.app.nom_tableau_actif][poule.nom][cle]
                messagebox.showerror("Erreur", str(erreur))

        ctk.CTkButton(fenetre, text="Valider le tirage", command=valider_tirage).pack(pady=10)
