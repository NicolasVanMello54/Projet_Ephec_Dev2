# fichier pour l'actualisation des cartes des poules
#chaque poule est créé une seule fois et est actualisé après quand on y ajoute des modifications


import customtkinter as ctk

class CartePoule(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=10, fg_color=app.COULEUR_CARTE, border_width=2, border_color=app.COULEUR_CARTE)
        
        #initialisation des variables
        self.app = app
        self.poule = None
        self._signature = None
        self._blocs_joueurs = []
        
        self.titre = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=15, weight="bold"))
        self.titre.pack(pady=(10, 6), padx=10)
        self.zone_joueurs = ctk.CTkFrame(self, fg_color="transparent")
        self.zone_joueurs.pack(fill="x", pady=(0, 6))
        
    def _calculer_signature(self, poule):
        # si rien ne change dans la poule, on ne refait pas l'affichage
        
        abandons = poule.joueurs_abandonnes
        joueurs = tuple(
            (
                id(j),
                j.numero_de_licence in abandons,
                j.club, 
                j.classement
            ) 
            for j in poule.joueurs
        )
        
        return joueurs, self.app.utilisateur.est_organisateur()
    
    
    def actualiser(self, poule):
        # Mise à jour de la carte: seuls les joueurs sont recrées et seulement s'ils ont changé
        self.poule = poule
        self.titre.configure(text=poule.nom + "  (" + str(len(poule.joueurs)) + " joueurs)")
        
        signature = self._calculer_signature(poule)
        
        if signature == self._signature:
            return 
        self._signature = signature
        
        
        for bloc in self._blocs_joueurs:
            # on ne detruit que le bloc dans lequel on se trouve
            bloc.destroy()
        self._blocs_joueurs = []
        
        est_orga = self.app.utilisateur.est_organisateur()
        abandons = poule.joueurs_abandonnes

        for joueur in poule.joueurs:
            suffixe = " [Abandon]" if joueur.numero_de_licence in abandons else ""
            
            bloc = ctk.CTkLabel(
                self.zone_joueurs,
                text=joueur.nom_complet + suffixe + "\n" + str(joueur.club) + " - " + str(joueur.classement),
                corner_radius=6, fg_color=self.app.COULEUR_JOUEUR,
                padx=8, pady=6, justify="left", anchor="w", wraplength=190
            )
            bloc.pack(pady=3, padx=8, fill="x")
            
            if est_orga:
                bloc.bind("<Button-3>", lambda e, j = joueur: self.app.menu_deplacer(e, j))
                bloc.bind("<Button-2>", lambda e, j = joueur: self.app.menu_deplacer(e, j))
            self._blocs_joueurs.append(bloc)
            
            
class CarteMatch(ctk.CTkFrame):
    """Carte d'un match : joueurs, score, cases des 5 sets et boutons."""

    def __init__(self, parent, app, match, avec_table=True, on_valider=None):
        super().__init__(parent)
        self.app = app
        self.match = match
        self.avec_table = avec_table
        self._on_valider = on_valider if on_valider is not None else app.sauvegarder_un_match
        self._signature = None
        self._forfaits_visibles = False
        self._signature = None
        self._forfaits_visibles = False
        self._etat = None

        ligne_haut = ctk.CTkFrame(self, fg_color="transparent")
        ligne_haut.pack(fill="x", padx=8, pady=(6, 2))
        
        # Je garde la label dans une table pour pouvoir changer son texte quand la carte recoit un match d'une autre poule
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
                          command=lambda: app.assigner_table_match(self)).pack(side="left", padx=4)

        self.label_statut = ctk.CTkLabel(ligne_haut, text="", text_color="gray")
        self.label_statut.pack(side="right", padx=8)

        self.ligne_sets = ctk.CTkFrame(self, fg_color="transparent")
        self.ligne_sets.pack(fill="x", padx=8, pady=(2, 8))

        self.champs_sets = []
        for i in range(5):
            ctk.CTkLabel(self.ligne_sets, text=f"S{i + 1}:").pack(side="left", padx=(8, 2))
            case_1 = ctk.CTkEntry(self.ligne_sets, width=38, justify="center")
            case_1.pack(side="left", padx=2)
            ctk.CTkLabel(self.ligne_sets, text="-").pack(side="left")
            case_2 = ctk.CTkEntry(self.ligne_sets, width=38, justify="center")
            case_2.pack(side="left", padx=2)
            self.champs_sets.append((case_1, case_2))

        self.btn_valider = ctk.CTkButton(self.ligne_sets, text="Valider", width=70,
                                         command=lambda: self._on_valider(self))
        self.btn_valider.pack(side="right", padx=6)

        self.btn_forfait_2 = ctk.CTkButton(
            self.ligne_sets, text="Forfait J2", width=75, fg_color="#c0392b",
            command=lambda: app.declarer_forfait_match(self, self.match.joueur2))
        self.btn_forfait_1 = ctk.CTkButton(
            self.ligne_sets, text="Forfait J1", width=75, fg_color="#c0392b",
            command=lambda: app.declarer_forfait_match(self, self.match.joueur1))

        self.actualiser()
        
    def changer_match(self, match):
        #reutiliser la même carte pour un autre match, ie on change le contenu de la carte sans recreer le widget pour cet element
        
        if match is self.match:
            self.actualiser()
            return 
        self.match = match
        self._signature = None
        if self.label_poule is not None:
            self.label_poule.configure(text=f"[{match.poule}]")
        if self.case_table is not None:
            self.case_table.delete(0, "end")
            
        self.actualiser()

    def lire_sets(self):
        """Lit les cases et renvoie [(points1, points2), ...] (la lecture est faite par gui.py)."""
        return self.app._lire_sets(self.champs_sets)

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
        return not (match.est_annule or (match.est_termine and not self.app.utilisateur.est_organisateur()))

    def actualiser(self):
        """Recopie l'état du match dans les widgets existants, sans en recréer."""
        match = self.match
        est_orga = self.app.utilisateur.est_organisateur()

        score = f"{match.score1} - {match.score2}" if match.est_termine and not match.est_annule else "vs"
        self.label_match.configure(text=f"{match.joueur1.nom_complet}   {score}   {match.joueur2.nom_complet}")
        self.label_statut.configure(text=match.statut)

        # On ne réécrit les cases que si le match a changé : sinon on garderait les saisies en cours
        signature = (match.statut, tuple((s.point1, s.point2) for s in match.sets))
        if signature != self._signature:
            self._signature = signature
            self.ecrire_sets([(s.point1, s.point2) for s in match.sets])
            self._etat = None

                # On ne touche aux 11 widgets que si l'état change (configure redessine le widget)
        etat = "normal" if self.est_modifiable() else "disabled"
        if etat != self._etat:
            self._etat = etat
            for case_1, case_2 in self.champs_sets:
                case_1.configure(state=etat)
                case_2.configure(state=etat)
            self.btn_valider.configure(state=etat)

        if self.case_table is not None:
            numero = self.app.tournoi.gestion_tables.recuperer_table_match(match)
            if numero is not None and self.case_table.get().strip() != str(numero):
                self.case_table.delete(0, "end")
                self.case_table.insert(0, str(numero))

        forfaits = self.avec_table and est_orga and not match.est_termine and not match.est_annule
        if forfaits and not self._forfaits_visibles:
            self.btn_forfait_2.pack(side="right", padx=3)
            self.btn_forfait_1.pack(side="right", padx=3)
        elif not forfaits and self._forfaits_visibles:
            self.btn_forfait_1.pack_forget()
            self.btn_forfait_2.pack_forget()
        self._forfaits_visibles = forfaits