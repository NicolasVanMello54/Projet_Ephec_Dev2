import customtkinter as ctk
from interface import style
from tkinter import messagebox
from libs.exceptions import PermissionRefuseeError
from interface.cartes import CartePoule


class Poules(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.vues = {}
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        est_orga = self.app.utilisateur.est_organisateur()
        self.barre_actions = ctk.CTkFrame(self)
        self.label_taille = ctk.CTkLabel(self.barre_actions, text="Joueurs par poule :")
        self.champ_taille = ctk.CTkEntry(self.barre_actions, width=50)
        self.champ_taille.insert(0, "3")
        self.btn_poules = ctk.CTkButton(self.barre_actions, text="Générer les poules", command=self.generer_poules)
        if not est_orga:
            self.btn_poules.configure(state="disabled")
        self.btn_tous = ctk.CTkButton(self.barre_actions, text="Générer tous les tableaux", fg_color=style.SECONDAIRE, command=self.generer_toutes_les_poules)
        if not est_orga:
            self.btn_tous.configure(state="disabled")
        self.aide = ctk.CTkLabel(self, text_color="gray70", text="Clic droit sur un joueur pour le déplacer ou déclarer un abandon." if est_orga else "Gestion réservée à l'organisateur")
        self.zone_poules = ctk.CTkScrollableFrame(self)

    def placer_widgets(self):
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.label_taille.pack(side="left", padx=style.MARGE, pady=style.MARGE)
        self.champ_taille.pack(side="left", padx=5, pady=10)
        self.btn_poules.pack(side="left", padx=12, pady=10)
        self.btn_tous.pack(side="left", padx=5, pady=10)
        self.aide.pack(anchor="w", padx=20)
        self.zone_poules.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def generer_poules(self):
        try:
            if len(self.app.tournoi.recup_tous_les_joueurs()) == 0:
                self.app.joueurs.charger_joueurs()

            taille = int(self.champ_taille.get())
            self.app.tournoi.generer_poules(taille, nom_tableau=self.app.nom_tableau_actif)
            self.app.tirages_manuels[self.app.nom_tableau_actif] = {}
            if not self.app.sauvegarder_donnees():
                return
            self.app.rafraichir_vues()
            messagebox.showinfo("Succès", f"Les poules du tableau {self.app.nom_tableau_actif} sont prêtes !"
                                + self._texte_non_payes([self.app.tableau_actif()]))

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def generer_toutes_les_poules(self):
        try:
            if len(self.app.tournoi.recup_tous_les_joueurs()) == 0:
                self.app.joueurs.charger_joueurs()

            taille = int(self.champ_taille.get())
            self.app.tournoi.generer_poules(taille)
            self.app.tirages_manuels = {}
            if not self.app.sauvegarder_donnees():
                return
            self.app.rafraichir_vues()
            messagebox.showinfo("Succès", "Les poules de tous les tableaux éligibles sont prêtes !"
                                + self._texte_non_payes(self.app.tournoi.tableaux))

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    @staticmethod
    def _texte_non_payes(tableaux):
        """Liste les joueurs laissés hors des poules parce qu'ils n'ont pas encore payé (EF-04)."""
        non_payes = []
        for tableau in tableaux:
            for inscription in tableau.inscriptions:
                if not inscription.est_paye():
                    non_payes.append(f"- {inscription.joueur.nom_complet} ({tableau.nom})")
        if len(non_payes) == 0:
            return ""
        texte = f"\n\n{len(non_payes)} joueur(s) non payé(s), pas placé(s) dans les poules :\n"
        texte += "\n".join(non_payes[:10])
        if len(non_payes) > 10:
            texte += f"\n... et {len(non_payes) - 10} autre(s)."
        return texte + "\nValidez leur paiement puis régénérez les poules pour les ajouter."


    def actualiser(self):
        """Chaque tableau garde ses cartes : elles ne sont recréées que si ses poules ont changé."""
        tableau = self.app.tableau_actif()
        signature = [(poule, [j.numero_de_licence for j in poule.joueurs], sorted(poule.joueurs_abandonnes))
                     for poule in tableau.poules]
        vue = self.vues.get(tableau.nom)
        if vue is None or vue["signature"] != signature:
            if vue is not None:
                vue["cadre"].destroy()
            vue = {"signature": signature, "cadre": self.construire(tableau)}
            self.vues[tableau.nom] = vue
        for autre in self.vues.values():
            autre["cadre"].pack_forget()
        vue["cadre"].pack(fill="both", expand=True)

    def construire(self, tableau):
        cadre = ctk.CTkFrame(self.zone_poules, fg_color="transparent")
        if not tableau.poules:
            ctk.CTkLabel(cadre, text=f"Aucune poule pour le tableau {tableau.nom}.").pack(pady=20)
            return cadre
        for colonne in range(style.COLONNES):
            cadre.grid_columnconfigure(colonne, weight=1, uniform="poules")
        for i, poule in enumerate(tableau.poules):
            CartePoule(cadre, self, poule).grid(row=i // style.COLONNES, column=i % style.COLONNES,
                                                padx=8, pady=8, sticky="new")
        return cadre

    def menu_deplacer(self, joueur):
        tableau = self.app.tableau_actif()
        source = tableau.recup_poule_du_joueur(joueur)
        autres = [p.nom for p in tableau.poules if p is not source]
        fenetre = ctk.CTkToplevel(self)
        fenetre.title("Gestion du joueur")
        fenetre.transient(self.app)
        fenetre.grab_set()
        ctk.CTkLabel(fenetre, text=joueur.nom_complet).pack(padx=30, pady=8)
        ctk.CTkLabel(fenetre, text="Poule actuelle : " + source.nom).pack()

        def deplacer():
            destination = choix.get()
            fenetre.destroy()
            self.deplacer_joueur(joueur, destination, partenaires.get(echange.get()))

        def abandonner():
            fenetre.destroy()
            self.declarer_abandon(source, joueur)

        if autres:
            partenaires = {}
            def afficher_echanges(nom):
                partenaires.clear()
                for autre in tableau.recup_poule(nom).joueurs:
                    partenaires[f"{autre.nom_complet} ({autre.numero_de_licence})"] = autre
                echange.configure(values=["Sans échange"] + list(partenaires))
                echange.set("Sans échange")

            choix = ctk.CTkOptionMenu(fenetre, values=autres, command=afficher_echanges)
            choix.pack(pady=8)
            echange = ctk.CTkOptionMenu(fenetre, values=["Sans échange"])
            echange.pack(pady=5)
            afficher_echanges(choix.get())
            ctk.CTkButton(fenetre, text="Déplacer", command=deplacer).pack()
        ctk.CTkButton(fenetre, text="Déclarer abandon", fg_color=style.FORFAIT,
                      command=abandonner).pack(pady=8)
        ctk.CTkButton(fenetre, text="Annuler", fg_color=style.SECONDAIRE,
                      command=fenetre.destroy).pack(pady=(0, 12))

    def declarer_abandon(self, poule, joueur):
        try:
            poule.declarer_abandon(joueur, self.app.utilisateur)
            self.app.tournoi.gestion_tables.liberer_matchs_finis()
            if not self.app.sauvegarder_donnees():
                return
            self.app.rafraichir_vues()
            messagebox.showinfo("Abandon", f"Abandon enregistré pour {joueur.nom_complet} dans {poule.nom}.")
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def deplacer_joueur(self, joueur, nom_poule_cible, partenaire=None):
        try:
            self.app.tournoi.deplacer_joueur(joueur, nom_poule_cible, partenaire=partenaire, nom_tableau=self.app.nom_tableau_actif)
            self.app.tirages_manuels[self.app.nom_tableau_actif] = {}
            self.app.sauvegarder_donnees()
            self.app.rafraichir_vues()
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))
