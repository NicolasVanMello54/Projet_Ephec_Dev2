from tkinter import filedialog, messagebox
import customtkinter as ctk
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.security.gestion_auth import GestionAuth
from interface import style
from interface.connexion import Connexion
from interface.joueurs import Joueurs
from interface.ajout_joueur import AjoutJoueur
from interface.poules import Poules
from interface.matchs import Matchs
from interface.classement import Classement
from interface.phase_finale import PhaseFinale

ONGLET_JOUEURS = "1. Joueurs"
ONGLET_AJOUT = "+ Joueur"
ONGLET_POULES = "2. Poules"
ONGLET_MATCHS = "3. Matchs & Scores"
ONGLET_CLASSEMENT = "4. Classement"
ONGLET_PHASE_FINALE = "5. Phase Finale"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class InterfaceTournoi(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("TTC Les Raquettes du Bois - Gestion de Tournoi")
        self.geometry("1100x700")
        self.minsize(850, 600)

        self.fichier_joueurs = "data/joueurs.xlsx"
        self.fichier_sauvegarde = "data/tournoi.json"
        self.auth = GestionAuth()
        self.utilisateur = None
        self.tournoi = Tournoi.charger(self.fichier_sauvegarde)
        self.nom_tableau_actif = self.tournoi.noms_tableaux[0]
        self.tirages_manuels = {}

        self.creer_ecran_connexion()

    def creer_ecran_connexion(self):
        self._vider_fenetre()
        self.connexion = Connexion(self)
        self.connexion.pack(fill="both", expand=True)

    def sauvegarder_donnees(self):
        # Ecrit l'etat actuel du tournoi dans data/tournoi.json
        self.tournoi.sauvegarder(self.fichier_sauvegarde)

    def _vider_fenetre(self):
        for widget in self.winfo_children():
            widget.destroy()

    def tableau_actif(self):
        return self.tournoi.recup_tableau(self.nom_tableau_actif)

    def tirages_du_tableau_actif(self):
        return self.tirages_manuels.get(self.nom_tableau_actif, {})

    def se_deconnecter(self):
        self.utilisateur = None
        self.tournoi.definir_utilisateur(None)
        self.creer_ecran_connexion()

    def creer_interface(self):
        self._vider_fenetre()
        self.creer_entete()
        self.onglets = ctk.CTkTabview(self, command=self.actualiser_onglet)
        self.onglets.pack(padx=20, pady=(0, 12), fill="both", expand=True)

        self.joueurs = Joueurs(self.onglets.add(ONGLET_JOUEURS), self)
        self.ajout = AjoutJoueur(self.onglets.add(ONGLET_AJOUT), self)
        self.poules = Poules(self.onglets.add(ONGLET_POULES), self)
        self.matchs = Matchs(self.onglets.add(ONGLET_MATCHS), self)
        self.classement = Classement(self.onglets.add(ONGLET_CLASSEMENT), self)
        self.phase_finale = PhaseFinale(self.onglets.add(ONGLET_PHASE_FINALE), self)

        self.joueurs.pack(fill="both", expand=True)
        self.ajout.pack(fill="both", expand=True)
        self.poules.pack(fill="both", expand=True)
        self.matchs.pack(fill="both", expand=True)
        self.classement.pack(fill="both", expand=True)
        self.phase_finale.pack(fill="both", expand=True)

        self.rafraichir_vues()

    def creer_entete(self):
        barre_haut = ctk.CTkFrame(self, fg_color="transparent")
        barre_haut.pack(fill="x", padx=20, pady=(15, 8))

        ctk.CTkLabel(
            barre_haut,
            text="TTC Les Raquettes du Bois",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(side="left")

        ctk.CTkButton(barre_haut, text="Déconnexion", fg_color=style.SECONDAIRE, width=110, command=self.se_deconnecter).pack(side="right", padx=(8, 0))
        ctk.CTkButton(barre_haut, text="Exporter en Excel...", fg_color=style.EXPORT, command=self.exporter_excel).pack(side="right")

        ctk.CTkLabel(
            barre_haut,
            text=f"Profil : {self.utilisateur}",
            font=ctk.CTkFont(size=13)
        ).pack(side="right", padx=15)

        barre_tableau = ctk.CTkFrame(self)
        barre_tableau.pack(fill="x", padx=20, pady=(0, 8))

        ctk.CTkLabel(
            barre_tableau,
            text="Tableau :",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=(12, 8), pady=8)

        self.selecteur_tableau = ctk.CTkSegmentedButton(
            barre_tableau,
            values=self.tournoi.noms_tableaux,
            command=self.changer_tableau
        )
        self.selecteur_tableau.set(self.nom_tableau_actif)
        self.selecteur_tableau.pack(side="left", padx=5, pady=8)

        self.label_info_tableau = ctk.CTkLabel(barre_tableau, text="", text_color="gray75")
        self.label_info_tableau.pack(side="right", padx=12, pady=8)

    def changer_tableau(self, nom_tableau):
        self.nom_tableau_actif = nom_tableau
        self.rafraichir_vues()

    def rafraichir_vues(self):
        tableau = self.tableau_actif()
        inscrits = tableau.recup_joueurs_inscrits()
        total_tournoi = len(self.tournoi.recup_tous_les_joueurs())

        self.label_info_tableau.configure(
            text=f"{len(inscrits)} inscrit(s) dans {tableau.nom}  |  {total_tournoi} joueur(s) au total"
        )
        self.actualiser_onglet()

    def actualiser_onglet(self):
        onglet = self.onglets.get()
        if onglet == ONGLET_JOUEURS:
            self.joueurs.actualiser()
        elif onglet == ONGLET_AJOUT:
            self.ajout.actualiser()
        elif onglet == ONGLET_POULES:
            self.poules.actualiser()
        elif onglet == ONGLET_MATCHS:
            self.matchs.actualiser()
        elif onglet == ONGLET_CLASSEMENT:
            self.classement.actualiser()
        elif onglet == ONGLET_PHASE_FINALE:
            self.phase_finale.actualiser()

    def exporter_excel(self):
        matchs = self.tournoi.recup_tous_les_matchs(inclure_phase_finale=True)
        if len(matchs) == 0:
            messagebox.showerror("Erreur", "Générez les poules et enregistrez d'abord les scores.")
            return

        destination = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Fichier Excel", "*.xlsx")],
            initialfile="export_tournoi.xlsx"
        )
        if destination != "":
            GestionExcel.enregistrer_excel(matchs, destination)
            messagebox.showinfo("Export réussi", "Fichier sauvegardé sous :\n" + destination)


if __name__ == "__main__":
    app = InterfaceTournoi()
    app.mainloop()
