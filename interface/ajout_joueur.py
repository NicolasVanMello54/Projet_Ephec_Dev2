from datetime import datetime
from tkinter import messagebox

import customtkinter as ctk

from libs.exceptions import PermissionRefuseeError
from libs.joueur import Joueur

AUCUN = "(aucun)"


class AjoutJoueur(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        self.cadre = ctk.CTkFrame(self)
        self.titre = ctk.CTkLabel(self.cadre, font=ctk.CTkFont(size=18, weight="bold"))
        self.champs = {}
        for nom in ["Nom", "Prénom", "Licence", "Club", "Classement", "Naissance"]:
            self.champs[nom] = ctk.CTkEntry(self.cadre, width=230)
        self.champs["Classement"].configure(placeholder_text="Ex. NC, E4, C2")
        self.champs["Naissance"].configure(placeholder_text="JJ/MM/AAAA")
        self.label_tableau_2 = ctk.CTkLabel(self.cadre, text="2e tableau (facultatif)")
        self.choix_tableau_2 = ctk.CTkOptionMenu(self.cadre, width=230, values=[AUCUN] + self.app.tournoi.noms_tableaux)
        self.aide = ctk.CTkLabel(self.cadre, text="Le paiement se valide dans l’onglet Joueurs.")
        self.bouton = ctk.CTkButton(self.cadre, text="Ajouter le joueur", command=self.ajouter)

    def placer_widgets(self):
        self.cadre.pack(pady=12)
        self.titre.grid(row=0, column=0, columnspan=2, pady=12)
        for i, nom in enumerate(self.champs):
            ligne = 1 + (i // 2) * 2
            colonne = i % 2
            etiquette = ctk.CTkLabel(self.cadre, text=nom)
            etiquette.grid(row=ligne, column=colonne, sticky="w", padx=16)
            self.champs[nom].grid(row=ligne + 1, column=colonne, padx=16, pady=(0, 6))
        self.label_tableau_2.grid(row=7, column=0, sticky="w", padx=16)
        self.choix_tableau_2.grid(row=8, column=0, padx=16, pady=(0, 6), sticky="w")
        self.aide.grid(row=9, column=0, columnspan=2, pady=4)
        self.bouton.grid(row=10, column=0, columnspan=2, pady=(4, 16))

    def actualiser(self):
        self.titre.configure(text="Inscription au tableau " + self.app.nom_tableau_actif)

    def ajouter(self):
        valeurs = {}
        for nom, champ in self.champs.items():
            valeurs[nom] = champ.get().strip()
            if not valeurs[nom]:
                messagebox.showwarning("Champ manquant", f"Complétez le champ « {nom} ».")
                champ.focus_set()
                return

        licence = valeurs["Licence"]
        tournoi = self.app.tournoi
        for inscrit in tournoi.recup_tous_les_joueurs():
            if str(inscrit.numero_de_licence).strip().lower() == licence.lower():
                messagebox.showwarning("Licence déjà utilisée", f"Licence attribuée à {inscrit.nom_complet}.")
                return

        try:
            naissance = datetime.strptime(valeurs["Naissance"], "%d/%m/%Y").date()
        except ValueError:
            messagebox.showwarning("Date incorrecte", "Utilisez une date valide au format JJ/MM/AAAA.")
            return

        classement = valeurs["Classement"].upper()
        if classement != "NC" and (classement[0] not in "ABCDE" or not classement[1:].isdigit()):
            messagebox.showwarning("Classement incorrect", "Exemples de classement valide : NC, E4, C2.")
            return

        noms_tableaux = [self.app.nom_tableau_actif]
        if self.choix_tableau_2.get() != AUCUN:
            noms_tableaux.append(self.choix_tableau_2.get())
        try:
            joueur = Joueur(valeurs["Nom"], valeurs["Prénom"], licence, valeurs["Club"], classement, naissance)
            self.app.accueil.inscrire_sur_place(joueur, noms_tableaux)
        except (ValueError, PermissionRefuseeError) as erreur:
            messagebox.showwarning("Inscription refusée", str(erreur))
            return

        try:
            self.app.sauvegarder_donnees()
        except OSError as erreur:
            messagebox.showerror("Sauvegarde impossible", f"Inscription en mémoire uniquement.\n{erreur}")
        else:
            messagebox.showinfo("Inscription", f"{joueur.nom_complet} ajouté : {', '.join(noms_tableaux)}.")

        for champ in self.champs.values():
            champ.delete(0, "end")
        self.choix_tableau_2.set(AUCUN)
        self.app.joueurs.champ_recherche.delete(0, "end")
        self.app.rafraichir_vues()
        self.champs["Nom"].focus_set()
