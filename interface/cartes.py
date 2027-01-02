import customtkinter as ctk
from interface import style


class CartePoule(ctk.CTkFrame):
    def __init__(self, parent, page, poule):
        super().__init__(parent, corner_radius=10, fg_color=style.COULEUR_CARTE)
        titre = f"{poule.nom} ({len(poule.joueurs)} joueurs)"
        ctk.CTkLabel(self, text=titre, font=ctk.CTkFont(size=15, weight="bold")).pack(pady=8)
        est_orga = page.app.utilisateur.est_organisateur()
        abandons = poule.joueurs_abandonnes

        for joueur in poule.joueurs:
            suffixe = " [Abandon]" if joueur.numero_de_licence in abandons else ""

            bloc = ctk.CTkLabel(
                self,
                text=joueur.nom_complet + suffixe + "\n" + str(joueur.club) + " - " + str(joueur.classement),
                corner_radius=6, fg_color=style.COULEUR_JOUEUR,
                padx=8, pady=6, justify="left", anchor="w", wraplength=190
            )
            bloc.pack(pady=3, padx=8, fill="x")

            if est_orga:
                bloc.bind("<Button-3>", lambda e, j=joueur: page.menu_deplacer(j))
                bloc.bind("<Button-2>", lambda e, j=joueur: page.menu_deplacer(j))


class CarteMatch(ctk.CTkFrame):
    def __init__(self, parent, page, match, avec_table=True):
        super().__init__(parent)
        self.page = page
        self.app = page.app
        self.match = match
        self.avec_table = avec_table

        ligne_haut = ctk.CTkFrame(self, fg_color="transparent")
        ligne_haut.pack(fill="x", padx=8, pady=(6, 2))

        self.label_poule = None
        if avec_table:
            self.label_poule = ctk.CTkLabel(ligne_haut, text=f"[{match.poule}]", anchor="w")
            self.label_poule.pack(side="left")

        self.label_match = ctk.CTkLabel(ligne_haut, text="", font=ctk.CTkFont(weight="bold"))
        self.label_match.pack(side="left", padx=10)

        self.case_table = None
        if avec_table:
            self.case_table = ctk.CTkEntry(ligne_haut, width=45, justify="center", placeholder_text="T°")
            self.case_table.pack(side="left", padx=(10, 4))
            ctk.CTkButton(ligne_haut, text="Table", width=60,
                          command=lambda: page.assigner_table_match(self)).pack(side="left", padx=4)

        self.label_statut = ctk.CTkLabel(ligne_haut, text="", text_color=style.SECONDAIRE)
        self.label_statut.pack(side="right", padx=8)

        self.ligne_sets = ctk.CTkFrame(self, fg_color="transparent")
        self.ligne_sets.pack(fill="x", padx=8, pady=(2, 8))

        self.champs_sets = []
        for i in range(5):
            ctk.CTkLabel(self.ligne_sets, text=f"S{i + 1}:").pack(side="left", padx=(8, 2))
            case_1 = ctk.CTkEntry(self.ligne_sets, width=34, justify="center")
            case_1.pack(side="left", padx=2)
            ctk.CTkLabel(self.ligne_sets, text="-").pack(side="left")
            case_2 = ctk.CTkEntry(self.ligne_sets, width=34, justify="center")
            case_2.pack(side="left", padx=2)
            for champ in (case_1, case_2):
                champ.bind("<Return>", self.valider)
                champ.bind("<KP_Enter>", self.valider)
            self.champs_sets.append((case_1, case_2))

        self.btn_valider = ctk.CTkButton(self.ligne_sets, text="Valider", width=70,
                                         command=self.valider)
        self.btn_valider.pack(side="left", padx=8)

        if avec_table:
            actions = ctk.CTkFrame(self, fg_color="transparent", height=1)
            actions.pack(fill="x", padx=8, pady=(0, 6))
            self.btn_appel = ctk.CTkButton(actions, text="1er appel", width=90,
                                           command=lambda: page.appeler(self))
            self.btn_forfait_2 = ctk.CTkButton(
                actions, text="Forfait J2", width=75, fg_color=style.FORFAIT,
                command=lambda: page.declarer_forfait_match(self, self.match.joueur2))
            self.btn_forfait_1 = ctk.CTkButton(
                actions, text="Forfait J1", width=75, fg_color=style.FORFAIT,
                command=lambda: page.declarer_forfait_match(self, self.match.joueur1))

        self.actualiser()

        if match in page.brouillons and self.est_modifiable():
            self.ecrire_sets(page.brouillons.pop(match))

    def valider(self, event=None):
        if self.est_modifiable():
            self.page.sauvegarder_un_match(self)

    def etat(self):
        match = self.match
        table = None
        if self.case_table is not None:
            table = self.app.tournoi.gestion_tables.recuperer_table_match(match)
        return match.est_termine, match.est_annule, tuple(match.scores_sets), table, match.verrouille

    def rafraichir(self):
        """Met la carte à jour seulement si son match a changé : garde ce qui est en train d'être tapé."""
        etat = self.etat()
        if etat[:3] != self.etat_affiche[:3] or etat[4] != self.etat_affiche[4]:
            self.actualiser()
        elif etat[3] != self.etat_affiche[3]:
            self.case_table.delete(0, "end")
            if etat[3] is not None:
                self.case_table.insert(0, str(etat[3]))
            self.etat_affiche = etat

    def afficher(self, match):
        """Réutilise la carte pour un autre match (plus rapide que de recréer tous ses champs)."""
        self.garder_saisie()
        self.match = match
        if self.label_poule is not None:
            self.label_poule.configure(text=f"[{match.poule}]")
        if self.case_table is not None:
            self.case_table.delete(0, "end")
        self.actualiser()
        if match in self.page.brouillons and self.est_modifiable():
            self.ecrire_sets(self.page.brouillons.pop(match))

    def garder_saisie(self):
        """Conserve aussi les sets incomplets quand on change de poule."""
        if self.est_modifiable():
            saisie = [(a.get(), b.get()) for a, b in self.champs_sets]
            if saisie != self.saisie_initiale:
                self.page.brouillons[self.match] = saisie

    def lire_sets(self):
        # lit les cases d'un match et renvoie une liste de tuples [(p1, p2), ...]
        sets_saisis = []
        for i, (case_1, case_2) in enumerate(self.champs_sets, start=1):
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

    def ecrire_sets(self, sets):
        """Remplit les cases avec une liste [(points1, points2), ...] (le reste est vidé)."""
        for i, (case_1, case_2) in enumerate(self.champs_sets):
            for case, index in ((case_1, 0), (case_2, 1)):
                case.configure(state="normal")
                case.delete(0, "end")
                if i < len(sets):
                    case.insert(0, str(sets[i][index]))

    def est_modifiable(self):
        match = self.match
        return not (match.verrouille or match.est_annule or (match.est_termine and not self.app.utilisateur.est_organisateur()))

    def actualiser(self):
        """Recopie l'état du match dans les widgets existants, sans en recréer."""
        match = self.match
        est_orga = self.app.utilisateur.est_organisateur()

        score = f"{match.score1} - {match.score2}" if match.est_termine and not match.est_annule else "vs"
        self.label_match.configure(text=f"{match.joueur1.nom_complet}   {score}   {match.joueur2.nom_complet}")
        self.label_statut.configure(text=match.statut)

        self.ecrire_sets([(s.point1, s.point2) for s in match.sets])
        self.saisie_initiale = [(a.get(), b.get()) for a, b in self.champs_sets]
        self.etat_affiche = self.etat()
        etat = "normal" if self.est_modifiable() else "disabled"
        for a, b in self.champs_sets:
            a.configure(state=etat)
            b.configure(state=etat)
        self.btn_valider.configure(state=etat)

        if self.case_table is not None:
            numero = self.app.tournoi.gestion_tables.recuperer_table_match(match)
            if numero is not None and self.case_table.get().strip() != str(numero):
                self.case_table.delete(0, "end")
                self.case_table.insert(0, str(numero))

        if not self.avec_table:
            return
        if est_orga and not match.est_termine and not match.est_annule:
            appels = self.app.tournoi.gestion_appels.appels.get(match.identifiant)
            if not appels:
                self.btn_appel.configure(text="1er appel", state="normal")
            elif not appels["deuxieme_appel"]:
                self.btn_appel.configure(text="2e appel", state="normal")
            else:
                self.btn_appel.configure(text="2 appels faits", state="disabled")
            self.btn_appel.pack(side="left", padx=3)
            self.btn_forfait_2.pack(side="right", padx=3)
            self.btn_forfait_1.pack(side="right", padx=3)
        else:
            self.btn_appel.pack_forget()
            self.btn_forfait_1.pack_forget()
            self.btn_forfait_2.pack_forget()


class CarteMatchFinale(CarteMatch):
    """Carte d'un match du tableau final : mêmes actions que dans les poules."""

    def __init__(self, parent, page, match, index_tour, index_match):
        super().__init__(parent, page, match, avec_table=True)
        self.index_tour = index_tour
        self.index_match = index_match
