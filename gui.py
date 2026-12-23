import random

from tkinter import filedialog, messagebox
import customtkinter as ctk
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.security.gestion_auth import GestionAuth
from libs.exceptions import AuthentificationError, PermissionRefuseeError, PaiementRequisError
from libs.gestion_tables import GestionTables
from cartes import CarteMatch, CartePoule

ONGLET_JOUEURS = "1. Joueurs"
ONGLET_POULES = "2. Poules"
ONGLET_MATCHS = "3. Matchs & Scores"
ONGLET_CLASSEMENT = "4. Classement"
ONGLET_PHASE_FINALE = "5. Phase Finale"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class InterfaceTournoi(ctk.CTk):
    LARGEUR_CARTE = 230
    COULEUR_CARTE = ("gray85", "gray20")
    COULEUR_JOUEUR = ("gray75", "gray28")
    COULEUR_SURVOL = "#1f6aa5"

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
        self.cases_scores = []
        self.tirages_manuels = {}
        self.menu_popup = None

        self.creer_ecran_connexion()

        # Une seule gestion des tables : celle du tournoi (avant, une 2e était créée ici sans être utilisée)
        self.gestion_tables = self.tournoi.gestion_tables

    def sauvegarder_donnees(self):
        # Ecrit l'etat actuel du tournoi dans data/tournoi.json
        self.tournoi.sauvegarder(self.fichier_sauvegarde)

    def _vider_fenetre(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.menu_popup = None

    def tableau_actif(self):
        return self.tournoi.recup_tableau(self.nom_tableau_actif)

    def _tirages_du_tableau_actif(self):
        return self.tirages_manuels.get(self.nom_tableau_actif, {})

    def creer_ecran_connexion(self):
        self._vider_fenetre()

        cadre = ctk.CTkFrame(self, width=360, height=300)
        cadre.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            cadre,
            text="Connexion au Tournoi",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(25, 15), padx=40)

        self.champ_user = ctk.CTkEntry(cadre, placeholder_text="Identifiant", width=240)
        self.champ_user.pack(pady=8, padx=40)

        self.champ_mdp = ctk.CTkEntry(cadre, placeholder_text="Mot de passe", show="*", width=240)
        self.champ_mdp.pack(pady=8, padx=40)
        self.champ_mdp.bind("<Return>", lambda event: self.se_connecter())

        self.label_erreur_login = ctk.CTkLabel(cadre, text="", text_color="#ff6b6b")
        self.label_erreur_login.pack(pady=5)

        ctk.CTkButton(cadre, text="Se connecter", width=240, command=self.se_connecter).pack(pady=(10, 25))

    def se_connecter(self):
        username = self.champ_user.get()
        mot_de_passe = self.champ_mdp.get()

        try:
            self.utilisateur = self.auth.authentifier(username, mot_de_passe)
            self.tournoi.definir_utilisateur(self.utilisateur)
            self.creer_interface()
        except AuthentificationError as erreur:
            self.label_erreur_login.configure(text=str(erreur))

    def se_deconnecter(self):
        self.utilisateur = None
        self.tournoi.definir_utilisateur(None)
        self.creer_ecran_connexion()

    def creer_interface(self):
        self._vider_fenetre()
        est_orga = self.utilisateur.est_organisateur()

        barre_haut = ctk.CTkFrame(self, fg_color="transparent")
        barre_haut.pack(fill="x", padx=20, pady=(15, 8))

        ctk.CTkLabel(
            barre_haut,
            text="Gestionnaire de Tournoi - Tennis de Table",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(side="left")

        ctk.CTkButton(barre_haut, text="Déconnexion", fg_color="gray", width=110, command=self.se_deconnecter).pack(side="right", padx=(8, 0))
        ctk.CTkButton(barre_haut, text="Exporter en Excel...", fg_color="green", command=self.exporter_excel).pack(side="right")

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

        # Les cartes sont gardées en mémoire et réutilisées (voir cartes.py)
        self.cartes_poules = {}        # nom de poule
        self.cartes_matchs = []       # identifiant de match
        self.cartes_visibles = []      # cartes de match affichées en ce moment
        self.poule_affichee = {}       # nom de tableau -> nom de la poule affichée dans l'onglet Matchs
        self.cases_finale = {}         # cadre de la phase finale, le tour et le match
        self._phase_affichee = None
        self._onglets_a_actualiser = set()
        self._redimension_en_attente = None

        # actualiser uniquement l'onglet visible quand l'utilisateur change d'onglet
        self.onglets = ctk.CTkTabview(self, command=self._actualiser_onglet_visible)
        self.onglets.pack(padx=20, pady=(0, 12), fill="both", expand=True)

        onglet_1 = self.onglets.add(ONGLET_JOUEURS)
        onglet_2 = self.onglets.add(ONGLET_POULES)
        onglet_3 = self.onglets.add(ONGLET_MATCHS)
        onglet_4 = self.onglets.add(ONGLET_CLASSEMENT)
        onglet_5 = self.onglets.add(ONGLET_PHASE_FINALE)

        barre_1 = ctk.CTkFrame(onglet_1)
        barre_1.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(barre_1, text="Charger les joueurs", command=self.charger_joueurs).pack(side="left", padx=10, pady=10)
        ctk.CTkButton(barre_1, text="Changer de fichier", fg_color="gray", command=self.choisir_fichier).pack(side="left", padx=5, pady=10)
        self.label_fichier = ctk.CTkLabel(barre_1, text="Fichier : " + self.fichier_joueurs)
        self.label_fichier.pack(side="right", padx=10)

        barre_paiement = ctk.CTkFrame(onglet_1)
        barre_paiement.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkLabel(barre_paiement, text="Accueil - Licence :").pack(side="left", padx=10, pady=8)
        self.champ_licence_paiement = ctk.CTkEntry(barre_paiement, width=140, placeholder_text="Ex : 67890")
        self.champ_licence_paiement.pack(side="left", padx=5, pady=8)
        ctk.CTkButton(
            barre_paiement,
            text="Valider paiement",
            command=self.valider_paiement_joueur
        ).pack(side="left", padx=10, pady=8)

        barre_recherche = ctk.CTkFrame(onglet_1)
        barre_recherche.pack(fill="x", padx=10, pady=(0, 10))
        ctk.CTkLabel(barre_recherche, text="Rechercher :").pack(side="left", padx=10, pady=8)
        self.champ_recherche = ctk.CTkEntry(barre_recherche, width=260,
                                            placeholder_text="Nom, prénom ou n° de licence")
        self.champ_recherche.pack(side="left", padx=5, pady=8)
        # La liste se filtre pendant qu'on tape (petite attente pour ne pas tout réécrire à chaque touche)
        self.champ_recherche.bind("<KeyRelease>", self._recherche_modifiee)
        ctk.CTkButton(barre_recherche, text="Effacer", width=80, fg_color="gray",
                      command=self.effacer_recherche).pack(side="left", padx=10, pady=8)
        self._recherche_en_attente = None

        self.zone_joueurs = ctk.CTkTextbox(onglet_1, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_joueurs.pack(fill="both", expand=True, padx=10, pady=10)
        self.zone_joueurs.configure(state="disabled")   # lecture seule : on peut voir et copier, pas modifier

        barre_2 = ctk.CTkFrame(onglet_2)
        barre_2.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(barre_2, text="Joueurs par poule :").pack(side="left", padx=10, pady=10)
        self.champ_taille = ctk.CTkEntry(barre_2, width=50)
        self.champ_taille.insert(0, "3")
        self.champ_taille.pack(side="left", padx=5, pady=10)

        btn_poules = ctk.CTkButton(barre_2, text="Générer les poules", command=self.generer_poules)
        if not est_orga:
            btn_poules.configure(state="disabled")
        btn_poules.pack(side="left", padx=12, pady=10)

        btn_tous = ctk.CTkButton(barre_2, text="Générer tous les tableaux", fg_color="gray", command=self.generer_toutes_les_poules)
        if not est_orga:
            btn_tous.configure(state="disabled")
        btn_tous.pack(side="left", padx=5, pady=10)

        if not est_orga:
            ctk.CTkLabel(barre_2, text="(Réservé à l'organisateur)", text_color="gray").pack(side="left", padx=5)
        if est_orga:
            ctk.CTkLabel(onglet_2, text="Clic droit sur un joueur pour le déplacer ou déclarer un abandon.",
                         text_color="gray70").pack(anchor="w", padx=20)

        self.zone_poules = ctk.CTkScrollableFrame(onglet_2)
        self.zone_poules.pack(fill="both", expand=True, padx=10, pady=10)
        self.cadres_poules = {}
        self.nb_colonnes = 0
        self.label_aucune_poule = ctk.CTkLabel(self.zone_poules, text="", text_color="gray60")
        self._canvas_poules().bind("<Configure>", self._ajuster_colonnes, add="+")

        barre_3 = ctk.CTkFrame(onglet_3)
        barre_3.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(barre_3, text="Poule :").pack(side="left", padx=(10, 4), pady=10)
        # Une seule poule affichée à la fois : 6 matchs au lieu de tous les matchs du tableau
        self.choix_poule = ctk.CTkOptionMenu(barre_3, values=["-"], width=230, command=self._changer_poule_affichee)
        self.choix_poule.pack(side="left", padx=4, pady=10)
        ctk.CTkButton(barre_3, text="Enregistrer cette poule", command=self.sauvegarder_scores).pack(side="right", padx=10, pady=10)

        btn_test = ctk.CTkButton(barre_3, text="Scores aléatoires (Test)", fg_color="gray", command=self.remplir_scores_test)
        if not est_orga:
            btn_test.configure(state="disabled")
        btn_test.pack(side="right", padx=5, pady=10)

        self.zone_matchs = ctk.CTkScrollableFrame(onglet_3)
        self.zone_matchs.pack(fill="both", expand=True, padx=10, pady=10)
        self.label_aucun_match = ctk.CTkLabel(self.zone_matchs, text="", text_color="gray60")

        barre_4 = ctk.CTkFrame(onglet_4)
        barre_4.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(barre_4, text="Actualiser le classement", command=self.afficher_classement).pack(side="left", padx=10, pady=10)

        self.btn_tirage = ctk.CTkButton(barre_4, text="Tirage au sort manuel...", fg_color="#d35400", command=self.ouvrir_fenetre_tirage)
        if not est_orga:
            self.btn_tirage.configure(state="disabled")
        self.btn_tirage.pack(side="left", padx=8, pady=10)

        self.zone_classement = ctk.CTkTextbox(onglet_4, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_classement.pack(fill="both", expand=True, padx=10, pady=10)

        barre_5 = ctk.CTkFrame(onglet_5)
        barre_5.pack(fill="x", padx=10, pady=10)

        btn_phase_finale = ctk.CTkButton(
            barre_5,
            text="Générer la phase finale",
            command=self.generer_phase_finale
        )
        if not est_orga:
            btn_phase_finale.configure(state="disabled")
        btn_phase_finale.pack(side="left", padx=10, pady=10)

        if not est_orga:
            ctk.CTkLabel(barre_5, text="(Réservé à l'organisateur)", text_color="gray").pack(side="left", padx=5)

        self.label_champion = ctk.CTkLabel(
            onglet_5,
            text="",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#2ecc71"
        )
        self.label_champion.pack(pady=(5, 0))

        self.zone_phase_finale = ctk.CTkScrollableFrame(onglet_5)
        self.zone_phase_finale.pack(fill="both", expand=True, padx=10, pady=10)

        self.rafraichir_vues()

    def changer_tableau(self, nom_tableau):
        self.nom_tableau_actif = nom_tableau
        self.rafraichir_vues()

    def rafraichir_vues(self):
        """Après un changement de données : met à jour l'en-tête et la liste des joueurs,
        puis seulement l'onglet affiché. Les autres onglets seront mis à jour quand on les ouvrira."""
        self._afficher_joueurs()
        self.marquer_a_actualiser(ONGLET_POULES, ONGLET_MATCHS, ONGLET_CLASSEMENT, ONGLET_PHASE_FINALE)

    def marquer_a_actualiser(self, *onglets):
        """Note que ces onglets ne sont plus à jour, et met à jour tout de suite celui qui est affiché."""
        self._onglets_a_actualiser.update(onglets)
        self._actualiser_onglet_visible()

    def _actualiser_onglet_visible(self):
        onglet = self.onglets.get()
        if onglet not in self._onglets_a_actualiser:
            return
        self._onglets_a_actualiser.discard(onglet)
        if onglet == ONGLET_POULES:
            self.dessiner_poules()
        elif onglet == ONGLET_MATCHS:
            self.afficher_matchs()
        elif onglet == ONGLET_CLASSEMENT:
            self.afficher_classement()
        elif onglet == ONGLET_PHASE_FINALE:
            self.afficher_phase_finale()

    def _afficher_joueurs(self):
        "liste des joueurs triée par nom et recherche par nom, prénom ou numéro de licence"
        tableau = self.tableau_actif()
        inscrits = tableau.recup_joueurs_inscrits()
        total_tournoi = len(self.tournoi.recup_tous_les_joueurs())

        self.label_info_tableau.configure(
            text=f"{len(inscrits)} inscrit(s) dans {tableau.nom}  |  {total_tournoi} joueur(s) au total"
        )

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
        return any(recherche in texte for texte in textes)

    def _recherche_modifiee(self, event=None):
        # On attend 200 ms après la dernière touche avant de filtrer la liste
        if self._recherche_en_attente is not None:
            self.after_cancel(self._recherche_en_attente)
        self._recherche_en_attente = self.after(200, self._lancer_recherche)

    def _lancer_recherche(self):
        self._recherche_en_attente = None
        self._afficher_joueurs()

    def effacer_recherche(self):
        self.champ_recherche.delete(0, "end")
        self._afficher_joueurs()

    def choisir_fichier(self):
        nouveau = filedialog.askopenfilename(filetypes=[("Fichiers Excel", "*.xlsx")])
        if nouveau != "":
            self.fichier_joueurs = nouveau
            self.label_fichier.configure(text="Fichier : " + nouveau)
            self.charger_joueurs()

    def charger_joueurs(self):
        try:
            joueurs_dico = GestionExcel.lire_joueurs(self.fichier_joueurs)
            self.tournoi.ajouter_joueurs(joueurs_dico)
            self.tirages_manuels = {}
            self.sauvegarder_donnees()
            self.rafraichir_vues()

            if len(self.tournoi.erreurs_import) > 0:
                resume = "\n".join(self.tournoi.erreurs_import[:10])
                if len(self.tournoi.erreurs_import) > 10:
                    resume += f"\n... et {len(self.tournoi.erreurs_import) - 10} autre(s)."
                messagebox.showwarning("Inscriptions ignorées", resume)
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def valider_paiement_joueur(self):
        licence = self.champ_licence_paiement.get().strip()
        if licence == "":
            messagebox.showwarning("Attention", "Entrez un numéro de licence.")
            return

        try:
            joueur = self.tournoi.recup_joueur_licence(licence)
            joueur.valider_paiement()
            self.champ_licence_paiement.delete(0, "end")
            self.sauvegarder_donnees()
            self.rafraichir_vues()
            messagebox.showinfo(
                "Paiement validé",
                f"{joueur.nom_complet} est maintenant 'Payé' ({joueur.montant_inscription} €)."
            )
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def generer_poules(self):
        try:
            if len(self.tournoi.recup_tous_les_joueurs()) == 0:
                self.charger_joueurs()

            taille = int(self.champ_taille.get())
            self.tournoi.generer_poules(taille, nom_tableau=self.nom_tableau_actif)
            self.tirages_manuels[self.nom_tableau_actif] = {}
            self.sauvegarder_donnees()
            self.rafraichir_vues()
            messagebox.showinfo("Succès", f"Les poules du tableau {self.nom_tableau_actif} sont prêtes !"
                                + self._texte_non_payes([self.tableau_actif()]))

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def generer_toutes_les_poules(self):
        try:
            if len(self.tournoi.recup_tous_les_joueurs()) == 0:
                self.charger_joueurs()

            taille = int(self.champ_taille.get())
            self.tournoi.generer_poules(taille)
            self.tirages_manuels = {}
            self.sauvegarder_donnees()
            self.rafraichir_vues()
            messagebox.showinfo("Succès", "Les poules de tous les tableaux éligibles sont prêtes !"
                                + self._texte_non_payes(self.tournoi.tableaux))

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

    def _canvas_poules(self):
        return self.zone_poules._parent_canvas

    def _calculer_colonnes(self):
        largeur = self._canvas_poules().winfo_width()
        return max(1, largeur // self.LARGEUR_CARTE)

    def _placer_cartes(self):
        for col in range(20):
            self.zone_poules.grid_columnconfigure(col, weight=0, uniform="")
        for col in range(self.nb_colonnes):
            self.zone_poules.grid_columnconfigure(col, weight=1, uniform="poules")
        for index, cadre in enumerate(self.cadres_poules.values()):
            cadre.grid(row=index // self.nb_colonnes, column=index % self.nb_colonnes,
                       padx=8, pady=8, sticky="new")

    def _ajuster_colonnes(self, event=None):
        # Pendant un redimensionnement, <Configure> arrive des dizaines de fois :
        # on attend 150 ms sans nouveau redimensionnement avant de replacer les cartes.
        if self._redimension_en_attente is not None:
            self.after_cancel(self._redimension_en_attente)
        self._redimension_en_attente = self.after(150, self._ajuster_colonnes_maintenant)

    def _ajuster_colonnes_maintenant(self):
        self._redimension_en_attente = None
        nb = self._calculer_colonnes()
        if nb != self.nb_colonnes and len(self.cadres_poules) > 0:
            self.nb_colonnes = nb
            self._placer_cartes()

    def dessiner_poules(self):
        """Affiche les poules du tableau actif en réutilisant les cartes déjà créées."""
        self.fermer_menu()
        position = self._canvas_poules().yview()[0]
        tableau = self.tableau_actif()

        # 1. Supprimer seulement les cartes des poules qui n'existent plus (après une régénération)
        noms_existants = {p.nom for t in self.tournoi.tableaux for p in t.poules}
        for nom in list(self.cartes_poules):
            if nom not in noms_existants:
                self.cartes_poules.pop(nom).destroy()

        # 2. Cacher les cartes affichées (celles d'un autre tableau restent en mémoire)
        for carte in self.cartes_poules.values():
            carte.grid_forget()
        self.label_aucune_poule.grid_forget()
        self.cadres_poules = {}

        if len(tableau.poules) == 0:
            self.label_aucune_poule.configure(text=f"Aucune poule pour le tableau {tableau.nom}.")
            self.label_aucune_poule.grid(row=0, column=0, padx=10, pady=20)
            return

        # 3. Créer les cartes manquantes, mettre à jour les autres
        for poule in tableau.poules:
            carte = self.cartes_poules.get(poule.nom)
            if carte is None:
                carte = CartePoule(self.zone_poules, self)
                self.cartes_poules[poule.nom] = carte
            carte.actualiser(poule)
            self.cadres_poules[poule.nom] = carte

        self.nb_colonnes = self._calculer_colonnes()
        self._placer_cartes()
        self.after_idle(lambda: self._canvas_poules().yview_moveto(position))

    def _placer_sur_fenetre(self, widget, x_root, y_root, decalage_x=0, decalage_y=0):
        zoom = widget._get_widget_scaling()
        x = (x_root - self.winfo_rootx() + decalage_x) / zoom
        y = (y_root - self.winfo_rooty() + decalage_y) / zoom
        widget.place(x=x, y=y)
        widget.lift()

    def menu_deplacer(self, event, joueur):
        self.fermer_menu()
        tableau = self.tableau_actif()
        source = tableau.recup_poule_du_joueur(joueur)

        menu = ctk.CTkFrame(self, border_width=1, border_color="gray40", corner_radius=8)
        ctk.CTkLabel(menu, text="Déplacer " + joueur.nom_complet + " vers :",
                     text_color="gray70").pack(anchor="w", padx=12, pady=(8, 4))

        autres = [poule for poule in tableau.poules if poule is not source]
        if len(autres) > 8:
            liste = ctk.CTkScrollableFrame(menu, width=200, height=260, fg_color="transparent")
        else:
            liste = ctk.CTkFrame(menu, fg_color="transparent")
        liste.pack(fill="both", padx=6)

        for poule in autres:
            ctk.CTkButton(
                liste, text=poule.nom + " (" + str(len(poule.joueurs)) + " joueurs)", anchor="w",
                fg_color="transparent", hover_color=self.COULEUR_SURVOL, height=32,
                command=lambda nom=poule.nom: self._choisir_dans_menu(joueur, nom)
            ).pack(fill="x", pady=1)

        ctk.CTkButton(
            menu, text="Déclarer abandon", fg_color="#c0392b", hover_color="#962d22",
            height=30, command=lambda p=source, j=joueur: self._declarer_abandon_menu(p, j)
        ).pack(fill="x", padx=12, pady=(6, 4))

        ctk.CTkButton(menu, text="Annuler", fg_color="gray30", hover_color="gray25",
                      height=30, command=self.fermer_menu).pack(fill="x", padx=12, pady=(2, 10))

        self.menu_popup = menu
        self._placer_sur_fenetre(menu, event.x_root, event.y_root, 4, 4)

        menu.update_idletasks()
        zoom = menu._get_widget_scaling()
        x = event.x_root - self.winfo_rootx() + 4
        y = event.y_root - self.winfo_rooty() + 4
        x = max(0, min(x, self.winfo_width() - menu.winfo_reqwidth()))
        y = max(0, min(y, self.winfo_height() - menu.winfo_reqheight()))
        menu.place(x=x / zoom, y=y / zoom)

    def _choisir_dans_menu(self, joueur, nom_poule):
        self.fermer_menu()
        self.deplacer_joueur(joueur, nom_poule)

    def _declarer_abandon_menu(self, poule, joueur):
        self.fermer_menu()
        try:
            poule.declarer_abandon(joueur, self.utilisateur)
            self.sauvegarder_donnees()
            self.rafraichir_vues()
            messagebox.showinfo("Abandon", f"Abandon enregistré pour {joueur.nom_complet} dans {poule.nom}.")
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def fermer_menu(self, event=None):
        if self.menu_popup is not None:
            self.menu_popup.destroy()
            self.menu_popup = None

    def deplacer_joueur(self, joueur, nom_poule_cible):
        try:
            self.tournoi.deplacer_joueur(joueur, nom_poule_cible, nom_tableau=self.nom_tableau_actif)
            self.tirages_manuels[self.nom_tableau_actif] = {}
            self.sauvegarder_donnees()
            self.rafraichir_vues()
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def _changer_poule_affichee(self, nom_poule):
        self.poule_affichee[self.nom_tableau_actif] = nom_poule
        self.afficher_matchs()

    def afficher_matchs(self):
        """Affiche les matchs de la poule choisie. Les cartes de match sont créées une seule fois,
        puis réutilisées : changer de poule ou de tableau ne fait que changer leur contenu."""
        tableau = self.tableau_actif()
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

        # 1. Créer seulement les cartes qui manquent (une seule fois pendant toute la session)
        while len(self.cartes_matchs) < len(matchs):
            match = matchs[len(self.cartes_matchs)]
            self.cartes_matchs.append(CarteMatch(self.zone_matchs, self, match))

        # 2. Donner son match à chaque carte ; on n'affiche ou ne cache que les cartes en plus ou en moins
        nb_avant = len(self.cartes_visibles)
        for index, carte in enumerate(self.cartes_matchs):
            if index < len(matchs):
                carte.changer_match(matchs[index])
                if index >= nb_avant:
                    carte.pack(fill="x", pady=6, padx=5)
            elif index < nb_avant:
                carte.pack_forget()
        self.cartes_visibles = self.cartes_matchs[:len(matchs)]

        # On revient en haut de la liste quand on change de poule ou de tableau
        self.zone_matchs._parent_canvas.yview_moveto(0)

        # Gardé pour compatibilité : (match, cases des sets) des matchs affichés
        self.cases_scores = [(carte.match, carte.champs_sets) for carte in self.cartes_visibles]

    def declarer_forfait_match(self, carte, joueur_absent):
        try:
            carte.match.enregistrer_forfait(joueur_absent, self.utilisateur)
            self.sauvegarder_donnees()
            carte.actualiser()
            self.marquer_a_actualiser(ONGLET_CLASSEMENT, ONGLET_PHASE_FINALE)
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def assigner_table_match(self, carte):
        texte = carte.case_table.get().strip()
        try:
            numero = int(texte)
            self.tournoi.gestion_tables.attribuer_match(numero, carte.match, self.utilisateur)
            self.sauvegarder_donnees()
            carte.actualiser()
            messagebox.showinfo("Table assignée", f"Match placé sur la table {numero}.")
        except PaiementRequisError as erreur:
            messagebox.showwarning("Accès table bloqué", str(erreur))
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def _lire_sets(self, champs_sets):
        # lit les cases d'un match et renvoie une liste de tuples [(p1, p2), ...]
        sets_saisis = []
        for i, (case_1, case_2) in enumerate(champs_sets, start=1):
            t1 = case_1.get().strip()
            t2 = case_2.get().strip()

            # si les deux cases sont vides, le set n'a juste pas ete joue
            if t1 == "" and t2 == "":
                continue

            if t1 == "" or t2 == "":
                raise ValueError(f"Le set {i} est incomplet.")

            try:
                p1 = int(t1)
                p2 = int(t2)
            except ValueError:
                raise ValueError(f"Set {i} : entrez uniquement des chiffres.")

            sets_saisis.append((p1, p2))

        return sets_saisis

    def sauvegarder_un_match(self, carte):
        match = carte.match
        try:
            sets_saisis = carte.lire_sets()
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            match.definir_score(sets_saisis, self.utilisateur)
            self.sauvegarder_donnees()
            carte.actualiser()
            self.marquer_a_actualiser(ONGLET_CLASSEMENT, ONGLET_PHASE_FINALE)

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror(
                "Erreur",
                f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet} :\n{erreur}"
            )

    def remplir_scores_test(self):
        if len(self.cartes_visibles) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules dans l'onglet 2.")
            return

        for carte in self.cartes_visibles:
            if not carte.est_modifiable():
                continue

            sets = []
            s1, s2 = 0, 0
            while s1 < 3 and s2 < 3:
                perdant = random.randint(0, 9)
                if random.choice([True, False]):
                    sets.append((11, perdant))
                    s1 += 1
                else:
                    sets.append((perdant, 11))
                    s2 += 1
            carte.ecrire_sets(sets)

    def sauvegarder_scores(self):
        """Enregistre tous les matchs de la poule affichée."""
        if len(self.cartes_visibles) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules.")
            return

        nb_enregistres = 0
        carte_actuelle = None

        try:
            for carte in self.cartes_visibles:
                carte_actuelle = carte
                if not carte.est_modifiable():
                    continue

                sets_saisis = carte.lire_sets()
                if len(sets_saisis) == 0:
                    continue

                carte.match.definir_score(sets_saisis, self.utilisateur)
                carte.actualiser()
                nb_enregistres += 1

            if nb_enregistres == 0:
                messagebox.showinfo("Info", "Aucun score à enregistrer.")
                return

            self.sauvegarder_donnees()
            self.marquer_a_actualiser(ONGLET_CLASSEMENT, ONGLET_PHASE_FINALE)
            messagebox.showinfo("Succès", f"{nb_enregistres} match(s) enregistré(s) !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except ValueError as erreur:
            if nb_enregistres > 0:
                # On garde quand meme les matchs qui etaient bons avant celui qui a plante
                self.sauvegarder_donnees()
                self.marquer_a_actualiser(ONGLET_CLASSEMENT, ONGLET_PHASE_FINALE)
            match = carte_actuelle.match
            nom_match = f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet}"
            messagebox.showerror("Erreur de saisie", f"{nom_match} :\n{erreur}")

    def afficher_classement(self):
        resultat = self.tournoi.determiner_classement_complet(
            self._tirages_du_tableau_actif(),
            nom_tableau=self.nom_tableau_actif
        )
        self.zone_classement.delete("1.0", "end")
        self.zone_classement.insert("end", resultat)

    def ouvrir_fenetre_tirage(self):
        tableau = self.tableau_actif()
        tirages_tab = self._tirages_du_tableau_actif()
        egalites_trouvees = []

        for poule in tableau.poules:
            tirages_poule = tirages_tab.get(poule.nom, {})
            for groupe in poule.recup_egalites_persistantes(tirages_poule, self.utilisateur):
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
            if self.nom_tableau_actif not in self.tirages_manuels:
                self.tirages_manuels[self.nom_tableau_actif] = {}
            if poule.nom not in self.tirages_manuels[self.nom_tableau_actif]:
                self.tirages_manuels[self.nom_tableau_actif][poule.nom] = {}
            self.tirages_manuels[self.nom_tableau_actif][poule.nom][cle] = ordre
            try:
                poule.recup_classement(self.tirages_manuels[self.nom_tableau_actif][poule.nom], self.utilisateur)
                self.afficher_classement()
                fenetre.destroy()
            except (PermissionRefuseeError, ValueError) as erreur:
                del self.tirages_manuels[self.nom_tableau_actif][poule.nom][cle]
                messagebox.showerror("Erreur", str(erreur))

        ctk.CTkButton(fenetre, text="Valider le tirage", command=valider_tirage).pack(pady=10)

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

    def generer_phase_finale(self):
        try:
            self.tournoi.generer_phase_finale(self.nom_tableau_actif, self._tirages_du_tableau_actif())
            self.sauvegarder_donnees()
            self.marquer_a_actualiser(ONGLET_PHASE_FINALE)
            messagebox.showinfo("Succès", f"La phase finale du tableau {self.nom_tableau_actif} a été générée !")
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def _construire_squelette_phase_finale(self, phase):
        """Crée les titres des tours et un cadre vide par case. Appelé seulement quand l'arbre change."""
        for widget in self.zone_phase_finale.winfo_children():
            widget.destroy()
        self.cases_finale = {}
        self._phase_affichee = phase

        if phase is None:
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=f"Terminez les matchs de poule de {self.nom_tableau_actif} puis générez sa phase finale.",
                text_color="gray60"
            ).pack(pady=20)
            return

        for index_tour, tour in enumerate(phase.tours):
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=phase.noms_tours[index_tour],
                font=ctk.CTkFont(size=16, weight="bold")
            ).pack(anchor="w", padx=10, pady=(15, 5))

            for index_match in range(len(tour)):
                cadre = ctk.CTkFrame(self.zone_phase_finale, fg_color="transparent")
                cadre.pack(fill="x", pady=5, padx=10)
                self.cases_finale[(index_tour, index_match)] = {"cadre": cadre, "etat": None, "carte": None}

    def afficher_phase_finale(self):
        """Met à jour l'arbre : une case n'est recréée que si elle change de nature
        (en attente -> match connu) ; sinon sa carte est simplement actualisée."""
        phase = self.tableau_actif().phase_finale
        if phase is not self._phase_affichee:
            self._construire_squelette_phase_finale(phase)
        if phase is None:
            self.label_champion.configure(text="")
            return

        champion = phase.get_vainqueur_tournoi()
        if champion is not None:
            self.label_champion.configure(text=f"Vainqueur ({self.nom_tableau_actif}) : {champion.nom_complet}")
        else:
            self.label_champion.configure(text="")

        for (index_tour, index_match), case in self.cases_finale.items():
            case_match = phase.tours[index_tour][index_match]
            if case_match.est_bye:
                etat = "bye"
            elif case_match.match is None:
                etat = "attente:" + str(case_match)
            else:
                etat = id(case_match.match)

            if etat == case["etat"]:
                if case["carte"] is not None:
                    case["carte"].actualiser()
                continue

            for widget in case["cadre"].winfo_children():
                widget.destroy()
            case["etat"] = etat
            case["carte"] = None

            if case_match.est_bye:
                carte = ctk.CTkFrame(case["cadre"])
                carte.pack(fill="x")
                ctk.CTkLabel(
                    carte, text=f"{case_match.joueur1.nom_complet}   —   BYE (Qualifié d'office)",
                    text_color="#4ea8de", font=ctk.CTkFont(weight="bold")
                ).pack(anchor="w", padx=12, pady=10)
            elif case_match.match is None:
                carte = ctk.CTkFrame(case["cadre"])
                carte.pack(fill="x")
                ctk.CTkLabel(carte, text=str(case_match), text_color="gray60").pack(anchor="w", padx=12, pady=10)
            else:
                carte = CarteMatch(
                    case["cadre"], self, case_match.match, avec_table=False,
                    on_valider=lambda c, it=index_tour, im=index_match: self.sauvegarder_match_phase_finale(it, im, c)
                )
                carte.pack(fill="x")
                case["carte"] = carte

    def sauvegarder_match_phase_finale(self, index_tour, index_match, carte):
        try:
            sets_saisis = carte.lire_sets()
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            self.tableau_actif().phase_finale.enregistrer_score(
                index_tour, index_match, sets_saisis, self.utilisateur
            )
            self.sauvegarder_donnees()
            self.afficher_phase_finale()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))


if __name__ == "__main__":
    app = InterfaceTournoi()
    app.mainloop()