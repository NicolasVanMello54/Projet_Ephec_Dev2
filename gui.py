import random
from tkinter import filedialog, messagebox
import customtkinter as ctk
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.security.gestion_auth import GestionAuth
from libs.exceptions import AuthentificationError, PermissionRefuseeError, PaiementRequisError
from libs.gestion_tables import GestionTables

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
        self.auth = GestionAuth()
        self.utilisateur = None
        self.tournoi = Tournoi()
        self.nom_tableau_actif = self.tournoi.noms_tableaux[0]
        self.cases_scores = []
        self.tirages_manuels = {}
        self.menu_popup = None

        self.creer_ecran_connexion()

        self.gestion_tables = GestionTables(range(1, 9))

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

        onglets = ctk.CTkTabview(self)
        onglets.pack(padx=20, pady=(0, 12), fill="both", expand=True)

        onglet_1 = onglets.add("1. Joueurs")
        onglet_2 = onglets.add("2. Poules")
        onglet_3 = onglets.add("3. Matchs & Scores")
        onglet_4 = onglets.add("4. Classement")
        onglet_5 = onglets.add("5. Phase Finale")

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


        self.zone_joueurs = ctk.CTkTextbox(onglet_1, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_joueurs.pack(fill="both", expand=True, padx=10, pady=10)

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
        self._canvas_poules().bind("<Configure>", self._ajuster_colonnes, add="+")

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
        tableau = self.tableau_actif()
        inscrits = tableau.recup_joueurs_inscrits()
        total_tournoi = len(self.tournoi.recup_tous_les_joueurs())

        self.label_info_tableau.configure(
            text=f"{len(inscrits)} inscrit(s) dans {tableau.nom}  |  {total_tournoi} joueur(s) au total"
        )

        self.zone_joueurs.delete("1.0", "end")
        if total_tournoi == 0:
            self.zone_joueurs.insert("end", "Aucun joueur chargé. Cliquez sur « Charger les joueurs ».\n")
        elif len(inscrits) == 0:
            self.zone_joueurs.insert("end", f"Aucun joueur inscrit dans le tableau {tableau.nom}.\n")
        else:
            self.zone_joueurs.insert("end", f"Tableau {tableau.nom} — {len(inscrits)} joueur(s) inscrit(s) :\n\n")
            for j in inscrits:
                ligne = (
                    f"- {j.nom_complet} | Licence : {j.numero_de_licence} | Club : {j.club} "
                    f"| Classement : {j.classement} | Âge : {j.age} ans "
                    f"| Statut : {j.statut_financier} ({j.montant_inscription} €)\n")
                self.zone_joueurs.insert("end", ligne)

        self.dessiner_poules()
        self.afficher_matchs()
        self.afficher_classement()
        self.afficher_phase_finale()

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
            self.rafraichir_vues()
            messagebox.showinfo("Succès", f"Les poules du tableau {self.nom_tableau_actif} sont prêtes !")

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
            self.rafraichir_vues()
            messagebox.showinfo("Succès", "Les poules de tous les tableaux éligibles sont prêtes !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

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
        nb = self._calculer_colonnes()
        if nb != self.nb_colonnes and len(self.cadres_poules) > 0:
            self.nb_colonnes = nb
            self._placer_cartes()

    def dessiner_poules(self):
        self.fermer_menu()
        position = self._canvas_poules().yview()[0]
        tableau = self.tableau_actif()

        for widget in self.zone_poules.winfo_children():
            widget.destroy()
        self.cadres_poules = {}

        if len(tableau.poules) == 0:
            ctk.CTkLabel(self.zone_poules, text=f"Aucune poule pour le tableau {tableau.nom}.",
                         text_color="gray60").grid(row=0, column=0, padx=10, pady=20)
            return
        est_orga = self.utilisateur.est_organisateur()

        for poule in tableau.poules:
            cadre = ctk.CTkFrame(self.zone_poules, corner_radius=10, border_width=2,
                                 fg_color=self.COULEUR_CARTE, border_color=self.COULEUR_CARTE)
            self.cadres_poules[poule.nom] = cadre

            ctk.CTkLabel(
                cadre, text=poule.nom + "  (" + str(len(poule.joueurs)) + " joueurs)",
                font=ctk.CTkFont(size=15, weight="bold")
            ).pack(pady=(10, 6), padx=10)

            for joueur in poule.joueurs:
                suffixe = " [Abandon]" if joueur.numero_de_licence in poule.joueurs_abandonnes else ""
                bloc = ctk.CTkLabel(
                    cadre,
                    text=joueur.nom_complet + suffixe + "\n" + str(joueur.club) + " - " + str(joueur.classement),
                    corner_radius=6, fg_color=self.COULEUR_JOUEUR,
                    padx=8, pady=6, justify="left", anchor="w", wraplength=190
                )
                bloc.pack(pady=3, padx=8, fill="x")

                if est_orga:
                    bloc.bind("<Button-3>", lambda e, j=joueur: self.menu_deplacer(e, j))
                    bloc.bind("<Button-2>", lambda e, j=joueur: self.menu_deplacer(e, j))

            ctk.CTkFrame(cadre, height=6, fg_color="transparent").pack()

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
            self.rafraichir_vues()
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def afficher_matchs(self):
        for widget in self.zone_matchs.winfo_children():
            widget.destroy()
        self.cases_scores = []

        tableau = self.tableau_actif()
        matchs = tableau.recup_tous_les_matchs(inclure_phase_finale=False)
        if len(matchs) == 0:
            ctk.CTkLabel(self.zone_matchs, text=f"Aucun match généré pour {tableau.nom}.", text_color="gray60").pack(pady=20)
            return

        est_orga = self.utilisateur.est_organisateur()

        for match in matchs:
            carte = ctk.CTkFrame(self.zone_matchs)
            carte.pack(fill="x", pady=6, padx=5)

            ligne_haut = ctk.CTkFrame(carte, fg_color="transparent")
            ligne_haut.pack(fill="x", padx=8, pady=(6, 2))

            score_global = f"{match.score1} - {match.score2}" if match.est_termine and not match.est_annule else "vs"
            ctk.CTkLabel(ligne_haut, text=f"[{match.poule}]", anchor="w").pack(side="left")

            label_match = ctk.CTkLabel(
                ligne_haut,
                text=f"{match.joueur1.nom_complet}   {score_global}   {match.joueur2.nom_complet}",
                font=ctk.CTkFont(weight="bold")
            )
            label_match.pack(side="left", padx=10)

            case_table = ctk.CTkEntry(ligne_haut, width=45, justify="center", placeholder_text="T°")
            case_table.pack(side="left", padx=(10, 4))

            ctk.CTkButton(
                ligne_haut,
                text="Table",
                width=60,
                command=lambda m=match, entry=case_table: self.assigner_table_match(m, entry)
            ).pack(side="left", padx=4)

            verrouille = match.est_annule or (match.est_termine and not est_orga)
            label_statut = ctk.CTkLabel(
                ligne_haut,
                text=match.statut,
                text_color="gray"
            )
            label_statut.pack(side="right", padx=8)

            ligne_sets = ctk.CTkFrame(carte, fg_color="transparent")
            ligne_sets.pack(fill="x", padx=8, pady=(2, 8))

            champs_sets = []
            for i in range(5):
                ctk.CTkLabel(ligne_sets, text=f"S{i + 1}:").pack(side="left", padx=(8, 2))

                case_1 = ctk.CTkEntry(ligne_sets, width=38, justify="center")
                case_2 = ctk.CTkEntry(ligne_sets, width=38, justify="center")

                if i < len(match.sets):
                    case_1.insert(0, str(match.sets[i].point1))
                    case_2.insert(0, str(match.sets[i].point2))

                if verrouille:
                    case_1.configure(state="disabled")
                    case_2.configure(state="disabled")

                case_1.pack(side="left", padx=2)
                ctk.CTkLabel(ligne_sets, text="-").pack(side="left")
                case_2.pack(side="left", padx=2)

                champs_sets.append((case_1, case_2))

            btn_valider = ctk.CTkButton(ligne_sets, text="Valider", width=70)
            btn_valider.configure(
                command=lambda m=match, c=champs_sets, lm=label_match, ls=label_statut, b=btn_valider:
                    self.sauvegarder_un_match(m, c, lm, ls, b)
            )
            if verrouille:
                btn_valider.configure(state="disabled")
            btn_valider.pack(side="right", padx=6)

            if est_orga and not match.est_termine and not match.est_annule:
                ctk.CTkButton(
                    ligne_sets, text="Forfait J2", width=75, fg_color="#c0392b",
                    command=lambda m=match: self.declarer_forfait_match(m, m.joueur2)
                ).pack(side="right", padx=3)
                ctk.CTkButton(
                    ligne_sets, text="Forfait J1", width=75, fg_color="#c0392b",
                    command=lambda m=match: self.declarer_forfait_match(m, m.joueur1)
                ).pack(side="right", padx=3)

            self.cases_scores.append((match, champs_sets))

    def declarer_forfait_match(self, match, joueur_absent):
        try:
            match.enregistrer_forfait(joueur_absent, self.utilisateur)
            self.afficher_matchs()
            self.afficher_classement()
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def assigner_table_match(self, match, entry_table):
        texte = entry_table.get().strip()
        try:
            numero = int(texte)
            self.tournoi.gestion_tables.attribuer_match(numero, match, self.utilisateur)
            messagebox.showinfo("Table assignée", f"Match placé sur la table {numero}.")
        except PaiementRequisError as erreur:
            messagebox.showwarning("Accès table bloqué", str(erreur))
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))


    def _lire_sets(self, champs_sets):
        sets_saisis = []
        for i, (case_1, case_2) in enumerate(champs_sets, start=1):
            t1 = case_1.get().strip()
            t2 = case_2.get().strip()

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

    def sauvegarder_un_match(self, match, champs_sets, label_match, label_statut, btn_valider):
        try:
            sets_saisis = self._lire_sets(champs_sets)
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            match.definir_score(sets_saisis, self.utilisateur)

            label_match.configure(
                text=f"{match.joueur1.nom_complet}   {match.score1} - {match.score2}   {match.joueur2.nom_complet}"
            )
            label_statut.configure(text=match.statut)

            if not self.utilisateur.est_organisateur():
                for case_1, case_2 in champs_sets:
                    case_1.configure(state="disabled")
                    case_2.configure(state="disabled")
                btn_valider.configure(state="disabled")

            self.afficher_classement()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror(
                "Erreur",
                f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet} :\n{erreur}"
            )

    def remplir_scores_test(self):
        if len(self.cases_scores) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules dans l'onglet 2.")
            return

        est_orga = self.utilisateur.est_organisateur()
        for match, champs_sets in self.cases_scores:
            if match.est_annule or (match.est_termine and not est_orga):
                continue

            for case_1, case_2 in champs_sets:
                case_1.delete(0, "end")
                case_2.delete(0, "end")

            s1, s2 = 0, 0
            index_set = 0
            while s1 < 3 and s2 < 3:
                perdant = random.randint(0, 9)
                if random.choice([True, False]):
                    p1, p2 = 11, perdant
                    s1 += 1
                else:
                    p1, p2 = perdant, 11
                    s2 += 1

                case_1, case_2 = champs_sets[index_set]
                case_1.insert(0, str(p1))
                case_2.insert(0, str(p2))
                index_set += 1

    def sauvegarder_scores(self):
        if len(self.cases_scores) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules.")
            return

        nb_enregistres = 0
        est_orga = self.utilisateur.est_organisateur()
        match_actuel = None

        try:
            for match, champs_sets in self.cases_scores:
                match_actuel = match
                if match.est_annule or (match.est_termine and not est_orga):
                    continue

                sets_saisis = self._lire_sets(champs_sets)
                if len(sets_saisis) == 0:
                    continue

                match.definir_score(sets_saisis, self.utilisateur)
                nb_enregistres += 1

            if nb_enregistres == 0:
                messagebox.showinfo("Info", "Aucun score à enregistrer.")
                return

            self.afficher_matchs()
            self.afficher_classement()
            messagebox.showinfo("Succès", f"{nb_enregistres} match(s) enregistré(s) !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except ValueError as erreur:
            if nb_enregistres > 0:
                self.afficher_classement()
            nom_match = f"{match_actuel.joueur1.nom_complet} vs {match_actuel.joueur2.nom_complet}"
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
            self.afficher_phase_finale()
            messagebox.showinfo("Succès", f"La phase finale du tableau {self.nom_tableau_actif} a été générée !")
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def afficher_phase_finale(self):
        for widget in self.zone_phase_finale.winfo_children():
            widget.destroy()

        tableau = self.tableau_actif()
        phase = tableau.phase_finale
        if phase is None:
            self.label_champion.configure(text="")
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=f"Terminez les matchs de poule de {tableau.nom} puis générez sa phase finale.",
                text_color="gray60"
            ).pack(pady=20)
            return

        champion = phase.get_vainqueur_tournoi()
        if champion is not None:
            self.label_champion.configure(text=f"Vainqueur ({tableau.nom}) : {champion.nom_complet}")
        else:
            self.label_champion.configure(text="")

        est_orga = self.utilisateur.est_organisateur()

        for index_tour, tour in enumerate(phase.tours):
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=phase.noms_tours[index_tour],
                font=ctk.CTkFont(size=16, weight="bold")
            ).pack(anchor="w", padx=10, pady=(15, 5))

            for index_match, case_match in enumerate(tour):
                carte = ctk.CTkFrame(self.zone_phase_finale)
                carte.pack(fill="x", pady=5, padx=10)

                if case_match.est_bye:
                    ctk.CTkLabel(
                        carte,
                        text=f"{case_match.joueur1.nom_complet}   —   BYE (Qualifié d'office)",
                        text_color="#4ea8de",
                        font=ctk.CTkFont(weight="bold")
                    ).pack(anchor="w", padx=12, pady=10)
                    continue

                if case_match.match is None:
                    ctk.CTkLabel(
                        carte,
                        text=str(case_match),
                        text_color="gray60"
                    ).pack(anchor="w", padx=12, pady=10)
                    continue

                match = case_match.match
                verrouille = match.est_termine and not est_orga

                ligne_haut = ctk.CTkFrame(carte, fg_color="transparent")
                ligne_haut.pack(fill="x", padx=8, pady=(6, 2))

                score_global = f"{match.score1} - {match.score2}" if match.est_termine else "vs"
                ctk.CTkLabel(
                    ligne_haut,
                    text=f"{match.joueur1.nom_complet}   {score_global}   {match.joueur2.nom_complet}",
                    font=ctk.CTkFont(weight="bold")
                ).pack(side="left", padx=6)

                ctk.CTkLabel(ligne_haut, text=match.statut, text_color="gray").pack(side="right", padx=8)

                ligne_sets = ctk.CTkFrame(carte, fg_color="transparent")
                ligne_sets.pack(fill="x", padx=8, pady=(2, 8))

                champs_sets = []
                for i in range(5):
                    ctk.CTkLabel(ligne_sets, text=f"S{i + 1}:").pack(side="left", padx=(8, 2))
                    case_1 = ctk.CTkEntry(ligne_sets, width=38, justify="center")
                    case_2 = ctk.CTkEntry(ligne_sets, width=38, justify="center")

                    if i < len(match.sets):
                        case_1.insert(0, str(match.sets[i].point1))
                        case_2.insert(0, str(match.sets[i].point2))

                    if verrouille:
                        case_1.configure(state="disabled")
                        case_2.configure(state="disabled")

                    case_1.pack(side="left", padx=2)
                    ctk.CTkLabel(ligne_sets, text="-").pack(side="left")
                    case_2.pack(side="left", padx=2)
                    champs_sets.append((case_1, case_2))

                btn_valider = ctk.CTkButton(
                    ligne_sets,
                    text="Valider",
                    width=70,
                    command=lambda it=index_tour, im=index_match, c=champs_sets:
                        self.sauvegarder_match_phase_finale(it, im, c)
                )
                if verrouille:
                    btn_valider.configure(state="disabled")
                btn_valider.pack(side="right", padx=8)

    def sauvegarder_match_phase_finale(self, index_tour, index_match, champs_sets):
        try:
            sets_saisis = self._lire_sets(champs_sets)
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            self.tableau_actif().phase_finale.enregistrer_score(
                index_tour, index_match, sets_saisis, self.utilisateur
            )
            self.afficher_phase_finale()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))


if __name__ == "__main__":
    app = InterfaceTournoi()
    app.mainloop()