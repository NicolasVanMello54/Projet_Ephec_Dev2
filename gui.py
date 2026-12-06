import random
from tkinter import filedialog, messagebox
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
        self.geometry("1100x700")
        self.minsize(850, 600)

        self.fichier_joueurs = "data/joueurs.xlsx"
        self.auth = GestionAuth()
        self.utilisateur = None
        self.tournoi = Tournoi()
        self.cases_scores = []

        # On commence toujours par l'écran de connexion (EF-01.1)
        self.creer_ecran_connexion()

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

        # Réaffiche les données si un autre profil avait déjà chargé le tournoi
        self.rafraichir_vues()

    def rafraichir_vues(self):
        """Réaffiche les joueurs, poules, matchs et classement déjà en mémoire."""
        joueurs = self.tournoi.recup_tous_les_joueurs()
        if len(joueurs) > 0:
            self.zone_joueurs.delete("1.0", "end")
            self.zone_joueurs.insert("end", str(len(joueurs)) + " joueur(s) inscrit(s) :\n\n")
            for j in joueurs:
                ligne = "- " + j.nom_complet + " | Licence : " + str(j.numero_de_licence) + " | Club : " + str(j.club) + " | Classement : " + str(j.classement) + "\n"
                self.zone_joueurs.insert("end", ligne)

        self.dessiner_poules()
        if len(self.tournoi.poules) > 0:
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
            ligne = ctk.CTkFrame(self.zone_matchs)
            ligne.pack(fill="x", pady=4, padx=5)

            ctk.CTkLabel(ligne, text="[" + match.poule + "]", width=80).pack(side="left", padx=5)
            ctk.CTkLabel(ligne, text=match.joueur1.nom_complet, width=170, anchor="e").pack(side="left", padx=5)

            val1 = str(match.score1) if match.score1 is not None else "0"
            val2 = str(match.score2) if match.score2 is not None else "0"

            case_1 = ctk.CTkEntry(ligne, width=45, justify="center")
            case_1.insert(0, val1)
            case_1.pack(side="left", padx=5)

            ctk.CTkLabel(ligne, text="-").pack(side="left")

            case_2 = ctk.CTkEntry(ligne, width=45, justify="center")
            case_2.insert(0, val2)
            case_2.pack(side="left", padx=5)

            ctk.CTkLabel(ligne, text=match.joueur2.nom_complet, width=170, anchor="w").pack(side="left", padx=5)

            # CA-06.2 / CA-01.2 : Un match validé est verrouillé pour le profil Comité
            if match.est_termine and not est_orga:
                case_1.configure(state="disabled")
                case_2.configure(state="disabled")
                ctk.CTkLabel(ligne, text="Validé", text_color="gray").pack(side="left", padx=8)

            self.cases_scores.append((match, case_1, case_2))

    def remplir_scores_test(self):
        if len(self.cases_scores) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules dans l'onglet 2.")
            return

        scores_possibles = [(3, 0), (3, 1), (3, 2), (0, 3), (1, 3), (2, 3)]
        for match, case_1, case_2 in self.cases_scores:
            choix = random.choice(scores_possibles)
            case_1.delete(0, "end")
            case_1.insert(0, str(choix[0]))
            case_2.delete(0, "end")
            case_2.insert(0, str(choix[1]))

    def sauvegarder_scores(self):
        if len(self.cases_scores) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules.")
            return

        try:
            for match, case_1, case_2 in self.cases_scores:
                s1 = int(case_1.get())
                s2 = int(case_2.get())
                match.definir_score(s1, s2, self.utilisateur)

            # On rafraîchit pour verrouiller les matchs nouvellement validés si c'est le comité
            self.afficher_matchs()
            self.afficher_classement()
            messagebox.showinfo("Succès", "Scores enregistrés et classement mis à jour !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except ValueError as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def afficher_classement(self):
        resultat = self.tournoi.determiner_classement_complet()
        self.zone_classement.delete("1.0", "end")
        self.zone_classement.insert("end", resultat)

    def exporter_excel(self):
        matchs = self.tournoi.recup_tous_les_matchs()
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


if __name__ == "__main__":
    app = InterfaceTournoi()
    app.mainloop()