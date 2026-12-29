import customtkinter as ctk
from interface import style
from tkinter import filedialog, messagebox
from libs.gestion_excel import GestionExcel


class Joueurs(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        self.cadre_fichier = ctk.CTkFrame(self)
        self.btn_charger = ctk.CTkButton(self.cadre_fichier, text="Charger les joueurs", command=self.charger_joueurs)
        self.btn_fichier = ctk.CTkButton(self.cadre_fichier, text="Changer de fichier", fg_color=style.SECONDAIRE, command=self.choisir_fichier)
        self.label_fichier = ctk.CTkLabel(self.cadre_fichier, text="Fichier : " + self.app.fichier_joueurs)
        self.barre_paiement = ctk.CTkFrame(self)
        self.label_licence = ctk.CTkLabel(self.barre_paiement, text="Accueil - Licence :")
        self.champ_licence_paiement = ctk.CTkEntry(self.barre_paiement, width=140, placeholder_text="Ex : 67890")
        self.btn_paiement = ctk.CTkButton(
            self.barre_paiement,
            text="Valider paiement",
            command=self.valider_paiement_joueur
        )
        self.barre_recherche = ctk.CTkFrame(self)
        self.label_recherche = ctk.CTkLabel(self.barre_recherche, text="Rechercher :")
        self.champ_recherche = ctk.CTkEntry(self.barre_recherche, width=260,
                                            placeholder_text="Nom, prénom ou n° de licence")
        self.champ_recherche.bind("<Return>", self.actualiser)
        self.btn_rechercher = ctk.CTkButton(self.barre_recherche, text="Rechercher", width=100, command=self.actualiser)
        self.btn_effacer = ctk.CTkButton(self.barre_recherche, text="Effacer", width=80, fg_color=style.SECONDAIRE,
                      command=self.effacer_recherche)
        self.zone_joueurs = ctk.CTkTextbox(self, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_joueurs.configure(state="disabled")

    def placer_widgets(self):
        self.cadre_fichier.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.btn_charger.pack(side="left", padx=style.MARGE, pady=style.MARGE)
        self.btn_fichier.pack(side="left", padx=5, pady=10)
        self.label_fichier.pack(side="right", padx=10)
        self.barre_paiement.pack(fill="x", padx=10, pady=(0, 10))
        self.label_licence.pack(side="left", padx=10, pady=8)
        self.champ_licence_paiement.pack(side="left", padx=5, pady=8)
        self.btn_paiement.pack(side="left", padx=10, pady=8)
        self.barre_recherche.pack(fill="x", padx=10, pady=(0, 10))
        self.label_recherche.pack(side="left", padx=10, pady=8)
        self.champ_recherche.pack(side="left", padx=5, pady=8)
        self.btn_rechercher.pack(side="left", padx=5)
        self.btn_effacer.pack(side="left", padx=10, pady=8)
        self.zone_joueurs.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def actualiser(self, event=None):
        "liste des joueurs triée par nom et recherche par nom, prénom ou numéro de licence"
        tableau = self.app.tableau_actif()
        inscrits = tableau.recup_joueurs_inscrits()
        total_tournoi = len(self.app.tournoi.recup_tous_les_joueurs())

        # Tri par ordre alphabétique : nom, puis prénom
        inscrits = sorted(inscrits, key=lambda joueur: (joueur.nom.lower(), joueur.prenom.lower()))

        # Recherche : on garde les joueurs dont le nom, le prénom ou la licence contient le texte tapé
        recherche = self.champ_recherche.get().strip().lower()
        if recherche != "":
            inscrits = [j for j in inscrits if self._correspond_a_recherche(j, recherche)]

        if total_tournoi == 0:
            texte = "Aucun joueur chargé. Cliquez sur « Charger les joueurs ».\n"
        elif recherche != "" and len(inscrits) == 0:
            texte = f"Aucun joueur ne correspond à « {recherche} » dans le tableau {tableau.nom}.\n"
        elif len(inscrits) == 0:
            texte = f"Aucun joueur inscrit dans le tableau {tableau.nom}.\n"
        else:
            if recherche != "":
                titre = f"Tableau {tableau.nom} — {len(inscrits)} joueur(s) trouvé(s) pour « {recherche} » :\n\n"
            else:
                titre = f"Tableau {tableau.nom} — {len(inscrits)} joueur(s) inscrit(s) :\n\n"
            lignes = [titre]
            for j in inscrits:
                lignes.append(
                    f"- {j.nom} {j.prenom} | Licence : {j.numero_de_licence} | Club : {j.club} "
                    f"| Classement : {j.classement} | Âge : {j.age} ans "
                    f"| Statut : {j.statut_financier} ({j.montant_inscription} €)\n")
            texte = "".join(lignes)

        # Un seul insert au lieu d'un par joueur.
        # La zone est en lecture seule : on la déverrouille juste le temps d'écrire, puis on la reverrouille.
        self.zone_joueurs.configure(state="normal")
        self.zone_joueurs.delete("1.0", "end")
        self.zone_joueurs.insert("end", texte)
        self.zone_joueurs.configure(state="disabled")

    @staticmethod
    def _correspond_a_recherche(joueur, recherche):
        """Vrai si le texte cherché est dans le nom, le prénom, « prénom nom », « nom prénom » ou la licence."""
        textes = (
            joueur.nom.lower(),
            joueur.prenom.lower(),
            joueur.nom_complet.lower(),
            f"{joueur.nom} {joueur.prenom}".lower(),
            str(joueur.numero_de_licence),
        )
        for texte in textes:
            if recherche in texte:
                return True
        return False

    def effacer_recherche(self):
        self.champ_recherche.delete(0, "end")
        self.actualiser()

    def choisir_fichier(self):
        nouveau = filedialog.askopenfilename(filetypes=[("Fichiers Excel", "*.xlsx")])
        if nouveau != "":
            self.app.fichier_joueurs = nouveau
            self.label_fichier.configure(text="Fichier : " + nouveau)
            self.charger_joueurs()

    def charger_joueurs(self):
        try:
            joueurs_dico = GestionExcel.lire_joueurs(self.app.fichier_joueurs)
            self.app.tournoi.ajouter_joueurs(joueurs_dico)
            self.app.tirages_manuels = {}
            self.app.sauvegarder_donnees()
            self.app.rafraichir_vues()

            if len(self.app.tournoi.erreurs_import) > 0:
                resume = "\n".join(self.app.tournoi.erreurs_import[:10])
                if len(self.app.tournoi.erreurs_import) > 10:
                    resume += f"\n... et {len(self.app.tournoi.erreurs_import) - 10} autre(s)."
                messagebox.showwarning("Inscriptions ignorées", resume)
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def valider_paiement_joueur(self):
        licence = self.champ_licence_paiement.get().strip()
        if licence == "":
            messagebox.showwarning("Attention", "Entrez un numéro de licence.")
            return

        try:
            joueur = self.app.tournoi.recup_joueur_licence(licence)
            joueur.valider_paiement()
            self.champ_licence_paiement.delete(0, "end")
            self.app.sauvegarder_donnees()
            self.app.rafraichir_vues()
            messagebox.showinfo(
                "Paiement validé",
                f"{joueur.nom_complet} est maintenant 'Payé' ({joueur.montant_inscription} €)."
            )
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))
