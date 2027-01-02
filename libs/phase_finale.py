"""
Gestion de la phase finale a elimination directe (F-07).
Respecte les regles RM-07, RM-08, RM-09 et RM-10.
"""

from libs.match import Match


class MatchTableau:
    def __init__(self, nom_tour, joueur1=None, joueur2=None, est_bye=False, match=None):
        self.nom_tour = nom_tour
        self.joueur1 = joueur1
        self.joueur2 = joueur2
        self.est_bye = est_bye
        self.match = None

        if match is not None:
            self.match = match

        elif self.joueur1 is not None and self.joueur2 is not None and not self.est_bye:
            self.match = Match(self.joueur1, self.joueur2, self.nom_tour, phase="Élimination directe")

    def definir_joueur(self, position, joueur):
        if position == 1:
            if self.joueur1 is joueur:
                return
            self.joueur1 = joueur
        else:
            if self.joueur2 is joueur:
                return
            self.joueur2 = joueur

        if self.joueur1 is not None and self.joueur2 is not None:
            self.match = Match(self.joueur1, self.joueur2, self.nom_tour, phase="Élimination directe")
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

    def vers_dict(self):
        return {
            "nom_tour": self.nom_tour,
            "joueur1": str(self.joueur1.numero_de_licence) if self.joueur1 is not None else None,
            "joueur2": str(self.joueur2.numero_de_licence) if self.joueur2 is not None else None,
            "est_bye": self.est_bye,
            "match": self.match.vers_dict() if self.match is not None else None
        }

    @staticmethod
    def depuis_dict(dico, joueurs_par_licence):
        j1 = joueurs_par_licence[str(dico["joueur1"])] if dico["joueur1"] is not None else None
        j2 = joueurs_par_licence[str(dico["joueur2"])] if dico["joueur2"] is not None else None
        match = Match.depuis_dict(dico["match"], joueurs_par_licence) if dico["match"] is not None else None

        return MatchTableau(dico["nom_tour"], joueur1=j1, joueur2=j2, est_bye=dico["est_bye"], match=match)


class PhaseFinale:
    def __init__(self, poules=None, tirages_manuels_par_poule=None, utilisateur=None):
        self.taille = 0
        self.noms_tours = []
        self.tours = []
        if tirages_manuels_par_poule is None:
            tirages_manuels_par_poule = {}
        if poules is not None:
            self._generer_arbre(poules, tirages_manuels_par_poule, utilisateur)
        

    @property
    def positions(self):
        if len(self.tours) == 0:
            return []
        emplacements = []
        for case_match in self.tours[0]:
            emplacements.append(case_match.joueur1)
            if case_match.est_bye:
                emplacements.append(None)
            else:
                emplacements.append(case_match.joueur2)
        return emplacements

    @staticmethod
    def _cle_classement(classement):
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
        joueurs_moitie = premiers + deuxiemes
        nb_byes = nb_places_moitie - len(joueurs_moitie)

        matchs_bye = []
        for i in range(nb_byes):
            match_bye = MatchTableau(nom_tour, joueur1=joueurs_moitie[i], est_bye=True)
            matchs_bye.append(match_bye)

        restants = joueurs_moitie[nb_byes:]
        matchs_normaux = []
        nb_normaux = len(restants) // 2

        for i in range(nb_normaux):
            j1 = restants[i]
            j2 = restants[len(restants) - 1 - i]
            matchs_normaux.append(MatchTableau(nom_tour, joueur1=j1, joueur2=j2))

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

    def _generer_arbre(self, poules, tirages_manuels_par_poule, utilisateur):
        if len(poules) == 0:
            raise ValueError("Aucune poule disponible pour générer la phase finale.")

        paires_poules = []
        for poule in poules:
            tirages = tirages_manuels_par_poule.get(poule.nom, {})
            premier, deuxieme = poule.recup_qualifies(tirages, utilisateur)
            paires_poules.append((premier, deuxieme))

        nb_qualifies = len(paires_poules) * 2
        self.taille = self._calculer_taille_tableau(nb_qualifies)

        paires_poules.sort(key=lambda paire: self._cle_classement(paire[0].classement))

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

        deuxiemes_haut.sort(key=lambda j: self._cle_classement(j.classement))
        deuxiemes_bas.sort(key=lambda j: self._cle_classement(j.classement))

        nb_matchs_tour1 = self.taille // 2
        nom_tour1 = self._nom_du_tour(nb_matchs_tour1)

        moitie_haute = self._construire_moitie(premiers_haut, deuxiemes_haut, self.taille // 2, nom_tour1)
        moitie_basse = self._construire_moitie(premiers_bas, deuxiemes_bas, self.taille // 2, nom_tour1)

        self.tours = [moitie_haute + moitie_basse]
        self.noms_tours = [nom_tour1]

        nb_matchs = nb_matchs_tour1 // 2
        while nb_matchs >= 1:
            nom = self._nom_du_tour(nb_matchs)
            tour_vide = []
            for _ in range(nb_matchs):
                tour_vide.append(MatchTableau(nom))
            self.tours.append(tour_vide)
            self.noms_tours.append(nom)
            nb_matchs = nb_matchs // 2

        self.mettre_a_jour_progression()
        for poule in poules:
            poule.cloturee = True
            for match in poule.matchs:
                match.verrouille = True

    def mettre_a_jour_progression(self):
        for index_tour in range(len(self.tours) - 1):
            tour_actuel = self.tours[index_tour]
            tour_suivant = self.tours[index_tour + 1]

            for i, case_match in enumerate(tour_actuel):
                vainqueur = case_match.get_vainqueur()
                case_suivante = tour_suivant[i // 2]
                position = 1 if i % 2 == 0 else 2
                case_suivante.definir_joueur(position, vainqueur)

    def enregistrer_score(self, index_tour, index_match, sets, utilisateur=None):
        case_match = self.tours[index_tour][index_match]

        if case_match.est_bye:
            raise ValueError("Ce match est un BYE, il n'y a pas de score à encoder.")
        if case_match.match is None:
            raise ValueError("Les deux joueurs de ce match ne sont pas encore connus.")

        if case_match.est_termine() and index_tour + 1 < len(self.tours):
            suivant = self.tours[index_tour + 1][index_match // 2]
            if suivant.match is not None:
                raise ValueError("Le match suivant est déjà constitué. Correction bloquée.")
        case_match.match.definir_score(sets, utilisateur)
        self.mettre_a_jour_progression()

    def get_vainqueur_tournoi(self):
        finale = self.tours[-1][0]
        return finale.get_vainqueur()

    def recup_vrais_matchs(self):
        liste = []
        for tour in self.tours:
            for case_match in tour:
                if case_match.match is not None:
                    liste.append(case_match.match)
        return liste

    def afficher_arbre_texte(self):
        texte = f"=== PHASE FINALE (Tableau de {self.taille}) ===\n"
        for i, tour in enumerate(self.tours):
            texte += f"\n--- {self.noms_tours[i]} ---\n"
            for num, case_match in enumerate(tour, start=1):
                texte += f"  Match {num} : {case_match}\n"

        champion = self.get_vainqueur_tournoi()
        if champion is not None:
            texte += f"\nVAINQUEUR DU TOURNOI : {champion.nom_complet}\n"

        return texte

    def vers_dict(self):
        tours_dico = []
        for tour in self.tours:
            cases_tour = []
            for case_match in tour:
                cases_tour.append(case_match.vers_dict())
            tours_dico.append(cases_tour)

        return {
            "taille": self.taille,
            "noms_tours": self.noms_tours,
            "tours": tours_dico
        }

    @staticmethod
    def depuis_dict(dico, joueurs_par_licence):
        phase = PhaseFinale(poules=None)
        phase.taille = dico["taille"]
        phase.noms_tours = list(dico["noms_tours"])
        phase.tours = []

        for tour_dico in dico["tours"]:
            tour = []
            for case_dico in tour_dico:
                tour.append(MatchTableau.depuis_dict(case_dico, joueurs_par_licence))
            phase.tours.append(tour)

        return phase
