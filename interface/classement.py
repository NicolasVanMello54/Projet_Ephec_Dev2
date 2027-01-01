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
        self.zone_classement = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=13))

    def placer_widgets(self):
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.btn_actualiser.pack(side="left", padx=style.MARGE, pady=style.MARGE)
        self.btn_tirage.pack(side="left", padx=8, pady=10)
        self.zone_classement.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def actualiser(self):
        resultat = self.app.tournoi.determiner_classement_complet(
            self.app.tirages_du_tableau_actif(),
            nom_tableau=self.app.nom_tableau_actif
        )
        self.zone_classement.delete("1.0", "end")
        self.zone_classement.insert("end", resultat)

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
