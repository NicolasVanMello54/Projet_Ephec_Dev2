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
    def __init__(self):
        super().__init__()
        self.title("TTC Les Raquettes du Bois - Gestion de Tournoi")
        self.geometry("1100x700")
        self.minsize(850, 600)

        self.fichier_joueurs = "data/joueurs.xlsx"
        self.auth = GestionAuth()
        self.utilisateur = None
        self.tournoi = Tournoi()
        self.cases_scores = []

        # On commence toujours par l'écran de connexion (EF-01.1)
        self.creer_ecran_connexion()

        self.gestion_tables = GestionTables(range(1, 9))

    def _vider_fenetre(self):
        """Supprime tous les widgets affichés avant de changer d'écran."""
        for widget in self.winfo_children():
            widget.destroy()
        self.menu_popup = None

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
        onglet_5 = onglets.add("5. Phase Finale")

        # Onglet 1 : Joueurs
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
        if est_orga:
            ctk.CTkLabel(onglet_2, text="Clic droit sur un joueur pour le déplacer vers une autre poule.",
                         text_color="gray70").pack(anchor="w", padx=20)

        """Zone des poules avec barre de défilement verticale"""
        
        self.zone_poules = ctk.CTkScrollableFrame(onglet_2)
        self.zone_poules.pack(fill="both", expand=True, padx=10, pady=10)
        self.cadres_poules = {}     # {nom_poule: carte CTkFrame}
        self.nb_colonnes = 0
        self._canvas_poules().bind("<Configure>", self._ajuster_colonnes, add="+")
        
        """"Fin zone poules"""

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

        self.zone_classement = ctk.CTkTextbox(onglet_4, font=ctk.CTkFont(family="Consolas", size=13))
        self.zone_classement.pack(fill="both", expand=True, padx=10, pady=10)

        # Onglet 5 : Phase Finale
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

        # Réaffiche les données si un autre profil avait déjà chargé le tournoi
        self.rafraichir_vues()

    def rafraichir_vues(self):
        """Réaffiche les joueurs, poules, matchs et classement déjà en mémoire."""
        joueurs = self.tournoi.recup_tous_les_joueurs()
        if len(joueurs) > 0:
            self.zone_joueurs.delete("1.0", "end")
            self.zone_joueurs.insert("end", str(len(joueurs)) + " joueur(s) inscrit(s) :\n\n")
            for j in joueurs:
                ligne = (
                    "- " + j.nom_complet
                    + " | Licence : " + str(j.numero_de_licence)
                    + " | Club : " + str(j.club)
                    + " | Classement : " + str(j.classement)
                    + " | Statut : " + j.statut_financier
                    + " (" + str(j.montant_inscription) + " €)\n"
                )
                self.zone_joueurs.insert("end", ligne)

        self.dessiner_poules()
        if len(self.tournoi.poules) > 0:
            self.afficher_matchs()
            self.afficher_classement()
        self.afficher_phase_finale()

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
            self.tournoi.generer_poules(taille)
            self.rafraichir_vues()
            messagebox.showinfo("Succès", "Les poules et les matchs sont prêts !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def _canvas_poules(self):
        """Canvas interne du CTkScrollableFrame : c'est lui qui défile."""
        return self.zone_poules._parent_canvas
    
    LARGEUR_CARTE = 230      # largeur approximative d'une carte (pour calculer les colonnes)

    def _calculer_colonnes(self):
        """Nombre de cartes qui tiennent côte à côte dans la largeur de la zone."""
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


    COULEUR_CARTE = ("gray85", "gray20")
    COULEUR_JOUEUR = ("gray75", "gray28")

    def dessiner_poules(self):
        """Affiche chaque poule comme une carte, avec un bloc par joueur."""
        
        self.fermer_menu()
        # On garde la position de la barre de défilement (sinon on remonte en haut après chaque déplacement)
        position = self._canvas_poules().yview()[0]
        # On garde la position de la barre de défilement pendant qu'on redessine
        position = self._canvas_poules().yview()[0]

        for widget in self.zone_poules.winfo_children():
            widget.destroy()
        self.cadres_poules = {}

        if len(self.tournoi.poules) == 0:
            ctk.CTkLabel(self.zone_poules, text="Aucune poule pour l'instant.",
                         text_color="gray60").grid(row=0, column=0, padx=10, pady=20)
            return
        est_orga = self.utilisateur.est_organisateur()
        
        for poule in self.tournoi.poules:
            cadre = ctk.CTkFrame(self.zone_poules, corner_radius=10, border_width=2,
                                 fg_color=self.COULEUR_CARTE, border_color=self.COULEUR_CARTE)
            self.cadres_poules[poule.nom] = cadre

            ctk.CTkLabel(
                cadre, text=poule.nom + "  (" + str(len(poule.joueurs)) + " joueurs)",
                font=ctk.CTkFont(size=15, weight="bold")
            ).pack(pady=(10, 6), padx=10)

            for joueur in poule.joueurs:
                bloc = ctk.CTkLabel(
                    cadre,
                    text=joueur.nom_complet + "\n" + str(joueur.club) + " - " + str(joueur.classement),
                    corner_radius=6, fg_color=self.COULEUR_JOUEUR,
                    padx=8, pady=6, justify="left", anchor="w", wraplength=190
                )
                bloc.pack(pady=3, padx=8, fill="x")

                if est_orga:
                    bloc.bind("<Button-3>", lambda e, j=joueur: self.menu_deplacer(e, j))
                    bloc.bind("<Button-2>", lambda e, j=joueur: self.menu_deplacer(e, j))  # clic droit sur macOS

            ctk.CTkFrame(cadre, height=6, fg_color="transparent").pack()  # marge du bas

        self.nb_colonnes = self._calculer_colonnes()
        self._placer_cartes()
        
        # On remet la barre de défilement où elle était, une fois l'affichage recalculé
        self.after_idle(lambda: self._canvas_poules().yview_moveto(position))

        # On remet la barre de défilement où elle était, une fois l'affichage recalculé
        self.after_idle(lambda: self._canvas_poules().yview_moveto(position))
        
        # --- Déplacement manuel d'un joueur (clic droit) ---

    COULEUR_SURVOL = "#1f6aa5"

    def _canvas_poules(self):
        """Canvas interne du CTkScrollableFrame : c'est lui qui défile."""
        return self.zone_poules._parent_canvas

    def _placer_sur_fenetre(self, widget, x_root, y_root, decalage_x=0, decalage_y=0):
        """
        Place un widget customtkinter dans la fenêtre, à la position de la souris.
        place() de customtkinter multiplie x et y par le zoom de Windows (125 %, 150 %...),
        donc on divise d'abord par ce zoom pour tomber pile sous la souris.
        """
        zoom = widget._get_widget_scaling()
        x = (x_root - self.winfo_rootx() + decalage_x) / zoom
        y = (y_root - self.winfo_rooty() + decalage_y) / zoom
        widget.place(x=x, y=y)
        widget.lift()

    def menu_deplacer(self, event, joueur):
        """Clic droit sur un joueur : petit menu "Déplacer vers..." avec une ligne par poule."""
        self.fermer_menu()
        source = self.tournoi.recup_poule_du_joueur(joueur)

        menu = ctk.CTkFrame(self, border_width=1, border_color="gray40", corner_radius=8)
        ctk.CTkLabel(menu, text="Déplacer " + joueur.nom_complet + " vers :",
                     text_color="gray70").pack(anchor="w", padx=12, pady=(8, 4))

        # Avec beaucoup de poules, la liste a sa propre barre de défilement
        autres = [poule for poule in self.tournoi.poules if poule is not source]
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

        ctk.CTkButton(menu, text="Annuler", fg_color="gray30", hover_color="gray25",
                      height=30, command=self.fermer_menu).pack(fill="x", padx=12, pady=(4, 10))

        self.menu_popup = menu
        self._placer_sur_fenetre(menu, event.x_root, event.y_root, 4, 4)

        # Si le menu dépasse de la fenêtre, on le remonte / décale vers la gauche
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

    def fermer_menu(self, event=None):
        if self.menu_popup is not None:
            self.menu_popup.destroy()
            self.menu_popup = None

    def _clic_hors_menu(self, event):
        """Un clic gauche en dehors du menu le ferme."""
        if self.menu_popup is None:
            return
        widget = event.widget
        if isinstance(widget, str):
            try:
                widget = self.nametowidget(widget)
            except Exception:
                widget = None
        while widget is not None:
            if widget is self.menu_popup:
                return
            widget = getattr(widget, "master", None)
        self.fermer_menu()

    def deplacer_joueur(self, joueur, nom_poule_cible):
        """Déplace le joueur dans le tournoi puis réaffiche les poules, les matchs et le classement."""
        try:
            self.tournoi.deplacer_joueur(joueur, nom_poule_cible)
            self.rafraichir_vues()
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))
            
            
    def afficher_matchs(self):
        for widget in self.zone_matchs.winfo_children():
            widget.destroy()
        self.cases_scores = []

        est_orga = self.utilisateur.est_organisateur()

        for match in self.tournoi.recup_tous_les_matchs():
            carte = ctk.CTkFrame(self.zone_matchs)
            carte.pack(fill="x", pady=6, padx=5)

            # Ligne 1 : poule, noms des joueurs et score en sets si le match est fini
            ligne_haut = ctk.CTkFrame(carte, fg_color="transparent")
            ligne_haut.pack(fill="x", padx=8, pady=(6, 2))

            score_global = f"{match.score1} - {match.score2}" if match.est_termine else "vs"
            ctk.CTkLabel(ligne_haut, text=f"[{match.poule}]", width=75, anchor="w").pack(side="left")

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

            verrouille = match.est_termine and not est_orga
            label_statut = ctk.CTkLabel(
                ligne_haut,
                text="Validé" if verrouille else "",
                text_color="gray"
            )
            label_statut.pack(side="right", padx=8)

            # Ligne 2 : les 5 sets possibles (les sets non joues restent vides)
            ligne_sets = ctk.CTkFrame(carte, fg_color="transparent")
            ligne_sets.pack(fill="x", padx=8, pady=(2, 8))

            champs_sets = []
            for i in range(5):
                ctk.CTkLabel(ligne_sets, text=f"S{i + 1}:").pack(side="left", padx=(8, 2))

                case_1 = ctk.CTkEntry(ligne_sets, width=38, justify="center")
                case_2 = ctk.CTkEntry(ligne_sets, width=38, justify="center")

                # si le match a deja des sets en memoire, on les reaffiche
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
            btn_valider.pack(side="right", padx=8)

            self.cases_scores.append((match, champs_sets))

    def assigner_table_match(self, match, entry_table):
        texte = entry_table.get().strip()
        try:
            numero = int(texte)
            self.gestion_tables.attribuer_match(numero, match)
            messagebox.showinfo("Table assignée", f"Match placé sur la table {numero}.")
        except PaiementRequisError as erreur:
            messagebox.showwarning("Accès table bloqué", str(erreur))
        except ValueError as erreur:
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

    def sauvegarder_un_match(self, match, champs_sets, label_match, label_statut, btn_valider):
        try:
            sets_saisis = self._lire_sets(champs_sets)
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            match.definir_score(sets_saisis, self.utilisateur)


            # on met juste a jour la carte de ce match sans effacer les autres
            label_match.configure(
                text=f"{match.joueur1.nom_complet}   {match.score1} - {match.score2}   {match.joueur2.nom_complet}"
            )

            # si c'est le comite, on bloque les cases du match qu'il vient de valider
            if not self.utilisateur.est_organisateur():
                for case_1, case_2 in champs_sets:
                    case_1.configure(state="disabled")
                    case_2.configure(state="disabled")
                btn_valider.configure(state="disabled")
                label_statut.configure(text="Validé")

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
            if match.est_termine and not est_orga:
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
                if match.est_termine and not est_orga:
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
            # si des matchs avant l'erreur ont deja ete sauves, on met quand meme le classement a jour
            if nb_enregistres > 0:
                self.afficher_classement()
            nom_match = f"{match_actuel.joueur1.nom_complet} vs {match_actuel.joueur2.nom_complet}"
            messagebox.showerror("Erreur de saisie", f"{nom_match} :\n{erreur}")

    def afficher_classement(self):
        resultat = self.tournoi.determiner_classement_complet()
        self.zone_classement.delete("1.0", "end")
        self.zone_classement.insert("end", resultat)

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

    # Phase Finale 

    def generer_phase_finale(self):
        try:
            self.tournoi.generer_phase_finale()
            self.afficher_phase_finale()
            messagebox.showinfo("Succès", "La phase finale a été générée !")
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def afficher_phase_finale(self):
        # On vide d'abord l'affichage precedent
        for widget in self.zone_phase_finale.winfo_children():
            widget.destroy()

        phase = self.tournoi.phase_finale
        if phase is None:
            self.label_champion.configure(text="")
            ctk.CTkLabel(
                self.zone_phase_finale,
                text="Terminez tous les matchs de poule puis générez la phase finale.",
                text_color="gray60"
            ).pack(pady=20)
            return

        # Affiche le vainqueur en haut si la finale est terminee
        champion = phase.get_vainqueur_tournoi()
        if champion is not None:
            self.label_champion.configure(text=f"Vainqueur du tournoi : {champion.nom_complet}")
        else:
            self.label_champion.configure(text="")

        est_orga = self.utilisateur.est_organisateur()

        # On affiche chaque tour l'un en dessous de l'autre (1/8, 1/4, Demi, Finale)
        for index_tour, tour in enumerate(phase.tours):
            ctk.CTkLabel(
                self.zone_phase_finale,
                text=phase.noms_tours[index_tour],
                font=ctk.CTkFont(size=16, weight="bold")
            ).pack(anchor="w", padx=10, pady=(15, 5))

            for index_match, case_match in enumerate(tour):
                carte = ctk.CTkFrame(self.zone_phase_finale)
                carte.pack(fill="x", pady=5, padx=10)

                # cas: joueur exempte (BYE)
                if case_match.est_bye:
                    ctk.CTkLabel(
                        carte,
                        text=f"{case_match.joueur1.nom_complet}   —   BYE (Qualifié d'office)",
                        text_color="#4ea8de",
                        font=ctk.CTkFont(weight="bold")
                    ).pack(anchor="w", padx=12, pady=10)
                    continue

                # cas: un ou les deux joueurs viennent d'un match pas encore fini
                if case_match.match is None:
                    ctk.CTkLabel(
                        carte,
                        text=str(case_match),
                        text_color="gray60"
                    ).pack(anchor="w", padx=12, pady=10)
                    continue

                # cas: vrai match jouable (meme principe que l'onglet 3)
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

                if verrouille:
                    ctk.CTkLabel(ligne_haut, text="Validé", text_color="gray").pack(side="right", padx=8)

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

            self.tournoi.phase_finale.enregistrer_score(
                index_tour, index_match, sets_saisis, self.utilisateur
            )
            # On redessine tout l'arbre pour voir le gagnant apparaitre au tour suivant
            self.afficher_phase_finale()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

if __name__ == "__main__":
    app = InterfaceTournoi()
    app.mainloop()