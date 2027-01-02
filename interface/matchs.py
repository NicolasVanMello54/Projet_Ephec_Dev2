import customtkinter as ctk
from interface import style
from tkinter import filedialog, messagebox
from libs.exceptions import PermissionRefuseeError, PaiementRequisError
from interface.cartes import CarteMatch
from interface.demo import scores_aleatoires
from libs.gestion_excel import GestionExcel


class Matchs(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.cartes = []
        self.brouillons = {}
        self.toutes_les_cartes = []
        self.poule_affichee = {}
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        est_orga = self.app.utilisateur.est_organisateur()
        self.barre_actions = ctk.CTkFrame(self)
        self.label_poule = ctk.CTkLabel(self.barre_actions, text="Poule :")
        self.choix_poule = ctk.CTkOptionMenu(self.barre_actions, values=["-"], width=145, command=self._changer_poule_affichee)
        self.btn_enregistrer = ctk.CTkButton(self.barre_actions, text="Enregistrer cette poule", command=self.sauvegarder_scores)
        self.btn_test = ctk.CTkButton(self.barre_actions, text="Scores aléatoires (Test)", fg_color=style.SECONDAIRE, command=self.remplir_scores_test)
        if not est_orga:
            self.btn_test.configure(state="disabled")
        self.btn_feuilles = ctk.CTkButton(self.barre_actions, text="Feuilles de match", width=120, fg_color=style.EXPORT,
                                          command=self.imprimer_feuilles_match)
        self.fenetre_tables = None
        self.btn_tables = ctk.CTkButton(self.barre_actions, text="Voir les tables", width=105,
                                        command=self.voir_tables)
        self.zone_matchs = ctk.CTkScrollableFrame(self)
        self.label_aucun_match = ctk.CTkLabel(self.zone_matchs, text="", text_color="gray60")

    def placer_widgets(self):
        self.barre_actions.pack(fill="x", padx=style.MARGE, pady=style.MARGE)
        self.label_poule.pack(side="left", padx=(10, 4), pady=10)
        self.choix_poule.pack(side="left", padx=4, pady=10)
        self.btn_enregistrer.pack(side="right", padx=style.MARGE, pady=style.MARGE)
        self.btn_test.pack(side="right", padx=5, pady=10)
        self.btn_feuilles.pack(side="right", padx=5, pady=10)
        self.btn_tables.pack(side="left", padx=5, pady=10)
        self.zone_matchs.pack(fill="both", expand=True, padx=style.MARGE, pady=style.MARGE)

    def voir_tables(self):
        if self.fenetre_tables is not None and self.fenetre_tables.winfo_exists():
            self.fenetre_tables.deiconify()
            self.fenetre_tables.lift()
            return

        fenetre = ctk.CTkToplevel(self)
        self.fenetre_tables = fenetre
        fenetre.title("Disponibilité des tables")
        fenetre.resizable(False, False)
        compteur = ctk.CTkLabel(fenetre, text="", font=("Segoe UI", 18, "bold"))
        compteur.grid(row=0, column=0, columnspan=4, pady=12)

        cases = {}
        for i, numero in enumerate(sorted(self.app.tournoi.gestion_tables.tables)):
            case = ctk.CTkLabel(fenetre, width=170, height=88, corner_radius=8, text_color="white",
                                font=("Segoe UI", 13, "bold"), wraplength=158)
            case.grid(row=1 + i // 4, column=i % 4, padx=5, pady=5, sticky="nsew")
            cases[numero] = case

        def actualiser_tables():
            if not fenetre.winfo_exists():
                return
            tables = self.app.tournoi.gestion_tables.tables
            libres = 0
            for numero, match in tables.items():
                if match is None:
                    libres += 1
                    cases[numero].configure(text=f"Table {numero}\nLibre", fg_color="#17634c")
                else:
                    noms = f"{match.joueur1.nom_complet}\n{match.joueur2.nom_complet}"
                    cases[numero].configure(text=f"Table {numero} · Occupée\n{noms}", fg_color="#923842")
            compteur.configure(text=f"Tables libres : {libres} / {len(tables)}")
            self.app.after(1000, actualiser_tables)

        actualiser_tables()

    def _changer_poule_affichee(self, nom_poule):
        self.poule_affichee[self.app.nom_tableau_actif] = nom_poule
        self.actualiser()

    def actualiser(self):
        """Affiche la poule choisie en réutilisant les mêmes cartes pour toutes les poules."""
        tableau = self.app.tableau_actif()
        noms_poules = [poule.nom for poule in tableau.poules]

        if len(noms_poules) == 0:
            self.afficher_matchs([])
            self.choix_poule.configure(values=["-"])
            self.choix_poule.set("-")
            self.label_aucun_match.configure(text=f"Aucun match généré pour {tableau.nom}.")
            self.label_aucun_match.pack(pady=20)
            return

        self.label_aucun_match.pack_forget()
        nom_poule = self.poule_affichee.get(tableau.nom)
        if nom_poule not in noms_poules:
            nom_poule = noms_poules[0]
            self.poule_affichee[tableau.nom] = nom_poule
        self.choix_poule.configure(values=noms_poules)
        self.choix_poule.set(nom_poule)
        self.afficher_matchs(tableau.recup_poule(nom_poule).matchs)

    def afficher_matchs(self, matchs):
        """Montre une carte par match : les cartes déjà créées changent juste de match, les autres sont cachées."""
        while len(self.toutes_les_cartes) < len(matchs):
            carte = CarteMatch(self.zone_matchs, self, matchs[len(self.toutes_les_cartes)])
            self.toutes_les_cartes.append(carte)
        for carte, match in zip(self.toutes_les_cartes, matchs):
            if carte.match is match:
                carte.rafraichir()
            else:
                carte.afficher(match)
            if carte.winfo_manager() == "":
                carte.pack(fill="x", pady=6, padx=5)
        for carte in self.toutes_les_cartes[len(matchs):]:
            carte.garder_saisie()
            carte.pack_forget()
        self.cartes = self.toutes_les_cartes[:len(matchs)]

    def liberer_tables(self, cartes):
        for carte in cartes:
            if carte.match.est_termine:
                self.app.tournoi.gestion_appels.appels.pop(carte.match.identifiant, None)
            if self.app.accueil.liberer_table(carte.match) is not None:
                carte.case_table.delete(0, "end")

    def imprimer_feuilles_match(self, phase_finale=False):
        """EF-08.1 : feuilles des matchs pas encore joués du tableau affiché (poules ou phase finale)."""
        tableau = self.app.tableau_actif()
        feuilles = self.app.accueil.feuilles_de_match(tableau, phase_finale)
        partie = "phase finale" if phase_finale else "poules"
        if len(feuilles) == 0:
            messagebox.showinfo("Feuilles de match", f"Aucun match à jouer en {partie} dans {tableau.nom}.")
            return
        nom_fichier = f"feuilles_{tableau.nom}_{partie.replace(' ', '_')}.xlsx"
        chemin = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Fichier Excel", "*.xlsx")],
                                              initialfile=nom_fichier)
        if chemin == "":
            return
        try:
            GestionExcel.generer_feuilles_imprimables(feuilles, chemin)
        except OSError as erreur:
            messagebox.showerror("Feuilles de match", f"Fichier impossible à écrire (ouvert dans Excel ?)\n{erreur}")
            return
        messagebox.showinfo("Feuilles de match", f"{len(feuilles)} feuille(s) prêtes à imprimer :\n{chemin}")

    def appeler(self, carte):
        appels = self.app.tournoi.gestion_appels
        try:
            if carte.match.identifiant in appels.appels:
                appels.enregistrer_deuxieme_appel(carte.match, self.app.utilisateur)
            else:
                appels.enregistrer_premier_appel(carte.match, self.app.utilisateur)
            self.app.sauvegarder_donnees()
            carte.garder_saisie()
            carte.actualiser()
            if carte.match in self.brouillons:
                carte.ecrire_sets(self.brouillons.pop(carte.match))
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Appel", str(erreur))

    def declarer_forfait_match(self, carte, joueur_absent):
        try:
            self.app.tournoi.gestion_appels.declarer_forfait(carte.match, joueur_absent, self.app.utilisateur)
            if carte.match.phase != "Poule":
                self.app.tableau_actif().phase_finale.mettre_a_jour_progression()
            carte.actualiser()
            self.liberer_tables([carte])
            self.app.sauvegarder_donnees()
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def assigner_table_match(self, carte):
        texte = carte.case_table.get().strip()
        try:
            numero = int(texte)
            self.app.tournoi.gestion_tables.attribuer_match(numero, carte.match, self.app.utilisateur)
            if not self.app.sauvegarder_donnees():
                return
            messagebox.showinfo("Table assignée", f"Match placé sur la table {numero}.")
        except PaiementRequisError as erreur:
            messagebox.showwarning("Accès table bloqué", str(erreur))
        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def sauvegarder_un_match(self, carte):
        match = carte.match
        try:
            sets_saisis = carte.lire_sets()
            if len(sets_saisis) == 0:
                messagebox.showwarning("Attention", "Entrez au moins 3 sets pour ce match.")
                return

            if sets_saisis == match.scores_sets:
                return
            match.definir_score(sets_saisis, self.app.utilisateur)
            carte.actualiser()
            self.liberer_tables([carte])
            self.app.sauvegarder_donnees()

        except (PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror(
                "Erreur",
                f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet} :\n{erreur}"
            )

    def remplir_scores_test(self):
        if len(self.cartes) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules dans l'onglet 2.")
            return

        for carte in self.cartes:
            if not carte.est_modifiable():
                continue

            carte.ecrire_sets(scores_aleatoires())

    def sauvegarder_scores(self):
        """Enregistre tous les matchs de la poule affichée."""
        if len(self.cartes) == 0:
            messagebox.showwarning("Attention", "Générez d'abord les poules.")
            return

        nb_enregistres = 0
        carte_actuelle = None

        try:
            for carte in self.cartes:
                carte_actuelle = carte
                if not carte.est_modifiable():
                    continue

                sets_saisis = carte.lire_sets()
                if len(sets_saisis) == 0:
                    continue

                if sets_saisis == carte.match.scores_sets:
                    continue
                carte.match.definir_score(sets_saisis, self.app.utilisateur)
                carte.actualiser()
                nb_enregistres += 1

            if nb_enregistres == 0:
                messagebox.showinfo("Info", "Aucun score à enregistrer.")
                return

            self.liberer_tables(self.cartes)
            if not self.app.sauvegarder_donnees():
                return
            messagebox.showinfo("Succès", f"{nb_enregistres} match(s) enregistré(s) !")

        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
        except ValueError as erreur:
            if nb_enregistres > 0:
                self.liberer_tables(self.cartes)
                self.app.sauvegarder_donnees()
            match = carte_actuelle.match
            nom_match = f"{match.joueur1.nom_complet} vs {match.joueur2.nom_complet}"
            messagebox.showerror("Erreur de saisie", f"{nom_match} :\n{erreur}")
