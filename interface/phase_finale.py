import customtkinter as ctk
from interface import style
from tkinter import messagebox
from libs.exceptions import PermissionRefuseeError
from interface.cartes import CarteMatchFinale


class PhaseFinale(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.cartes = []
        self.brouillons = {}
        self.vues = {}
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        est_orga = self.app.utilisateur.est_organisateur()
        self.barre_actions = ctk.CTkFrame(self)
        self.btn_phase_finale = ctk.CTkButton(
            self.barre_actions,
            text="Générer la phase finale",
            command=self.generer_phase_finale
        )
        if not est_orga:
            self.btn_phase_finale.configure(state="disabled")
        self.aide = ctk.CTkLabel(self.barre_actions, text="Réservé à l'organisateur", text_color="gray70")
        self.label_champion = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=style.CHAMPION
        )
        self.zone_phase_finale = ctk.CTkScrollableFrame(self)

        self.btn_feuilles = ctk.CTkButton(self.barre_actions, text="Feuilles de match",
                                          command=lambda: self.app.matchs.imprimer_feuilles_match(True))

    def appeler(self, carte):
        self.app.matchs.appeler(carte)

    def assigner_table_match(self, carte):
        self.app.matchs.assigner_table_match(carte)

    def declarer_forfait_match(self, carte, joueur_absent):
        self.app.matchs.declarer_forfait_match(carte, joueur_absent)
        self.actualiser()

    def placer_widgets(self):
        self.btn_feuilles.pack(side="right", padx=8)
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.btn_phase_finale.pack(side="left", padx=style.MARGE, pady=style.MARGE)
        if not self.app.utilisateur.est_organisateur():
            self.aide.pack(side="left", padx=8)
        self.label_champion.pack(pady=(5, 0))
        self.zone_phase_finale.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def generer_phase_finale(self):
        try:
            if not messagebox.askyesno("Phase finale", "Générer le tableau et figer les scores des poules ?"):
                return
            self.app.tournoi.generer_phase_finale(self.app.nom_tableau_actif, self.app.tirages_du_tableau_actif())
            if not self.app.sauvegarder_donnees():
                return
            self.actualiser()
            messagebox.showinfo("Succès", f"La phase finale du tableau {self.app.nom_tableau_actif} a été générée !")
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def actualiser(self):
        """Chaque tableau garde son arbre : seules les cases qui ont changé sont redessinées."""
        tableau = self.app.tableau_actif()
        phase = tableau.phase_finale
        vue = self.vues.get(tableau.nom)
        if vue is None or vue["phase"] is not phase:
            if vue is not None:
                vue["cadre"].destroy()
            vue = self.construire(phase)
            self.vues[tableau.nom] = vue
        else:
            self.mettre_a_jour(vue)
        for autre in self.vues.values():
            autre["cadre"].pack_forget()
        vue["cadre"].pack(fill="both", expand=True)

        champion = phase.get_vainqueur_tournoi() if phase is not None else None
        texte = f"Vainqueur ({tableau.nom}) : {champion.nom_complet}" if champion is not None else ""
        self.label_champion.configure(text=texte)
        self.cartes = [case["carte"] for tour in vue["cases"] for case in tour if case["carte"] is not None]

    def construire(self, phase):
        cadre = ctk.CTkFrame(self.zone_phase_finale, fg_color="transparent")
        vue = {"phase": phase, "cadre": cadre, "cases": []}
        if phase is None:
            ctk.CTkLabel(cadre, text=f"Terminez les matchs de poule de {self.app.nom_tableau_actif} "
                                     "puis générez sa phase finale.", text_color="gray60").pack(pady=20)
            return vue
        for index_tour, tour in enumerate(phase.tours):
            ctk.CTkLabel(cadre, text=phase.noms_tours[index_tour],
                         font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=10, pady=(15, 5))
            ligne = []
            for index_match, case in enumerate(tour):
                emplacement = {"cadre": ctk.CTkFrame(cadre, fg_color="transparent"), "cle": None, "carte": None}
                emplacement["cadre"].pack(fill="x", pady=5, padx=10)
                self.remplir(emplacement, case, index_tour, index_match)
                ligne.append(emplacement)
            vue["cases"].append(ligne)
        return vue

    @staticmethod
    def cle(case):
        if case.est_bye:
            return "bye", case.joueur1.nom_complet
        if case.match is None:
            return "attente", str(case)
        return "match", case.match

    def remplir(self, emplacement, case, index_tour, index_match):
        for widget in emplacement["cadre"].winfo_children():
            widget.destroy()
        emplacement["carte"] = None
        emplacement["cle"] = self.cle(case)
        if case.est_bye:
            ctk.CTkLabel(emplacement["cadre"], text=case.joueur1.nom_complet + " — BYE (Qualifié d'office)",
                         text_color="#4ea8de").pack(fill="x")
        elif case.match is None:
            ctk.CTkLabel(emplacement["cadre"], text=str(case), text_color="gray60").pack(fill="x")
        else:
            emplacement["carte"] = CarteMatchFinale(emplacement["cadre"], self, case.match, index_tour, index_match)
            emplacement["carte"].pack(fill="x")

    def mettre_a_jour(self, vue):
        if vue["phase"] is None:
            return
        for index_tour, tour in enumerate(vue["phase"].tours):
            for index_match, case in enumerate(tour):
                emplacement = vue["cases"][index_tour][index_match]
                if emplacement["cle"] != self.cle(case):
                    self.remplir(emplacement, case, index_tour, index_match)
                elif emplacement["carte"] is not None:
                    emplacement["carte"].rafraichir()

    def sauvegarder_un_match(self, carte):
        try:
            sets_saisis = carte.lire_sets()
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            self.app.tableau_actif().phase_finale.enregistrer_score(
                carte.index_tour, carte.index_match, sets_saisis, self.app.utilisateur
            )
            self.app.matchs.liberer_tables([carte])
            self.app.sauvegarder_donnees()
            carte.actualiser()
            self.actualiser()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))
