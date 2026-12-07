"""
Gestion de la phase finale a elimination directe (F-07).
Respecte les regles RM-07, RM-08, RM-09 et RM-10.
"""

from libs.match import Match


class MatchTableau:
    """
    Represente une case dans l'arbre final.
    Ca peut etre :
    - un BYE (le joueur1 passe direct au tour suivant)
    - un vrai Match (quand les 2 joueurs sont connus)
    - une case en attente (quand un des deux joueurs n'est pas encore qualifie)
    """

    def __init__(self, nom_tour, joueur1=None, joueur2=None, est_bye=False):
        self.nom_tour = nom_tour
        self.joueur1 = joueur1
        self.joueur2 = joueur2
        self.est_bye = est_bye
        self.match = None

        # Si on a deja les deux joueurs, on cree le vrai objet Match
        if self.joueur1 is not None and self.joueur2 is not None and not self.est_bye:
            self.match = Match(self.joueur1, self.joueur2, self.nom_tour)

    def definir_joueur(self, position, joueur):
        """Place un gagnant venu du tour precedent dans la case 1 ou 2."""
        if position == 1:
            if self.joueur1 is joueur:
                return
            self.joueur1 = joueur
        else:
            if self.joueur2 is joueur:
                return
            self.joueur2 = joueur

        # Des que les 2 joueurs sont la, le match peut etre joue
        if self.joueur1 is not None and self.joueur2 is not None:
            self.match = Match(self.joueur1, self.joueur2, self.nom_tour)
        else:
            self.match = None

    def est_termine(self):
        if self.est_bye:
            return True
        if self.match is not None:
            return self.match.est_termine
        return False

    def get_vainqueur(self):
        if self.est_bye:
            return self.joueur1
        if self.match is not None:
            return self.match.get_vainqueur()
        return None

    def __str__(self):
        if self.est_bye:
            return f"{self.joueur1.nom_complet} vs BYE (Qualifié d'office)"

        nom1 = self.joueur1.nom_complet if self.joueur1 is not None else "En attente"
        nom2 = self.joueur2.nom_complet if self.joueur2 is not None else "En attente"

        if self.match is not None and self.match.est_termine:
            return f"{nom1}  {self.match.score1} - {self.match.score2}  {nom2}"

        return f"{nom1}  vs  {nom2}"


class PhaseFinale:
    """Gere l'arbre a elimination directe complet (tours, BYE et progression)."""

    def __init__(self, poules):
        self.taille = 0
        self.noms_tours = []
        self.tours = []  # liste de listes de MatchTableau (ex: [1/8, 1/4, 1/2, Finale])

        self._generer_arbre(poules)

    @staticmethod
    def _cle_classement(classement):
        """Meme logique que dans Tournoi pour trier du meilleur au moins bon joueur."""
        texte = str(classement or "").strip().upper()
        if texte == "NC":
            return (5, 0)
        lettres = "ABCDE"
        if len(texte) > 0 and texte[0] in lettres:
            chiffres = texte[1:]
            numero = int(chiffres) if chiffres.isdigit() else 0
            return (lettres.index(texte[0]), numero)
        return (6, 0)

    @staticmethod
    def _nom_du_tour(nb_matchs):
        """Donne le nom du tour selon le nombre de matchs."""
        if nb_matchs == 16:
            return "1/16 de finale"
        if nb_matchs == 8:
            return "1/8 de finale"
        if nb_matchs == 4:
            return "1/4 de finale"
        if nb_matchs == 2:
            return "Demi-finale"
        return "Finale"

    @staticmethod
    def _calculer_taille_tableau(nb_qualifies):
        """RM-08 : choisit la taille reglementaire (8, 16 ou 32)."""
        if nb_qualifies < 4:
            raise ValueError("Il faut au moins 2 poules (4 qualifiés) pour lancer la phase finale.")
        if nb_qualifies <= 8:
            return 8
        if nb_qualifies <= 16:
            return 16
        if nb_qualifies <= 32:
            return 32
        raise ValueError("Trop de qualifiés (maximum 32 places dans le tableau final).")

    def _construire_moitie(self, premiers, deuxiemes, nb_places_moitie, nom_tour):
        """
        Cree les matchs du 1er tour pour une moitie du tableau.
        Donne les BYE aux meilleurs joueurs de cette moitie, puis apparie les autres.
        """
        # On met les premiers devant les deuxiemes (deja tries par classement)
        joueurs_moitie = premiers + deuxiemes
        nb_byes = nb_places_moitie - len(joueurs_moitie)

        matchs_bye = []
        for i in range(nb_byes):
            match_bye = MatchTableau(nom_tour, joueur1=joueurs_moitie[i], est_bye=True)
            matchs_bye.append(match_bye)

        # Les joueurs qui n'ont pas de BYE jouent le 1er tour
        restants = joueurs_moitie[nb_byes:]
        matchs_normaux = []
        nb_normaux = len(restants) // 2

        # On fait jouer le meilleur restant contre le moins bien classe restant
        for i in range(nb_normaux):
            j1 = restants[i]
            j2 = restants[len(restants) - 1 - i]
            matchs_normaux.append(MatchTableau(nom_tour, joueur1=j1, joueur2=j2))

        # On alterne les BYE et les matchs normaux pour eviter que deux BYE s'affrontent trop tot
        resultat = []
        i = 0
        j = 0
        while i < len(matchs_bye) or j < len(matchs_normaux):
            if i < len(matchs_bye):
                resultat.append(matchs_bye[i])
                i += 1
            if j < len(matchs_normaux):
                resultat.append(matchs_normaux[j])
                j += 1

        return resultat

    def _generer_arbre(self, poules):
        if len(poules) == 0:
            raise ValueError("Aucune poule disponible pour générer la phase finale.")

        # 1. On recupere le 1er et le 2e de chaque poule (RM-07)
        paires_poules = []
        for poule in poules:
            premier, deuxieme = poule.recup_qualifies()
            paires_poules.append((premier, deuxieme))

        nb_qualifies = len(paires_poules) * 2
        self.taille = self._calculer_taille_tableau(nb_qualifies)

        # 2. On trie les poules du meilleur 1er au moins bon 1er (pour RM-09)
        paires_poules.sort(key=lambda paire: self._cle_classement(paire[0].classement))

        # 3. RM-10 : on separe chaque 1er et son 2e dans des moities opposees
        premiers_haut = []
        deuxiemes_haut = []
        premiers_bas = []
        deuxiemes_bas = []

        for index, (premier, deuxieme) in enumerate(paires_poules):
            if index % 2 == 0:
                premiers_haut.append(premier)
                deuxiemes_bas.append(deuxieme)
            else:
                premiers_bas.append(premier)
                deuxiemes_haut.append(deuxieme)

        # On trie aussi les deuxiemes de chaque moitie par classement
        deuxiemes_haut.sort(key=lambda j: self._cle_classement(j.classement))
        deuxiemes_bas.sort(key=lambda j: self._cle_classement(j.classement))

        # 4. On cree le 1er tour (moitie haute + moitie basse)
        nb_matchs_tour1 = self.taille // 2
        nom_tour1 = self._nom_du_tour(nb_matchs_tour1)

        moitie_haute = self._construire_moitie(premiers_haut, deuxiemes_haut, self.taille // 2, nom_tour1)
        moitie_basse = self._construire_moitie(premiers_bas, deuxiemes_bas, self.taille // 2, nom_tour1)

        self.tours = [moitie_haute + moitie_basse]
        self.noms_tours = [nom_tour1]

        # 5. On cree les tours suivants encore vides (1/4, 1/2, Finale)
        nb_matchs = nb_matchs_tour1 // 2
        while nb_matchs >= 1:
            nom = self._nom_du_tour(nb_matchs)
            tour_vide = []
            for _ in range(nb_matchs):
                tour_vide.append(MatchTableau(nom))
            self.tours.append(tour_vide)
            self.noms_tours.append(nom)
            nb_matchs = nb_matchs // 2

        # 6. On fait deja avancer tous les joueurs qui ont un BYE au 2e tour (EF-07.2)
        self.mettre_a_jour_progression()

    def mettre_a_jour_progression(self):
        """
        EF-07.3 : fait avancer automatiquement chaque vainqueur au tour suivant.
        A appeler apres chaque saisie de score en phase finale.
        """
        for index_tour in range(len(self.tours) - 1):
            tour_actuel = self.tours[index_tour]
            tour_suivant = self.tours[index_tour + 1]

            for i, case_match in enumerate(tour_actuel):
                vainqueur = case_match.get_vainqueur()
                case_suivante = tour_suivant[i // 2]

                # Match pair -> joueur 1 ; match impair -> joueur 2
                position = 1 if i % 2 == 0 else 2
                case_suivante.definir_joueur(position, vainqueur)

    def enregistrer_score(self, index_tour, index_match, sets, utilisateur=None):
        """Enregistre le score d'un match de l'arbre et met a jour le tour suivant."""
        case_match = self.tours[index_tour][index_match]

        if case_match.est_bye:
            raise ValueError("Ce match est un BYE, il n'y a pas de score à encoder.")
        if case_match.match is None:
            raise ValueError("Les deux joueurs de ce match ne sont pas encore connus.")

        case_match.match.definir_score(sets, utilisateur)
        self.mettre_a_jour_progression()

    def get_vainqueur_tournoi(self):
        """Retourne le grand gagnant si la finale est terminee, sinon None."""
        finale = self.tours[-1][0]
        return finale.get_vainqueur()

    def recup_vrais_matchs(self):
        """Retourne tous les vrais objets Match de la phase finale (utile pour l'export Excel)."""
        liste = []
        for tour in self.tours:
            for case_match in tour:
                if case_match.match is not None:
                    liste.append(case_match.match)
        return liste

    def afficher_arbre_texte(self):
        """Retourne un resume texte de tous les tours (pratique pour le terminal et les tests)."""
        texte = f"=== PHASE FINALE (Tableau de {self.taille}) ===\n"
        for i, tour in enumerate(self.tours):
            texte += f"\n--- {self.noms_tours[i]} ---\n"
            for num, case_match in enumerate(tour, start=1):
                texte += f"  Match {num} : {case_match}\n"

        champion = self.get_vainqueur_tournoi()
        if champion is not None:
            texte += f"\nVAINQUEUR DU TOURNOI : {champion.nom_complet}\n"

        return texte