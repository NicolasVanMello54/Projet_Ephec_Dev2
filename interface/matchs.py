import customtkinter as ctk
from interface import style
from tkinter import messagebox
from libs.exceptions import PermissionRefuseeError, PaiementRequisError
from interface.cartes import CarteMatch
from interface.demo import scores_aleatoires


class Matchs(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.cartes = []
        self.brouillons = {}
        self.poule_affichee = {}
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        est_orga = self.app.utilisateur.est_organisateur()
        self.barre_actions = ctk.CTkFrame(self)
        self.label_poule = ctk.CTkLabel(self.barre_actions, text="Poule :")
        self.choix_poule = ctk.CTkOptionMenu(self.barre_actions, values=["-"], width=165, command=self._changer_poule_affichee)
        self.btn_enregistrer = ctk.CTkButton(self.barre_actions, text="Enregistrer cette poule", command=self.sauvegarder_scores)
        self.btn_test = ctk.CTkButton(self.barre_actions, text="Scores aléatoires (Test)", fg_color=style.SECONDAIRE, command=self.remplir_scores_test)
        if not est_orga:
            self.btn_test.configure(state="disabled")
        self.zone_matchs = ctk.CTkScrollableFrame(self)
        self.label_aucun_match = ctk.CTkLabel(self.zone_matchs, text="", text_color="gray60")

    def placer_widgets(self):
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.label_poule.pack(side="left", padx=(10, 4), pady=10)
        self.choix_poule.pack(side="left", padx=4, pady=10)
        self.btn_enregistrer.pack(side="right", padx=style.MARGE, pady=style.MARGE)
        self.btn_test.pack(side="right", padx=5, pady=10)
        self.zone_matchs.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def _changer_poule_affichee(self, nom_poule):
        self.poule_affichee[self.app.nom_tableau_actif] = nom_poule
        self.actualiser()

    def actualiser(self):

        for carte in self.cartes:
            carte.garder_saisie()
            carte.destroy()
        self.cartes.clear()
        tableau = self.app.tableau_actif()
        noms_poules = [poule.nom for poule in tableau.poules]

        if len(noms_poules) == 0:
            matchs = []
            self.choix_poule.configure(values=["-"])
            self.choix_poule.set("-")
            self.label_aucun_match.configure(text=f"Aucun match généré pour {tableau.nom}.")
            self.label_aucun_match.pack(pady=20)
        else:
            self.label_aucun_match.pack_forget()
            nom_poule = self.poule_affichee.get(tableau.nom)
            if nom_poule not in noms_poules:
                nom_poule = noms_poules[0]
                self.poule_affichee[tableau.nom] = nom_poule
            self.choix_poule.configure(values=noms_poules)
            self.choix_poule.set(nom_poule)
            matchs = tableau.recup_poule(nom_poule).matchs

        for match in matchs:
            carte = CarteMatch(self.zone_matchs, self, match)
            carte.pack(fill="x", pady=6, padx=5)
            self.cartes.append(carte)

    def declarer_forfait_match(self, carte, joueur_absent):
        try:
            carte.match.enregistrer_forfait(joueur_absent, self.app.utilisateur)
            self.app.sauvegarder_donnees()
            carte.actualiser()
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def assigner_table_match(self, carte):
        texte = carte.case_table.get().strip()
        try:
            numero = int(texte)
            self.app.tournoi.gestion_tables.attribuer_match(numero, carte.match, self.app.utilisateur)
            self.app.sauvegarder_donnees()
            messagebox.showinfo("Table assignée", f"Match placé sur la table {numero}.")
        except PaiementRequisError as erreur:
            messagebox.showwarning("Accès table bloqué", str(erreur))
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def sauvegarder_un_match(self, carte):
        match = carte.match
        try:
            sets_saisis = carte.lire_sets()
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            match.definir_score(sets_saisis, self.app.utilisateur)
            self.app.sauvegarder_donnees()
            carte.actualiser()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror(
                "Erreur",
                f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet} :\n{erreur}"
            )

    def remplir_scores_test(self):
        if len(self.cartes) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules dans l'onglet 2.")
            return

        for carte in self.cartes:
            if not carte.est_modifiable():
                continue

            carte.ecrire_sets(scores_aleatoires())

    def sauvegarder_scores(self):
        """Enregistre tous les matchs de la poule affichée."""
        if len(self.cartes) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules.")
            return

        nb_enregistres = 0
        carte_actuelle = None

        try:
            for carte in self.cartes:
                carte_actuelle = carte
                if not carte.est_modifiable():
                    continue

                sets_saisis = carte.lire_sets()
                if len(sets_saisis) == 0:
                    continue

                carte.match.definir_score(sets_saisis, self.app.utilisateur)
                carte.actualiser()
                nb_enregistres += 1

            if nb_enregistres == 0:
                messagebox.showinfo("Info", "Aucun score à enregistrer.")
                return

            self.app.sauvegarder_donnees()
            messagebox.showinfo("Succès", f"{nb_enregistres} match(s) enregistré(s) !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except ValueError as erreur:
            if nb_enregistres > 0:
                # On garde quand meme les matchs qui etaient bons avant celui qui a plante
                self.app.sauvegarder_donnees()
            match = carte_actuelle.match
            nom_match = f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet}"
            messagebox.showerror("Erreur de saisie", f"{nom_match} :\n{erreur}")
