
import random

from libs.match import Match


class TableauFinal:
    """Gère le tableau final à élimination directe."""

    TAILLES_AUTORISEES = (8, 16, 32)

    def __init__(self, categorie):
        if not isinstance(categorie, str) or not categorie.strip():
            raise ValueError("La catégorie doit être renseignée.")

        self.__categorie = categorie
        self.__taille = None
        self.__positions = []
        self.__tours = []
        self.__joueurs_par_poule = {}
        self.__genere = False

    @property
    def categorie(self):
        return self.__categorie

    @property
    def taille(self):
        return self.__taille

    @property
    def positions(self):
        return self.__positions.copy()

    @property
    def tours(self):
        return self.__tours.copy()

    def generer(self, classements_poules, taille_tableau):
        """
        Génère le tableau final.

        classements_poules doit être un dictionnaire :
        {
            "Poule A": [premier, deuxieme, troisieme],
            "Poule B": [premier, deuxieme, troisieme]
        }

        Seuls les deux premiers de chaque poule sont qualifiés.
        """

        if self.__genere:
            raise ValueError("Le tableau final a déjà été généré.")

        if taille_tableau not in self.TAILLES_AUTORISEES:
            raise ValueError(
                "La taille doit être de 8, 16 ou 32 joueurs."
            )

        if not isinstance(classements_poules, dict):
            raise ValueError(
                "Les classements doivent être fournis sous forme de dictionnaire."
            )

        if not classements_poules:
            raise ValueError("Aucune poule n'a été fournie.")

        joueurs_par_poule = {}

        for nom_poule, classement in classements_poules.items():

            if not isinstance(classement, (list, tuple)):
                raise ValueError(
                    f"Le classement de {nom_poule} est invalide."
                )

            if len(classement) < 2:
                raise ValueError(
                    f"La {nom_poule} doit contenir au moins deux joueurs."
                )

            premier = classement[0]
            deuxieme = classement[1]

            if premier is None or deuxieme is None:
                raise ValueError(
                    f"Les deux premiers de {nom_poule} doivent être définis."
                )

            if premier is deuxieme:
                raise ValueError(
                    f"Les joueurs de {nom_poule} doivent être différents."
                )

            joueurs_par_poule[nom_poule] = {
                "premier": premier,
                "deuxieme": deuxieme
            }

        nombre_poules = len(joueurs_par_poule)
        nombre_qualifies = nombre_poules * 2

        if nombre_qualifies > taille_tableau:
            raise ValueError(
                "Le nombre de qualifiés dépasse la taille du tableau."
            )

        if nombre_poules > taille_tableau // 2:
            raise ValueError(
                "Impossible de placer tous les deuxièmes "
                "dans la moitié opposée à leur premier."
            )

        self.__taille = taille_tableau
        self.__joueurs_par_poule = joueurs_par_poule

        # Création des places vides du tableau.
        self.__positions = [None] * taille_tableau

        milieu = taille_tableau // 2

        # Les places paires sont réservées aux têtes de série.
        # Chaque tête de série aura ainsi un emplacement distinct
        # dans le premier tour.
        tete_serie_moitie_1 = list(range(0, milieu, 2))
        tete_serie_moitie_2 = list(range(milieu, taille_tableau, 2))

        # Les places impaires sont réservées aux deuxièmes de poule.
        places_restantes_moitie_1 = list(range(1, milieu, 2))
        places_restantes_moitie_2 = list(range(milieu + 1, taille_tableau, 2))

        # Mélange des emplacements pour le tirage au sort.
        random.shuffle(tete_serie_moitie_1)
        random.shuffle(tete_serie_moitie_2)
        random.shuffle(places_restantes_moitie_1)
        random.shuffle(places_restantes_moitie_2)

        # Mélange des poules pour répartir les premiers.
        premiers = list(joueurs_par_poule.items())
        random.shuffle(premiers)

        # Répartition équilibrée des premiers entre les deux moitiés.
        nombre_dans_moitie_1 = (nombre_poules + 1) // 2

        premieres_moitie_1 = premiers[:nombre_dans_moitie_1]
        premieres_moitie_2 = premiers[nombre_dans_moitie_1:]

        # Placement des premiers de poule dans les places de têtes de série.
        for nom_poule, joueurs in premieres_moitie_1:
            if not tete_serie_moitie_1:
                raise ValueError("Il n'y a plus de place pour une tête de série.")

            position = tete_serie_moitie_1.pop()
            self.__positions[position] = joueurs["premier"]
            joueurs["moitie_premier"] = 1

        for nom_poule, joueurs in premieres_moitie_2:
            if not tete_serie_moitie_2:
                raise ValueError("Il n'y a plus de place pour une tête de série.")

            position = tete_serie_moitie_2.pop()
            self.__positions[position] = joueurs["premier"]
            joueurs["moitie_premier"] = 2

        # Tirage au sort des deuxièmes dans la moitié opposée.
        for nom_poule, joueurs in joueurs_par_poule.items():

            if joueurs["moitie_premier"] == 1:
                places_disponibles = places_restantes_moitie_2
            else:
                places_disponibles = places_restantes_moitie_1

            if not places_disponibles:
                raise ValueError(
                    "Il n'y a plus de place pour un deuxième de poule "
                    "dans la moitié opposée."
                )

            position = places_disponibles.pop()
            self.__positions[position] = joueurs["deuxieme"]
        # Création du premier tour.
        premier_tour = []

        for index in range(0, taille_tableau, 2):

            joueur1 = self.__positions[index]
            joueur2 = self.__positions[index + 1]

            rencontre = self.__creer_rencontre(joueur1, joueur2)

            premier_tour.append(rencontre)

        self.__tours = [premier_tour]
        self.__genere = True

        self.actualiser()

        return self.__tours

    def __creer_rencontre(self, joueur1, joueur2):
        """Crée une rencontre ou gère automatiquement une place libre."""

        rencontre = {
            "joueur1": joueur1,
            "joueur2": joueur2,
            "match": None,
            "vainqueur": None,
            "resolu": False
        }

        # Deux places vides.
        if joueur1 is None and joueur2 is None:
            rencontre["resolu"] = True

        # Un joueur seul : il passe automatiquement au tour suivant.
        elif joueur1 is not None and joueur2 is None:
            rencontre["vainqueur"] = joueur1
            rencontre["resolu"] = True

        elif joueur1 is None and joueur2 is not None:
            rencontre["vainqueur"] = joueur2
            rencontre["resolu"] = True

        # Deux joueurs : création du match.
        else:
            rencontre["match"] = Match(
                joueur1,
                joueur2,
                None,
                phase="Élimination directe"
            )

        return rencontre

    def actualiser(self):
        """
        Actualise les vainqueurs et crée les tours suivants
        lorsque les matchs précédents sont terminés.
        """

        if not self.__genere:
            raise ValueError("Le tableau final n'a pas encore été généré.")

        # Actualisation des matchs déjà créés.
        for tour in self.__tours:

            for rencontre in tour:

                match = rencontre["match"]

                if match is not None and match.est_termine:
                    rencontre["vainqueur"] = match.get_vainqueur()
                    rencontre["resolu"] = True

        # Création des tours suivants.
        while len(self.__tours[-1]) > 1:

            dernier_tour = self.__tours[-1]

            # On attend que tous les matchs du tour soient terminés.
            if not all(rencontre["resolu"] for rencontre in dernier_tour):
                break

            joueurs_qualifies = [
                rencontre["vainqueur"]
                for rencontre in dernier_tour
            ]

            nouveau_tour = []

            for index in range(0, len(joueurs_qualifies), 2):

                joueur1 = joueurs_qualifies[index]
                joueur2 = joueurs_qualifies[index + 1]

                rencontre = self.__creer_rencontre(
                    joueur1,
                    joueur2
                )

                nouveau_tour.append(rencontre)

            self.__tours.append(nouveau_tour)

        return self.__tours

    def recuperer_matchs(self, numero_tour):
        """Retourne les matchs d'un tour donné."""

        if not self.__genere:
            raise ValueError("Le tableau final n'a pas été généré.")

        if not isinstance(numero_tour, int) or isinstance(numero_tour, bool):
            raise ValueError("Le numéro du tour doit être un entier.")

        if numero_tour < 1 or numero_tour > len(self.__tours):
            raise ValueError("Ce tour n'existe pas.")

        return [
            rencontre["match"]
            for rencontre in self.__tours[numero_tour - 1]
            if rencontre["match"] is not None
        ]

    def recuperer_vainqueur(self):
        """Retourne le vainqueur final si le tournoi est terminé."""

        if not self.__genere:
            raise ValueError("Le tableau final n'a pas été généré.")

        self.actualiser()

        if len(self.__tours[-1]) != 1:
            return None

        finale = self.__tours[-1][0]

        if not finale["resolu"]:
            return None

        return finale["vainqueur"]

    def afficher_tableau(self):
        """Retourne une représentation textuelle du tableau."""

        if not self.__genere:
            raise ValueError("Le tableau final n'a pas été généré.")

        resultat = []

        for numero, tour in enumerate(self.__tours, start=1):

            resultat.append(f"TOUR {numero}")

            for index, rencontre in enumerate(tour, start=1):

                joueur1 = rencontre["joueur1"]
                joueur2 = rencontre["joueur2"]
                match = rencontre["match"]

                nom1 = self.__nom_joueur(joueur1)
                nom2 = self.__nom_joueur(joueur2)

                if match is not None:
                    score = f"{match.score1} - {match.score2}"
                elif rencontre["resolu"]:
                    score = "Place libre"
                else:
                    score = "À jouer"

                resultat.append(
                    f"Match {index} : {nom1} contre {nom2} | {score}"
                )

            resultat.append("")

        vainqueur = self.recuperer_vainqueur()

        if vainqueur is not None:
            resultat.append(
                f"VAINQUEUR : {self.__nom_joueur(vainqueur)}"
            )

        return "\n".join(resultat)

    @staticmethod
    def __nom_joueur(joueur):
        """Récupère le nom d'un joueur."""

        if joueur is None:
            return "Place libre"

        if hasattr(joueur, "nom"):
            return joueur.nom

        return str(joueur)
