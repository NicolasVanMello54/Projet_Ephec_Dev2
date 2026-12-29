import customtkinter as ctk
from interface import style
from tkinter import messagebox
from libs.exceptions import PermissionRefuseeError
from interface.cartes import CarteMatch


class PhaseFinale(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.cartes = []
        self.brouillons = {}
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

    def placer_widgets(self):
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.btn_phase_finale.pack(side="left", padx=style.MARGE, pady=style.MARGE)
        if not self.app.utilisateur.est_organisateur():
            self.aide.pack(side="left", padx=8)
        self.label_champion.pack(pady=(5, 0))
        self.zone_phase_finale.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def generer_phase_finale(self):
        try:
            self.app.tournoi.generer_phase_finale(self.app.nom_tableau_actif, self.app.tirages_du_tableau_actif())
            self.app.sauvegarder_donnees()
            self.actualiser()
            messagebox.showinfo("Succès", f"La phase finale du tableau {self.app.nom_tableau_actif} a été générée !")
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def actualiser(self):
        for carte in self.cartes:
            carte.garder_saisie()
        self.cartes.clear()
        phase = self.app.tableau_actif().phase_finale
        self.label_champion.configure(text="")
        for widget in self.zone_phase_finale.winfo_children():
            widget.destroy()

        if phase is None:
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=f"Terminez les matchs de poule de {self.app.nom_tableau_actif} puis générez sa phase finale.",
                text_color="gray60"
            ).pack(pady=20)
            return


        champion = phase.get_vainqueur_tournoi()
        if champion is not None:
            self.label_champion.configure(text=f"Vainqueur ({self.app.nom_tableau_actif}) : {champion.nom_complet}")

        for index_tour, tour in enumerate(phase.tours):
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=phase.noms_tours[index_tour],
                font=ctk.CTkFont(size=16, weight="bold")
            ).pack(anchor="w", padx=10, pady=(15, 5))


            for index_match, case in enumerate(tour):
                if case.est_bye:
                    texte = case.joueur1.nom_complet + " — BYE (Qualifié d'office)"
                    carte = ctk.CTkLabel(self.zone_phase_finale, text=texte, text_color="#4ea8de")
                elif case.match is None:
                    carte = ctk.CTkLabel(self.zone_phase_finale, text=str(case), text_color="gray60")
                else:
                    carte = CarteMatch(self.zone_phase_finale, self, case.match, avec_table=False)
                    carte.index_tour = index_tour
                    carte.index_match = index_match
                    self.cartes.append(carte)
                carte.pack(fill="x", pady=5, padx=10)

    def sauvegarder_un_match(self, carte):
        try:
            sets_saisis = carte.lire_sets()
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            self.app.tableau_actif().phase_finale.enregistrer_score(
                carte.index_tour, carte.index_match, sets_saisis, self.app.utilisateur
            )
            self.app.sauvegarder_donnees()
            carte.actualiser()
            self.actualiser()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))
