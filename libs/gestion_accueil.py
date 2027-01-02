"""Actions du jour J qui touchent plusieurs objets du tournoi : inscription sur place, présence,
clôture des inscriptions, réimport du fichier Excel et libération des tables."""

from libs.exceptions import PermissionRefuseeError
from libs.gestion_tables import GestionTables
from libs.inscription import Inscription
from libs.joueur import Joueur
from libs.match import Match
from libs.tableau import Tableau
from libs.tournoi import Tournoi


class GestionAccueil:
    FILTRES_PRESENCE = ("Tous", "Absents seulement", "Présents seulement")

    def __init__(self, tournoi: Tournoi):
        self.tournoi = tournoi

    def _verifier(self, role):
        utilisateur = self.tournoi.utilisateur
        if utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté pour faire cette action.")
        utilisateur.verifier_permission(role)
        return utilisateur

    def _joueur_ou_none(self, numero_licence):
        for licence, joueur in self.tournoi.joueurs.items():
            if str(licence) == str(numero_licence):
                return joueur
        return None

    def tableaux_du_joueur(self, joueur: Joueur) -> list[Tableau]:
        resultat = []
        for tableau in self.tournoi.tableaux:
            for inscription in tableau.inscriptions:
                if str(inscription.joueur.numero_de_licence) == str(joueur.numero_de_licence):
                    resultat.append(tableau)
        return resultat

    def inscrire_sur_place(self, joueur: Joueur, noms_tableaux: list[str]) -> list[Inscription]:
        """Inscrit le jour J un joueur absent du fichier Excel dans 1 ou 2 tableaux
        (EF-02.6, EF-02.7, EF-02.9, EF-02.11, RM-11, RM-14, RM-17, RM-18).

        Tout ou rien : toutes les règles sont vérifiées avant d'inscrire.

        PRE : aucune.
        POST : renvoie la liste des nouvelles inscriptions, une par tableau choisi ;
               le joueur fait partie du tournoi et son tableau demandé contient les tableaux choisis
               (8 € par tableau). Les noms de tableaux sont comparés sans majuscules ni accents.
               En cas d'exception, le tournoi n'est pas modifié.
        Exceptions : PermissionRefuseeError si personne n'est connecté ;
                     ValueError si la licence est vide ou déjà utilisée, si aucun tableau ou plus de 2 tableaux
                     sont choisis, si le même tableau est choisi deux fois, si un tableau est inconnu ou clôturé,
                     ou si le joueur n'est pas éligible dans un des tableaux.
        """
        self._verifier("comite")
        licence = str(joueur.numero_de_licence or "").strip()
        if licence == "":
            raise ValueError("Le numéro de licence est obligatoire.")
        existant = self._joueur_ou_none(licence)
        if existant is not None:
            raise ValueError(f"La licence {licence} est déjà celle de {existant.nom_complet}.")

        tableaux = [self.tournoi.recup_tableau(nom) for nom in noms_tableaux if str(nom).strip() != ""]
        if len(tableaux) == 0:
            raise ValueError("Choisissez au moins un tableau.")
        if len(tableaux) > 2:
            raise ValueError("Un joueur ne peut pas être inscrit dans plus de 2 tableaux.")
        if len({tableau.nom for tableau in tableaux}) != len(tableaux):
            raise ValueError("Le même tableau a été choisi deux fois.")
        for tableau in tableaux:
            if tableau.inscriptions_closes:
                raise ValueError(f"Les inscriptions du tableau '{tableau.nom}' sont clôturées.")
            if not tableau.est_eligible(joueur, self.tournoi.date_debut):
                raise ValueError(f"{joueur.nom_complet} ({joueur.classement}, {joueur.age} ans) "
                                 f"n'est pas éligible pour le tableau '{tableau.nom}'.")

        joueur.tableau_demande = ", ".join(tableau.nom for tableau in tableaux)
        return [self.tournoi.inscrire_joueur(joueur, tableau) for tableau in tableaux]

    @staticmethod
    def trier_par_presence(joueurs: list[Joueur], filtre: str) -> list[Joueur]:
        if filtre not in GestionAccueil.FILTRES_PRESENCE:
            raise ValueError(f"Filtre de présence inconnu : {filtre}")
        absents = [joueur for joueur in joueurs if not joueur.present]
        presents = [joueur for joueur in joueurs if joueur.present]
        if filtre == "Absents seulement":
            return absents
        if filtre == "Présents seulement":
            return presents
        return list(joueurs)

    def changer_presence(self, numero_licence: str) -> Joueur:
        utilisateur = self._verifier("comite")
        joueur = self.tournoi.recup_joueur_licence(numero_licence)
        for tableau in self.tableaux_du_joueur(joueur):
            for poule in tableau.poules:
                if joueur in poule.joueurs:
                    raise ValueError("Joueur déjà en poule. Utilisez l’abandon pour un départ.")
        if joueur.present:
            joueur.declarer_absent(utilisateur)
        else:
            joueur.valider_presence(utilisateur)
        return joueur

    def changer_cloture(self, nom_tableau: str) -> bool:
        utilisateur = self._verifier("organisateur")
        tableau = self.tournoi.recup_tableau(nom_tableau)
        if tableau.inscriptions_closes:
            tableau.rouvrir_inscriptions(utilisateur)
        else:
            tableau.cloturer_inscriptions(utilisateur)
        return tableau.inscriptions_closes

    def recommencer(self, dico_joueurs: dict[str, Joueur]) -> None:
        self._verifier("organisateur")
        self.tournoi.gestion_appels.appels.clear()
        self.tournoi.ajouter_joueurs(dico_joueurs)
        self.tournoi.gestion_tables = GestionTables(self.tournoi.gestion_tables.tables.keys())

    def ajouter_nouveaux_joueurs(self, dico_joueurs: dict[str, Joueur]) -> list[Joueur]:
        self._verifier("organisateur")
        self.tournoi.erreurs_import = []
        nouveaux = []
        for joueur in dico_joueurs.values():
            ancien = self._joueur_ou_none(joueur.numero_de_licence)
            if ancien is not None:
                if self.tableaux_du_joueur(ancien):
                    continue
                del self.tournoi.joueurs[joueur.numero_de_licence]
            noms = self.tournoi._decouper_tableaux_demandes(joueur.tableau_demande)
            try:
                self.inscrire_sur_place(joueur, noms)
                nouveaux.append(joueur)
            except ValueError as erreur:
                if ancien is not None:
                    self.tournoi.joueurs[ancien.numero_de_licence] = ancien
                self.tournoi.erreurs_import.append(str(erreur))
        return nouveaux

    def feuilles_de_match(self, tableau: Tableau, phase_finale: bool = False) -> list[dict]:
        groupes = []
        if not phase_finale:
            for poule in tableau.poules:
                groupes.append((poule.nom.replace(f"{tableau.nom} - ", ""), list(poule.matchs)))
        elif tableau.phase_finale is not None:
            for nom_tour, tour in zip(tableau.phase_finale.noms_tours, tableau.phase_finale.tours):
                groupes.append((nom_tour, [case.match for case in tour if not case.est_bye]))

        feuilles = []
        for groupe, matchs in groupes:
            for numero, match in enumerate(matchs, start=1):
                if match is None or match.est_termine or match.est_annule:
                    continue
                feuilles.append({"tableau": tableau.nom, "groupe": groupe, "numero": numero,
                                 "table": self.tournoi.gestion_tables.recuperer_table_match(match), "match": match})
        return feuilles

    def liberer_table(self, match: Match) -> int | None:
        utilisateur = self._verifier("comite")
        numero = self.tournoi.gestion_tables.recuperer_table_match(match)
        if numero is None or not match.est_termine:
            return None
        self.tournoi.gestion_tables.liberer_table(numero, utilisateur)
        return numero
