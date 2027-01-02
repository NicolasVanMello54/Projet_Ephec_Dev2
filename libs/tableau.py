import random
from libs.poule import Poule
from libs.phase_finale import PhaseFinale
from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError
from libs.inscription import Inscription
from libs.joueur import Joueur
from libs.security.utilisateur import Utilisateur


class Tableau:
    def __init__(self, nom, age_maximum=None, classement_min=None, classement_max=None):
        self.__nom = nom
        self.__age_maximum = age_maximum
        self.__classement_min = classement_min
        self.__classement_max = classement_max
        self.__inscriptions_closes = False
        self.__inscriptions = []
        self.poules = []
        self.phase_finale = None

    @property
    def nom(self):
        return self.__nom

    @property
    def age_maximum(self):
        return self.__age_maximum

    @property
    def classement_min(self):
        return self.__classement_min

    @property
    def classement_max(self):
        return self.__classement_max

    @property
    def inscriptions_closes(self):
        return self.__inscriptions_closes

    @property
    def inscriptions(self):
        return self.__inscriptions.copy()

    @staticmethod
    def _verifier_organisateur(utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté en tant qu'organisateur.")
        utilisateur.verifier_permission("organisateur")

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

    def est_eligible(self, joueur, date_tournoi=None):
        age = joueur.age_a_la_date(date_tournoi) if date_tournoi else joueur.age
        if age < 7:
            return False
        if self.__age_maximum is not None and age > self.__age_maximum:
            return False

        rang = joueur.classement
        if rang != "NC":
            if len(rang) < 2 or rang[0] not in "ABCDE" or not rang[1:].isdigit():
                return False
            if rang[0] in "CDE" and rang[1:] not in ("0", "2", "4", "6"):
                return False
        cle_joueur = self._cle_classement(joueur.classement)
        if self.__classement_max is not None:
            if cle_joueur < self._cle_classement(self.__classement_max):
                return False
        if self.__classement_min is not None:
            if cle_joueur > self._cle_classement(self.__classement_min):
                return False

        return True

    def ajouter_inscription(self, inscription):
        if self.__inscriptions_closes:
            raise ValueError(f"Les inscriptions pour le tableau '{self.__nom}' sont clôturées.")
        for existante in self.__inscriptions:
            if existante.joueur.numero_de_licence == inscription.joueur.numero_de_licence:
                raise ValueError(f"{inscription.joueur.nom_complet} est déjà inscrit dans '{self.__nom}'.")
        self.__inscriptions.append(inscription)

    def cloturer_inscriptions(self, utilisateur):
        self._verifier_organisateur(utilisateur)
        self.__inscriptions_closes = True

    def rouvrir_inscriptions(self, utilisateur):
        self._verifier_organisateur(utilisateur)
        self.__inscriptions_closes = False

    def recup_joueurs_inscrits(self):
        joueurs = []
        for inscription in self.__inscriptions:
            joueurs.append(inscription.joueur)
        return joueurs

    def recup_joueurs_valides(self):
        joueurs = []
        for inscription in self.__inscriptions:
            if inscription.est_valide_pour_jouer():
                joueurs.append(inscription.joueur)
        return joueurs

    def recup_poule(self, nom_poule):
        for poule in self.poules:
            if poule.nom == nom_poule:
                return poule
        raise ValueError(f"La poule '{nom_poule}' n'existe pas dans '{self.__nom}'.")

    def recup_poule_du_joueur(self, joueur):
        for poule in self.poules:
            if joueur in poule.joueurs:
                return poule
        raise JoueurIntrouvable(f"{joueur.nom_complet} n'est dans aucune poule du tableau '{self.__nom}'.")

    @staticmethod
    def _eviter_doublons_club(groups):
        nb_poules = len(groups)
        for idx_poule in range(nb_poules):
            groupe = groups[idx_poule]
            for pos in range(1, len(groupe)):
                joueur = groupe[pos]
                clubs_autres = [j.club for k, j in enumerate(groupe) if k != pos]
                if joueur.club not in clubs_autres:
                    continue
                for autre_idx in range(nb_poules):
                    if autre_idx == idx_poule or pos >= len(groups[autre_idx]):
                        continue
                    autre_groupe = groups[autre_idx]
                    candidat = autre_groupe[pos]
                    clubs_autre_poule = [j.club for k, j in enumerate(autre_groupe) if k != pos]
                    if candidat.club not in clubs_autres and joueur.club not in clubs_autre_poule:
                        groupe[pos], autre_groupe[pos] = candidat, joueur
                        break

    def verifier_modification(self):
        if self.phase_finale is not None:
            raise ValueError("La phase finale existe déjà.")
        for poule in self.poules:
            for match in poule.matchs:
                if match.est_termine or match.sets:
                    raise ValueError(f"{self.nom} : des résultats existent déjà.")

    def generer_poules(self, taille_poule: int = 4, utilisateur: Utilisateur = None) -> list[Poule]:
        """Répartit les joueurs valides du tableau en poules de 3 ou 4 par serpentin (EF-05.1, EF-05.3, EF-05.4).

        Joueur valide : inscrit, présent, sans abandon et en ordre de paiement (RM-17).
        Les joueurs sont triés du plus fort au plus faible (A ... NC, RM-12), puis placés en serpentin
        (poule 1, 2, ..., n, n, ..., 2, 1, ...) (RM-02). Ensuite, deux joueurs du même club dans une poule
        sont échangés avec un joueur de même rang d'une autre poule quand c'est possible (RM-03).

        PRE : aucune.
        POST : renvoie la nouvelle liste des poules, nommées « <tableau> - Poule 1 », « <tableau> - Poule 2 », ... ;
               chaque joueur valide est dans exactement une poule, chaque poule a 3 ou 4 joueurs et ses matchs ;
               les anciennes poules sans résultat sont remplacées ;
               les joueurs non valides restent inscrits mais ne sont dans aucune poule.
        Exceptions :
            PermissionRefuseeError si l'utilisateur n'est pas organisateur ;
            ValueError si taille_poule n'est pas l'entier 3 ou 4, s'il n'y a aucun joueur valide,
                ou si le nombre de joueurs valides (1, 2 ou 5) ne permet pas des poules de 3 ou 4.
            En cas d'exception, les poules du tableau ne changent pas.
        """
        self._verifier_organisateur(utilisateur)

        if not isinstance(taille_poule, int) or isinstance(taille_poule, bool) or taille_poule not in (3, 4):
            raise ValueError("Les poules doivent être de 3 ou 4 joueurs.")

        self.verifier_modification()
        players = self.recup_joueurs_valides()
        if len(players) == 0:
            raise ValueError(f"Aucun joueur valide dans le tableau '{self.__nom}'.")
        if len(players) in (1, 2, 5):
            raise ValueError(f"Impossible de faire des poules de 3 ou 4 joueurs avec {len(players)} joueur(s) dans '{self.__nom}'.")

        random.shuffle(players)
        players.sort(key=lambda joueur: self._cle_classement(joueur.classement))

        if taille_poule == 4:
            num_groups = (len(players) + 3) // 4
        else:
            num_groups = len(players) // 3

        groups = []
        for _ in range(num_groups):
            groups.append([])

        poule_actuelle = 0
        sens = 1
        for player in players:
            groups[poule_actuelle].append(player)
            poule_actuelle = poule_actuelle + sens
            if poule_actuelle == num_groups:
                poule_actuelle = num_groups - 1
                sens = -1
            elif poule_actuelle == -1:
                poule_actuelle = 0
                sens = 1

        self._eviter_doublons_club(groups)

        self.poules = []
        self.phase_finale = None
        numero_poule = 1
        for groupe in groups:
            nom_poule = f"{self.__nom} - Poule {numero_poule}"
            self.poules.append(Poule(nom_poule, groupe))
            numero_poule += 1

        return self.poules

    def deplacer_joueur(self, joueur: Joueur, cible: str, user: Utilisateur, partenaire=None) -> bool:
        """Avant les matchs, déplacer un joueur de 4 vers 3 ou échanger deux joueurs."""
        self._verifier_organisateur(user)

        poule_source = self.recup_poule_du_joueur(joueur)
        poule_cible = self.recup_poule(cible)

        if poule_source is poule_cible:
            return False

        self.verifier_modification()
        if partenaire is not None:
            if partenaire not in poule_cible.joueurs:
                raise ValueError("Le joueur à échanger ne figure pas dans cette poule.")
            indice = poule_cible.joueurs.index(partenaire)
            poule_cible.joueurs[indice] = joueur
            poule_source.joueurs[poule_source.joueurs.index(joueur)] = partenaire
        else:
            if len(poule_source.joueurs) != 4 or len(poule_cible.joueurs) != 3:
                raise ValueError("Chaque poule doit garder 3 ou 4 joueurs. Choisissez un échange.")
            poule_source.joueurs.remove(joueur)
            poule_cible.joueurs.append(joueur)
        poule_source.creer_matchs()
        poule_cible.creer_matchs()
        return True

    def generer_phase_finale(self, utilisateur, tirages_manuels_par_poule=None):
        self._verifier_organisateur(utilisateur)
        if self.phase_finale is not None:
            raise ValueError("La phase finale a déjà été générée.")
        self.phase_finale = PhaseFinale(self.poules, tirages_manuels_par_poule, utilisateur)
        return self.phase_finale

    def determiner_classement_complet(self, tirages_manuels_par_poule=None, utilisateur=None):
        if tirages_manuels_par_poule is None:
            tirages_manuels_par_poule = {}
        if len(self.poules) == 0:
            return f"Aucune poule générée pour {self.__nom}."

        resultat_total = f"\n========== {self.__nom.upper()} ==========\n"
        for poule in self.poules:
            tirages = tirages_manuels_par_poule.get(poule.nom, {})
            resultat_total += poule.determiner_vainqueur(tirages, utilisateur)
        return resultat_total

    def recup_tous_les_matchs(self, inclure_phase_finale=False):
        tous_les_matchs = []
        for poule in self.poules:
            for match in poule.matchs:
                tous_les_matchs.append(match)

        if inclure_phase_finale and self.phase_finale is not None:
            for match in self.phase_finale.recup_vrais_matchs():
                tous_les_matchs.append(match)

        return tous_les_matchs

    def __str__(self):
        return f"Tableau {self.__nom} ({len(self.__inscriptions)} inscrit(s))"


    def vers_dict(self):
        inscriptions_dico = []
        for insc in self.__inscriptions:
            inscriptions_dico.append(insc.vers_dict())

        poules_dico = []
        for p in self.poules:
            poules_dico.append(p.vers_dict())

        return {
            "nom": self.__nom,
            "age_maximum": self.__age_maximum,
            "classement_min": self.__classement_min,
            "classement_max": self.__classement_max,
            "inscriptions_closes": self.__inscriptions_closes,
            "inscriptions": inscriptions_dico,
            "poules": poules_dico,
            "phase_finale": self.phase_finale.vers_dict() if self.phase_finale is not None else None
        }

    @staticmethod
    def depuis_dict(dico, joueurs_par_licence):
        tableau = Tableau(
            nom=dico["nom"],
            age_maximum=dico["age_maximum"],
            classement_min=dico["classement_min"],
            classement_max=dico["classement_max"]
        )

        # Les anciennes sauvegardes utilisaient les mauvaises limites.
        if tableau.nom == "Intermédiaires":
            tableau.__classement_min = "D6"
            tableau.__classement_max = "D0"
        elif tableau.nom == "Confirmés":
            tableau.__classement_min = "C6"

        # On remet les inscriptions avant de fermer les inscriptions si besoin
        for insc_dico in dico["inscriptions"]:
            tableau.__inscriptions.append(Inscription.depuis_dict(insc_dico, tableau, joueurs_par_licence))

        tableau.__inscriptions_closes = dico["inscriptions_closes"]

        for poule_dico in dico["poules"]:
            tableau.poules.append(Poule.depuis_dict(poule_dico, joueurs_par_licence))

        if dico["phase_finale"] is not None:
            tableau.phase_finale = PhaseFinale.depuis_dict(dico["phase_finale"], joueurs_par_licence)

        for poule in tableau.poules:
            poule.cloturee = tableau.phase_finale is not None
            for match in poule.matchs:
                match.verrouille = poule.cloturee
        return tableau
