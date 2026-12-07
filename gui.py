import random
from tkinter import filedialog, messagebox, simpledialog
import customtkinter as ctk
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.security.gestion_auth import GestionAuth
from libs.exceptions import AuthentificationError, PermissionRefuseeError

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class InterfaceTournoi(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("TTC Les Raquettes du Bois - Gestion de Tournoi")
        self.geometry("850x600")

        self.fichier_joueurs = "data/joueurs.xlsx"
        self.auth = GestionAuth()
        self.utilisateur = None
        self.tournoi = Tournoi()
        self.cases_scores = []
        self.cases_scores_tableau = []

        # On commence toujours par l'écran de connexion (EF-01.1)
        self.creer_ecran_connexion()

    def _vider_fenetre(self):
        """Supprime tous les widgets affichés avant de changer d'écran."""
        for widget in self.winfo_children():
            widget.destroy()

    # --- Écran de connexion ---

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
        # Permet de valider directement avec la touche Entrée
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

    # --- Interface principale ---

    def creer_interface(self):
        self._vider_fenetre()
        est_orga = self.utilisateur.est_organisateur()

        barre_haut = ctk.CTkFrame(self, fg_color="transparent")
        barre_haut.pack(fill="x", padx=20, pady=15)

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

        onglets = ctk.CTkTabview(self)
        onglets.pack(padx=20, pady=10, fill="both", expand=True)

        onglet_1 = onglets.add("1. Joueurs")
        onglet_2 = onglets.add("2. Poules")
        onglet_3 = onglets.add("3. Matchs & Scores")
        onglet_4 = onglets.add("4. Classement")
        onglet_5 = onglets.add("5. Tableau final")

        # Onglet 1 : Joueurs
        barre_1 = ctk.CTkFrame(onglet_1)
        barre_1.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(barre_1, text="Charger les joueurs", command=self.charger_joueurs).pack(side="left", padx=10, pady=10)
        ctk.CTkButton(barre_1, text="Changer de fichier", fg_color="gray", command=self.choisir_fichier).pack(side="left", padx=5, pady=10)
        self.label_fichier = ctk.CTkLabel(barre_1, text="Fichier : " + self.fichier_joueurs)
        self.label_fichier.pack(side="right", padx=10)

        self.zone_joueurs = ctk.CTkTextbox(onglet_1, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_joueurs.pack(fill="both", expand=True, padx=10, pady=10)

        # Onglet 2 : Poules (génération réservée à l'organisateur - EF-01.2)
        barre_2 = ctk.CTkFrame(onglet_2)
        barre_2.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(barre_2, text="Joueurs par poule :").pack(side="left", padx=10, pady=10)
        self.champ_taille = ctk.CTkEntry(barre_2, width=50)
        self.champ_taille.insert(0, "3")
        self.champ_taille.pack(side="left", padx=5, pady=10)

        btn_poules = ctk.CTkButton(barre_2, text="Générer les poules", command=self.generer_poules)
        if not est_orga:
            btn_poules.configure(state="disabled")
        btn_poules.pack(side="left", padx=15, pady=10)

        if not est_orga:
            ctk.CTkLabel(barre_2, text="(Réservé à l'organisateur)", text_color="gray").pack(side="left", padx=5)

        self.zone_poules = ctk.CTkTextbox(onglet_2, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_poules.pack(fill="both", expand=True, padx=10, pady=10)

        # Onglet 3 : Matchs & Scores
        barre_3 = ctk.CTkFrame(onglet_3)
        barre_3.pack(fill="x", padx=10, pady=10)
        ctk.CTkLabel(barre_3, text="Entrez les scores puis cliquez sur Enregistrer :").pack(side="left", padx=10, pady=10)
        ctk.CTkButton(barre_3, text="Enregistrer les scores", command=self.sauvegarder_scores).pack(side="right", padx=10, pady=10)

        btn_test = ctk.CTkButton(barre_3, text="Scores aléatoires (Test)", fg_color="gray", command=self.remplir_scores_test)
        if not est_orga:
            btn_test.configure(state="disabled")
        btn_test.pack(side="right", padx=5, pady=10)

        self.zone_matchs = ctk.CTkScrollableFrame(onglet_3)
        self.zone_matchs.pack(fill="both", expand=True, padx=10, pady=10)

        # Onglet 4 : Classement
        barre_4 = ctk.CTkFrame(onglet_4)
        barre_4.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(barre_4, text="Actualiser le classement", command=self.afficher_classement).pack(side="left", padx=10, pady=10)
        self.btn_tirage = ctk.CTkButton(
            barre_4,
            text="Effectuer un tirage manuel",
            command=self.effectuer_tirage_manuel
        )

        if not est_orga:
            self.btn_tirage.configure(state="disabled")

        self.btn_tirage.pack(side="left", padx=10, pady=10)

        self.zone_classement = ctk.CTkTextbox(onglet_4, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_classement.pack(fill="both", expand=True, padx=10, pady=10)

        # Réaffiche les données si un autre profil avait déjà chargé le tournoi
        self.rafraichir_vues()

        # Onglet 5 : Tableau final
        barre_5 = ctk.CTkFrame(onglet_5)
        barre_5.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(
            barre_5,
            text="Taille du tableau :"
        ).pack(side="left", padx=5)

        self.champ_taille_tableau = ctk.CTkOptionMenu(
            barre_5,
            values=["8", "16", "32"],
            width=80
        )
        self.champ_taille_tableau.set("8")
        self.champ_taille_tableau.pack(side="left", padx=5)

        self.btn_generer_tableau = ctk.CTkButton(
            barre_5,
            text="Générer les tableaux finaux",
            command=self.generer_tableaux_finaux
        )

        if not est_orga:
            self.btn_generer_tableau.configure(state="disabled")

        self.btn_generer_tableau.pack(side="left", padx=10)

        ctk.CTkLabel(
            barre_5,
            text="Catégorie :"
        ).pack(side="left", padx=(15, 5))

        self.choix_categorie = ctk.CTkOptionMenu(
            barre_5,
            values=["Jeunes", "Débutants", "Intermédiaires", "Confirmés"],
            command=self.afficher_tableau_final
        )
        self.choix_categorie.pack(side="left", padx=5)

        # Zone des matchs et des scores du tableau final
        barre_scores_final = ctk.CTkFrame(onglet_5)
        barre_scores_final.pack(fill="x", padx=10, pady=5)

        ctk.CTkButton(
            barre_scores_final,
            text="Enregistrer les scores",
            command=self.sauvegarder_scores_tableau
        ).pack(side="right", padx=5)

        self.zone_tableau_final = ctk.CTkScrollableFrame(onglet_5)
        self.zone_tableau_final.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

    def rafraichir_vues(self):
        """Réaffiche les joueurs, poules, matchs et classement déjà en mémoire."""
        joueurs = self.tournoi.recup_tous_les_joueurs()
        if len(joueurs) > 0:
            self.zone_joueurs.delete("1.0", "end")
            self.zone_joueurs.insert("end", str(len(joueurs)) + " joueur(s) inscrit(s) :\n\n")
            for j in joueurs:
                ligne = "- " + j.nom_complet + " | Licence : " + str(j.numero_de_licence) + " | Club : " + str(j.club) + " | Classement : " + str(j.classement) + "\n"
                self.zone_joueurs.insert("end", ligne)

        if len(self.tournoi.poules) > 0:
            self.zone_poules.delete("1.0", "end")
            for poule in self.tournoi.poules:
                self.zone_poules.insert("end", poule.nom + " :\n")
                for joueur in poule.joueurs:
                    self.zone_poules.insert("end", "   - " + joueur.nom_complet + "\n")
                self.zone_poules.insert("end", "\n")
            self.afficher_matchs()
            self.afficher_classement()

    # --- Fonctions des boutons ---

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
            self.rafraichir_vues()
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))



    def exporter_excel(self):
        """Exporte les matchs du tournoi dans un fichier Excel."""

        try:
            matchs = self.tournoi.recup_tous_les_matchs()

            if not matchs:
                messagebox.showwarning(
                    "Attention",
                    "Aucun match à exporter."
                )
                return

            chemin = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Fichier Excel", "*.xlsx")],
                title="Enregistrer les résultats"
            )

            if not chemin:
                return

            GestionExcel.enregistrer_excel(matchs, chemin)

            messagebox.showinfo(
                "Succès",
                "Les résultats ont été exportés avec succès !"
            )

        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def generer_poules(self):
        try:
            if len(self.tournoi.recup_tous_les_joueurs()) == 0:
                self.charger_joueurs()

            taille = int(self.champ_taille.get())
            self.tournoi.generer_poules(taille)
            self.rafraichir_vues()
            messagebox.showinfo("Succès", "Les poules et les matchs sont prêts !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def afficher_matchs(self):
        """Affiche les matchs avec la saisie des scores set par set."""

        for widget in self.zone_matchs.winfo_children():
            widget.destroy()

        self.cases_scores = []
        est_orga = self.utilisateur.est_organisateur()

        for match in self.tournoi.recup_tous_les_matchs():

            ligne = ctk.CTkFrame(self.zone_matchs)
            ligne.pack(fill="x", pady=6, padx=5)

            ctk.CTkLabel(
                ligne,
                text=f"[{match.poule}]",
                width=100
            ).pack(side="left", padx=5)

            ctk.CTkLabel(
                ligne,
                text=match.joueur1.nom_complet,
                width=130
            ).pack(side="left", padx=5)

            cases_sets = []

            # Affichage des cinq sets possibles.
            for numero in range(5):

                cadre_set = ctk.CTkFrame(ligne)
                cadre_set.pack(side="left", padx=3)

                ctk.CTkLabel(
                    cadre_set,
                    text=f"S{numero + 1}"
                ).pack()

                case1 = ctk.CTkEntry(
                    cadre_set,
                    width=35,
                    justify="center"
                )
                case1.pack()

                case2 = ctk.CTkEntry(
                    cadre_set,
                    width=35,
                    justify="center"
                )
                case2.pack()

                # Récupération des scores déjà enregistrés.
                if numero < len(match.sets):
                    case1.insert(0, str(match.sets[numero].point1))
                    case2.insert(0, str(match.sets[numero].point2))

                cases_sets.append((case1, case2))

            ctk.CTkLabel(
                ligne,
                text=match.joueur2.nom_complet,
                width=130
            ).pack(side="left", padx=5)

            # Un match terminé est verrouillé pour le comité.
            if match.est_termine and not est_orga:
                for case1, case2 in cases_sets:
                    case1.configure(state="disabled")
                    case2.configure(state="disabled")

                ctk.CTkLabel(
                    ligne,
                    text="Validé",
                    text_color="gray"
                ).pack(side="left", padx=5)

            self.cases_scores.append((match, cases_sets))

    def remplir_scores_test(self):
        """Remplit les sets avec des scores fictifs valides."""

        if len(self.cases_scores) == 0:
            messagebox.showwarning(
                "Attention",
                "Générez d'abord les poules dans l'onglet 2."
            )
            return

        # Trois scénarios possibles : victoire 3-0, 3-1 ou 3-2.
        sequences = {
            0: [(11, 8), (11, 8), (11, 8)],
            1: [(11, 8), (8, 11), (11, 8), (11, 8)],
            2: [(11, 8), (8, 11), (11, 8), (8, 11), (11, 8)]
        }

        for match, cases_sets in self.cases_scores:

            nombre_sets_perdus = random.randint(0, 2)
            resultats = sequences[nombre_sets_perdus]

            for numero, (case1, case2) in enumerate(cases_sets):

                case1.configure(state="normal")
                case2.configure(state="normal")

                case1.delete(0, "end")
                case2.delete(0, "end")

                if numero < len(resultats):
                    case1.insert(0, str(resultats[numero][0]))
                    case2.insert(0, str(resultats[numero][1]))

    def sauvegarder_scores(self):
        """Enregistre les scores de chaque set."""

        if len(self.cases_scores) == 0:
            messagebox.showwarning(
                "Attention",
                "Générez d'abord les poules."
            )
            return

        try:
            for match, cases_sets in self.cases_scores:

                nouveaux_sets = []

                for case1, case2 in cases_sets:

                    score1 = case1.get().strip()
                    score2 = case2.get().strip()

                    # Les deux champs sont vides : fin de la saisie.
                    if score1 == "" and score2 == "":
                        continue

                    # Un seul champ rempli : saisie incomplète.
                    if score1 == "" or score2 == "":
                        raise ValueError(
                            "Chaque set doit avoir deux scores."
                        )

                    nouveaux_sets.append((
                        int(score1),
                        int(score2)
                    ))

                # Aucun score saisi : on laisse le match inchangé.
                if not nouveaux_sets:
                    continue

                match.definir_score(
                    nouveaux_sets,
                    self.utilisateur
                )

            self.afficher_matchs()
            self.afficher_classement()

            messagebox.showinfo(
                "Succès",
                "Les scores ont été enregistrés !"
            )

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))

        except ValueError as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def afficher_classement(self):
        resultat = self.tournoi.determiner_classement_complet()
        self.zone_classement.delete("1.0", "end")
        self.zone_classement.insert("end", resultat)
    def effectuer_tirage_manuel(self):
        """Permet à l'organisateur de saisir le résultat des tirages."""

        if not self.utilisateur.est_organisateur():
            messagebox.showerror(
                "Accès refusé",
                "Seul l'organisateur peut effectuer un tirage manuel."
            )
            return

        tirages_manuels_par_poule = {}

        for poule in self.tournoi.poules:

            try:
                classement = poule.determiner_classement()

            except ValueError as erreur:
                messagebox.showwarning(
                    "Classement indisponible",
                    str(erreur)
                )
                return

            for groupe in classement:

                if len(groupe) <= 1:
                    continue

                joueurs = "\n".join(
                    joueur.nom_complet
                    + " — Licence : "
                    + str(joueur.numero_de_licence)
                    for joueur in groupe
                )

                licences = tuple(sorted(
                    joueur.numero_de_licence
                    for joueur in groupe
                ))

                ordre = simpledialog.askstring(
                    "Tirage manuel",
                    "Égalité persistante dans "
                    + poule.nom
                    + ".\n\n"
                    + joueurs
                    + "\n\nEntrez les licences dans l'ordre "
                    "du tirage, séparées par des virgules."
                )

                if ordre is None:
                    return

                ordre_licences = [
                    licence.strip()
                    for licence in ordre.split(",")
                    if licence.strip()
                ]

                tirages_manuels_par_poule.setdefault(
                    poule.nom, {}
                )[licences] = ordre_licences

        if not tirages_manuels_par_poule:
            messagebox.showinfo(
                "Aucun tirage nécessaire",
                "Aucune égalité persistante ne nécessite de tirage."
            )
            return

        try:
            resultat = self.tournoi.determiner_classement_complet(
                tirages_manuels_par_poule
            )

            self.zone_classement.delete("1.0", "end")
            self.zone_classement.insert("end", resultat)

            messagebox.showinfo(
                "Succès",
                "Le tirage manuel a été pris en compte."
            )

        except (ValueError, PermissionRefuseeError) as erreur:
            messagebox.showerror(
                "Erreur de tirage",
                str(erreur)
            )

    def generer_tableaux_finaux(self):
        """Génère les tableaux finaux de toutes les catégories."""

        try:
            taille = int(self.champ_taille_tableau.get())

            tableaux = self.tournoi.generer_tableaux_finaux(taille)
            print("TABLEAUX GÉNÉRÉS :", self.tournoi.tableaux_finaux.keys())

            if not tableaux:
                raise ValueError("Aucun tableau final n'a été généré.")


            categorie = self.choix_categorie.get()
            self.afficher_tableau_final(categorie)

            messagebox.showinfo(
                "Succès",
                "Les tableaux finaux ont été générés pour toutes les catégories."
            )

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))

        except ValueError as erreur:
            messagebox.showerror("Impossible de générer les tableaux", str(erreur))

    def afficher_tableau_final(self, categorie):
        """Affiche les matchs du tableau final avec les champs de scores."""

        for widget in self.zone_tableau_final.winfo_children():
            widget.destroy()

        self.cases_scores_tableau = []

        try:
            tableau = self.tournoi.recuperer_tableau_final(categorie)
            tableau.actualiser()

            est_orga = self.utilisateur.est_organisateur()

            for numero_tour, tour in enumerate(tableau.tours, start=1):

                ctk.CTkLabel(
                    self.zone_tableau_final,
                    text=f"TOUR {numero_tour}",
                    font=ctk.CTkFont(size=16, weight="bold")
                ).pack(anchor="w", padx=10, pady=(15, 5))

                for numero_match, rencontre in enumerate(tour, start=1):

                    match = rencontre["match"]

                    ligne = ctk.CTkFrame(self.zone_tableau_final)
                    ligne.pack(fill="x", padx=5, pady=5)

                    joueur1 = rencontre["joueur1"]
                    joueur2 = rencontre["joueur2"]

                    nom1 = (
                        joueur1.nom_complet
                        if joueur1 is not None
                        else "Place libre"
                    )

                    nom2 = (
                        joueur2.nom_complet
                        if joueur2 is not None
                        else "Place libre"
                    )

                    ctk.CTkLabel(
                        ligne,
                        text=f"Match {numero_match} : {nom1}",
                        width=180
                    ).pack(side="left", padx=5)

                    if match is None:
                        ctk.CTkLabel(
                            ligne,
                            text=f"contre {nom2}",
                            width=150
                        ).pack(side="left", padx=5)

                        ctk.CTkLabel(
                            ligne,
                            text="Passe automatiquement au tour suivant",
                            text_color="gray"
                        ).pack(side="left", padx=10)

                    else:
                        cases_sets = []

                        for numero in range(5):

                            cadre_set = ctk.CTkFrame(ligne)
                            cadre_set.pack(side="left", padx=2)

                            ctk.CTkLabel(
                                cadre_set,
                                text=f"S{numero + 1}"
                            ).pack()

                            case1 = ctk.CTkEntry(
                                cadre_set,
                                width=35,
                                justify="center"
                            )
                            case1.pack()

                            case2 = ctk.CTkEntry(
                                cadre_set,
                                width=35,
                                justify="center"
                            )
                            case2.pack()

                            if numero < len(match.sets):
                                case1.insert(
                                    0,
                                    str(match.sets[numero].point1)
                                )
                                case2.insert(
                                    0,
                                    str(match.sets[numero].point2)
                                )

                            if match.est_termine and not est_orga:
                                case1.configure(state="disabled")
                                case2.configure(state="disabled")

                            cases_sets.append((case1, case2))

                        self.cases_scores_tableau.append(
                            (match, cases_sets)
                        )

                        ctk.CTkLabel(
                            ligne,
                            text=nom2,
                            width=150
                        ).pack(side="left", padx=5)

            vainqueur = tableau.recuperer_vainqueur()

            if vainqueur is not None:
                ctk.CTkLabel(
                    self.zone_tableau_final,
                    text=f"VAINQUEUR : {vainqueur.nom_complet}",
                    font=ctk.CTkFont(size=18, weight="bold"),
                    text_color="#2ecc71"
                ).pack(pady=20)

        except ValueError as erreur:
            ctk.CTkLabel(
                self.zone_tableau_final,
                text=str(erreur)
            ).pack(padx=10, pady=10)


    def sauvegarder_scores_tableau(self):
        """Enregistre les scores des matchs du tableau final."""

        if not self.cases_scores_tableau:
            messagebox.showwarning(
                "Attention",
                "Aucun match à enregistrer pour le moment."
            )
            return

        try:
            est_orga = self.utilisateur.est_organisateur()

            for match, cases_sets in self.cases_scores_tableau:

                # Le comité ne peut pas modifier un match terminé.
                if match.est_termine and not est_orga:
                    continue

                nouveaux_sets = []

                for case1, case2 in cases_sets:

                    score1 = case1.get().strip()
                    score2 = case2.get().strip()

                    # Les deux champs sont vides : on ignore ce set.
                    if score1 == "" and score2 == "":
                        continue

                    # Un seul score est rempli : erreur.
                    if score1 == "" or score2 == "":
                        raise ValueError(
                            "Chaque set doit contenir deux scores."
                        )

                    nouveaux_sets.append((
                        int(score1),
                        int(score2)
                    ))

                # Aucun score saisi : on ne modifie pas le match.
                if not nouveaux_sets:
                    continue

                match.definir_score(
                    nouveaux_sets,
                    self.utilisateur
                )

            # Actualiser le tableau pour faire avancer les vainqueurs.
            categorie = self.choix_categorie.get()
            tableau = self.tournoi.recuperer_tableau_final(categorie)
            tableau.actualiser()

            # Réafficher les tours et les nouveaux matchs.
            self.afficher_tableau_final(categorie)

            messagebox.showinfo(
                "Succès",
                "Les scores du tableau final ont été enregistrés !"
            )

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))

        except ValueError as erreur:
            messagebox.showerror("Erreur", str(erreur))


if __name__ == "__main__":
    app = InterfaceTournoi()
    app.mainloop()