
import random

from libs.poule import Poule
from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError
from libs.tableau_final import TableauFinal
import unicodedata


class Tournoi:
    """Classe principale qui gère les joueurs, les poules et les tableaux finaux."""

    CATEGORIES = {
        "jeunes": "Jeunes",
        "debutants": "Débutants",
        "intermediaires": "Intermédiaires",
        "confirmes": "Confirmés"
    }

    def __init__(self, utilisateur=None):
        self.joueurs = {}
        self.poules = []
        self.__utilisateur = utilisateur

        # Regroupe les poules selon leur catégorie.
        self.poules_par_categorie = {}

        # Un tableau final indépendant par catégorie.
        self.tableaux_finaux = {}

    @property
    def utilisateur(self):
        return self.__utilisateur

    def definir_utilisateur(self, utilisateur):
        """Associe l'utilisateur connecté au tournoi."""
        self.__utilisateur = utilisateur

    def _verifier_organisateur(self):
        """Vérifie que l'utilisateur connecté est organisateur."""
        if self.__utilisateur is None:
            raise PermissionRefuseeError(
                "Vous devez être connecté en tant qu'organisateur."
            )

        self.__utilisateur.verifier_permission("organisateur")

    @staticmethod
    def _normaliser_tableau(tableau):
        """Normalise le nom d'une catégorie sans tenir compte des accents."""

        if tableau is None:
            return ""

        texte = str(tableau).strip().lower()
        texte = unicodedata.normalize("NFD", texte)

        return "".join(
            caractere
            for caractere in texte
            if unicodedata.category(caractere) != "Mn"
        )

    @classmethod
    def _nom_categorie(cls, tableau):
        """Retourne le nom officiel d'une catégorie."""

        categorie_normalisee = cls._normaliser_tableau(tableau)

        return cls.CATEGORIES.get(
            categorie_normalisee,
            str(tableau).strip()
        )

    def ajouter_joueurs(self, dico_joueurs):
        """Charge un dictionnaire de joueurs dans le tournoi."""
        self.joueurs = dico_joueurs

        # Les anciennes poules et les anciens tableaux ne sont plus valables.
        self.poules = []
        self.poules_par_categorie = {}
        self.tableaux_finaux = {}

    # ---------------------------------------------------------
    # RECHERCHE DES JOUEURS
    # ---------------------------------------------------------

    def recup_tous_les_joueurs(self):
        """Retourne tous les joueurs sous forme de liste."""
        return list(self.joueurs.values())

    def recup_joueur_licence(self, numero_de_licence):
        """Récupère un joueur à partir de son numéro de licence."""
        for licence, joueur in self.joueurs.items():
            if str(licence) == str(numero_de_licence):
                return joueur

        raise JoueurIntrouvable(
            f"Le joueur avec le numéro de licence "
            f"{numero_de_licence} est introuvable."
        )

    def recup_joueurs_par_nom(self, nom):
        """Récupère les joueurs dont le nom contient le texte recherché."""
        resultat = []

        for joueur in self.joueurs.values():
            if nom.lower() in joueur.nom.lower():
                resultat.append(joueur)

        return resultat

    def recup_joueurs_par_club(self, club):
        """Récupère les joueurs appartenant à un club."""
        joueurs_du_club = []

        for joueur in self.joueurs.values():
            if joueur.club == club:
                joueurs_du_club.append(joueur)

        return joueurs_du_club

    def recup_joueurs_par_tableau(self, tableau):
        """Récupère les joueurs d'une catégorie."""
        joueurs_du_tableau = []

        categorie_recherchee = self._normaliser_tableau(tableau)

        for joueur in self.joueurs.values():
            if self._normaliser_tableau(
                joueur.tableau_demande
            ) == categorie_recherchee:
                joueurs_du_tableau.append(joueur)

        return joueurs_du_tableau

    # ---------------------------------------------------------
    # GESTION DES CATEGORIES
    # ---------------------------------------------------------

    def _recuperer_categories(self):
        """Regroupe les joueurs selon leur catégorie."""

        categories = {}

        for joueur in self.joueurs.values():

            categorie_originale = joueur.tableau_demande
            categorie_normalisee = self._normaliser_tableau(
                categorie_originale
            )

            if not categorie_normalisee:
                raise ValueError(
                    f"La catégorie du joueur {joueur.nom_complet} "
                    "n'est pas renseignée."
                )

            nom_categorie = self._nom_categorie(categorie_originale)

            if categorie_normalisee not in categories:
                categories[categorie_normalisee] = {
                    "nom": nom_categorie,
                    "joueurs": []
                }

            categories[categorie_normalisee]["joueurs"].append(joueur)

        # Affiche d'abord les quatre catégories habituelles.
        ordre_categories = list(self.CATEGORIES.keys())

        categories_triees = {}

        for categorie in ordre_categories:
            if categorie in categories:
                categories_triees[categorie] = categories[categorie]

        # Les éventuelles catégories supplémentaires restent conservées.
        for categorie in sorted(categories):
            if categorie not in categories_triees:
                categories_triees[categorie] = categories[categorie]

        return categories_triees

    # ---------------------------------------------------------
    # GENERATION DES POULES
    # ---------------------------------------------------------

    def generer_poules(self, taille_poule=4):
        """
        Génère les poules séparément pour chaque catégorie.

        Les joueurs d'une catégorie ne peuvent pas se retrouver
        dans les poules d'une autre catégorie.
        """

        self._verifier_organisateur()

        if not isinstance(taille_poule, int) or isinstance(taille_poule, bool):
            raise ValueError(
                "La taille d'une poule doit être un entier."
            )

        if taille_poule < 2:
            raise ValueError(
                "La taille d'une poule doit être supérieure ou égale à 2."
            )

        if not self.joueurs:
            raise ValueError(
                "Aucun joueur chargé pour créer les poules."
            )

        categories = self._recuperer_categories()

        nouvelles_poules = []
        nouvelles_poules_par_categorie = {}

        # Chaque catégorie est traitée indépendamment.
        for categorie, informations in categories.items():

            nom_categorie = informations["nom"]
            joueurs = informations["joueurs"].copy()

            random.shuffle(joueurs)

            nombre_poules = (
                len(joueurs) + taille_poule - 1
            ) // taille_poule

            groupes = [[] for _ in range(nombre_poules)]

            # Répartition selon la méthode du serpentin.
            poule_actuelle = 0
            sens = 1

            for joueur in joueurs:

                groupes[poule_actuelle].append(joueur)

                poule_actuelle += sens

                if poule_actuelle == nombre_poules:
                    poule_actuelle = nombre_poules - 1
                    sens = -1

                elif poule_actuelle == -1:
                    poule_actuelle = 0
                    sens = 1

            poules_categorie = []

            # Création des objets Poule.
            for numero, groupe in enumerate(groupes, start=1):

                nom_poule = (
                    f"{nom_categorie} - Poule {numero}"
                )

                poule = Poule(nom_poule, groupe)

                poules_categorie.append(poule)
                nouvelles_poules.append(poule)

            nouvelles_poules_par_categorie[
                categorie
            ] = poules_categorie

        self.poules = nouvelles_poules
        self.poules_par_categorie = nouvelles_poules_par_categorie

        # Les anciens tableaux finaux ne correspondent plus aux nouvelles poules.
        self.tableaux_finaux = {}

        return self.poules

    # ---------------------------------------------------------
    # RECUPERATION DES MATCHS
    # ---------------------------------------------------------

    def recup_tous_les_matchs(self):
        """Retourne tous les matchs de toutes les poules."""
        tous_les_matchs = []

        for poule in self.poules:
            tous_les_matchs.extend(poule.matchs)

        return tous_les_matchs

    # ---------------------------------------------------------
    # CLASSEMENT COMPLET
    # ---------------------------------------------------------

    def determiner_classement_complet(self, tirages_manuels_par_poule=None):
        """Calcule le classement de toutes les poules."""

        if tirages_manuels_par_poule is None:
            tirages_manuels_par_poule = {}

        if not self.poules:
            return "Aucune poule générée."

        resultat_total = ""

        for categorie, poules in self.poules_par_categorie.items():

            nom_categorie = self._nom_categorie(categorie)

            resultat_total += (
                    "\n========== "
                    + nom_categorie.upper()
                    + " ==========\n"
            )

            for poule in poules:

                resultat_total += "\n" + poule.nom + " :\n"

                tirages = tirages_manuels_par_poule.get(
                    poule.nom, {}
                )

                try:
                    classement = poule.determiner_classement(
                        tirages,
                        self.__utilisateur
                    )

                except ValueError as erreur:
                    if tirages:
                        raise

                    resultat_total += str(erreur) + "\n"
                    continue

                if not classement:
                    resultat_total += "Aucun joueur dans cette poule.\n"
                    continue

                position = 1

                for groupe in classement:

                    noms = ", ".join(
                        joueur.nom_complet for joueur in groupe
                    )

                    if len(groupe) > 1:
                        resultat_total += (
                                str(position)
                                + "e ex aequo : "
                                + noms
                                + "\n"
                        )
                    else:
                        resultat_total += (
                                str(position)
                                + "e : "
                                + noms
                                + "\n"
                        )

                    position += len(groupe)

        return resultat_total

    # ---------------------------------------------------------
    # QUALIFICATION POUR LE TABLEAU FINAL
    # ---------------------------------------------------------

    @staticmethod
    def _recuperer_deux_qualifies(classement, nom_poule):
        """
        Récupère les deux premiers joueurs d'une poule.

        Refuse la qualification automatique si une égalité
        non résolue concerne la première ou la deuxième place.
        """

        if not classement:
            raise ValueError(
                f"Le classement de {nom_poule} est vide."
            )

        joueurs_qualifies = []
        position = 1

        for groupe in classement:

            if not groupe:
                continue

            debut_groupe = position
            fin_groupe = position + len(groupe) - 1

            # Une égalité touche les deux premières places.
            if debut_groupe <= 2 and fin_groupe >= 1:
                if len(groupe) > 1:
                    raise ValueError(
                        f"Égalité non résolue dans {nom_poule} "
                        f"à la position {debut_groupe}. "
                        "Un départage manuel est nécessaire "
                        "avant de générer le tableau final."
                    )

            if debut_groupe <= 2:
                joueurs_qualifies.extend(groupe)

            position = fin_groupe + 1

            if position > 2:
                break

        if len(joueurs_qualifies) != 2:
            raise ValueError(
                f"Impossible de déterminer les deux qualifiés "
                f"de {nom_poule}."
            )

        return joueurs_qualifies

    # ---------------------------------------------------------
    # GENERATION DES TABLEAUX FINAUX
    # ---------------------------------------------------------

    def generer_tableaux_finaux(self, taille_tableau=8):
        """
        Génère un tableau final indépendant pour chaque catégorie.

        Les deux premiers de chaque poule sont qualifiés.
        Le placement des joueurs est confié à TableauFinal,
        qui respecte la règle de l'article 7, alinéa 3.
        """

        self._verifier_organisateur()

        if not self.poules:
            raise ValueError(
                "Il faut d'abord générer les poules."
            )

        if taille_tableau not in TableauFinal.TAILLES_AUTORISEES:
            raise ValueError(
                "La taille du tableau doit être de 8, 16 ou 32."
            )

        # Préparation et vérification de toutes les catégories
        # avant de commencer la génération.
        classements_a_generer = {}

        for categorie, poules in self.poules_par_categorie.items():

            nom_categorie = self._nom_categorie(categorie)

            classements_categorie = {}

            for poule in poules:

                try:
                    classement = poule.determiner_classement()

                except ValueError as erreur:
                    raise ValueError(
                        f"Impossible de générer le tableau "
                        f"{nom_categorie} : {erreur}"
                    ) from erreur

                qualifies = self._recuperer_deux_qualifies(
                    classement,
                    poule.nom
                )

                # TableauFinal attend une liste de joueurs classés.
                classement_simple = qualifies + [
                    joueur
                    for groupe in classement
                    for joueur in groupe
                    if joueur not in qualifies
                ]

                classements_categorie[poule.nom] = classement_simple

            nombre_poules = len(classements_categorie)

            if nombre_poules * 2 > taille_tableau:
                raise ValueError(
                    f"La catégorie {nom_categorie} compte "
                    f"{nombre_poules * 2} qualifiés. "
                    f"Un tableau de {taille_tableau} places "
                    "est insuffisant."
                )

            if nombre_poules > taille_tableau // 2:
                raise ValueError(
                    f"Impossible de placer les deux premiers "
                    f"de chaque poule dans des moitiés opposées "
                    f"pour la catégorie {nom_categorie}."
                )

            classements_a_generer[categorie] = classements_categorie

        # Génération des tableaux après validation de toutes les catégories.
        nouveaux_tableaux = {}

        for categorie, classements in classements_a_generer.items():

            nom_categorie = self._nom_categorie(categorie)

            tableau = TableauFinal(nom_categorie)

            tableau.generer(
                classements,
                taille_tableau
            )

            nouveaux_tableaux[categorie] = tableau

        self.tableaux_finaux = nouveaux_tableaux

        return self.tableaux_finaux

    def recuperer_tableau_final(self, categorie):
        """Retourne le tableau final d'une catégorie."""

        categorie_normalisee = self._normaliser_tableau(categorie)

        if categorie_normalisee not in self.tableaux_finaux:
            raise ValueError(
                f"Aucun tableau final généré pour la catégorie "
                f"{categorie}."
            )

        return self.tableaux_finaux[categorie_normalisee]
