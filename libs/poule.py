"""
Gestion des matchs et du classement d'une poule.
"""

from libs.match import Match
from libs.exceptions import PermissionRefuseeError


class Poule:

    def __init__(self, nom, joueurs):
        self.nom = nom
        self.joueurs = joueurs
        self.matchs = []

        # Licences des joueurs exclus du classement après abandon.
        self.joueurs_exclus_classement = set()

        self.creer_matchs()

    def creer_matchs(self):
        """Crée tous les matchs entre les joueurs de la poule."""

        self.matchs = []

        for i in range(len(self.joueurs)):
            for j in range(i + 1, len(self.joueurs)):
                match = Match(
                    self.joueurs[i],
                    self.joueurs[j],
                    self.nom,
                    phase="Poule"
                )
                self.matchs.append(match)

    def calculer_statistiques(self, joueurs_a_comparer):
        """Calcule les sets et les points des joueurs sélectionnés."""

        statistiques = {}

        for joueur in joueurs_a_comparer:
            statistiques[joueur.numero_de_licence] = {
                "sets_gagnes": 0,
                "sets_perdus": 0,
                "points_gagnes": 0,
                "points_perdus": 0
            }

        for match in self.matchs:

            if not match.est_termine or match.est_annule:
                continue

            licence1 = match.joueur1.numero_de_licence
            licence2 = match.joueur2.numero_de_licence

            if licence1 in statistiques and licence2 in statistiques:

                for set_joue in match.sets:

                    statistiques[licence1]["points_gagnes"] += set_joue.point1
                    statistiques[licence1]["points_perdus"] += set_joue.point2

                    statistiques[licence2]["points_gagnes"] += set_joue.point2
                    statistiques[licence2]["points_perdus"] += set_joue.point1

                    if set_joue.gagnant_set() == 1:
                        statistiques[licence1]["sets_gagnes"] += 1
                        statistiques[licence2]["sets_perdus"] += 1
                    else:
                        statistiques[licence2]["sets_gagnes"] += 1
                        statistiques[licence1]["sets_perdus"] += 1

        return statistiques

    def enregistrer_abandon(self, joueur, utilisateur):
        """Gère l'abandon d'un joueur selon le nombre de matchs joués."""

        if utilisateur is None:
            raise PermissionRefuseeError(
                "Vous devez être connecté en tant qu'organisateur."
            )

        utilisateur.verifier_permission("organisateur")

        if joueur not in self.joueurs:
            raise ValueError("Ce joueur ne fait pas partie de cette poule.")

        matchs_joueur = [
            match for match in self.matchs
            if match.joueur1 is joueur or match.joueur2 is joueur
        ]

        if not matchs_joueur:
            raise ValueError("Ce joueur n'a aucun match dans cette poule.")

        matchs_joues = [
            match for match in matchs_joueur
            if match.est_termine
            and not match.est_forfait
            and not match.est_annule
        ]

        nombre_joues = len(matchs_joues)
        total_matchs = len(matchs_joueur)

        # Moins de la moitié des matchs joués :
        # tous les résultats du joueur sont annulés.
        if nombre_joues * 2 < total_matchs:

            for match in matchs_joueur:
                if not match.est_annule:
                    match.annuler(utilisateur)

            self.joueurs_exclus_classement.add(
                joueur.numero_de_licence
            )

            return (
                "Abandon enregistré : les résultats de "
                + joueur.nom_complet
                + " sont annulés et le joueur est exclu du classement."
            )

        # La moitié ou plus des matchs joués :
        # les résultats précédents sont conservés.
        # Les matchs restants sont perdus par forfait.
        for match in matchs_joueur:
            if not match.est_termine and not match.est_annule:
                match.enregistrer_forfait(joueur, utilisateur)

        return (
            "Abandon enregistré : les résultats précédents de "
            + joueur.nom_complet
            + " sont conservés et les matchs restants sont perdus par forfait."
        )

    def calculer_rapport_sets(self, statistiques):
        """Calcule le rapport sets gagnés / sets perdus."""

        rapports = {}

        for numero_licence, stats in statistiques.items():

            sets_gagnes = stats["sets_gagnes"]
            sets_perdus = stats["sets_perdus"]

            if sets_perdus == 0:
                rapport = float("inf") if sets_gagnes > 0 else 0
            else:
                rapport = sets_gagnes / sets_perdus

            rapports[numero_licence] = rapport

        return rapports

    def calculer_rapport_points(self, statistiques):
        """Calcule le rapport points gagnés / points perdus."""

        rapports = {}

        for numero_licence, stats in statistiques.items():

            points_gagnes = stats["points_gagnes"]
            points_perdus = stats["points_perdus"]

            if points_perdus == 0:
                rapport = float("inf") if points_gagnes > 0 else 0
            else:
                rapport = points_gagnes / points_perdus

            rapports[numero_licence] = rapport

        return rapports

    def determiner_vainqueur(self, licence_gagnant_tirage=None):
        """
        Détermine le meilleur joueur de la poule.

        En cas d'égalité :
        - Deux joueurs : confrontation directe.
        - Trois joueurs ou plus : rapport de sets.
        - Si nécessaire : rapport de points.
        - Si nécessaire : choix manuel après tirage.
        """

        joueurs_classes = [
            joueur for joueur in self.joueurs
            if joueur.numero_de_licence
            not in self.joueurs_exclus_classement
        ]

        if not joueurs_classes:
            return "Aucun joueur dans cette poule."

        if not self.matchs:
            return "Aucun match dans cette poule."

        matchs_non_termines = [
            match for match in self.matchs
            if not match.est_termine
        ]

        if matchs_non_termines:
            return (
                "\nClassement de " + self.nom
                + " indisponible : tous les matchs ne sont pas terminés.\n"
            )

        # Compter les victoires des joueurs encore classés.
        victoires = {}

        for joueur in joueurs_classes:
            victoires[joueur.numero_de_licence] = 0

        for match in self.matchs:

            if match.est_annule:
                continue

            gagnant = match.get_vainqueur()

            if gagnant is not None:
                licence = gagnant.numero_de_licence

                if licence in victoires:
                    victoires[licence] += 1

        resultat = "\n" + self.nom + " :\n"

        for joueur in joueurs_classes:
            licence = joueur.numero_de_licence
            resultat += (
                joueur.nom_complet + " a "
                + str(victoires[licence]) + " victoire(s)\n"
            )

        max_victoires = max(victoires.values())

        joueurs_a_departager = [
            joueur for joueur in joueurs_classes
            if victoires[joueur.numero_de_licence] == max_victoires
        ]

        if len(joueurs_a_departager) == 1:
            resultat += (
                "Le vainqueur de la " + self.nom
                + " est : " + joueurs_a_departager[0].nom_complet + "\n"
            )
            return resultat

        # Départager deux joueurs par confrontation directe.
        if len(joueurs_a_departager) == 2:

            joueur1, joueur2 = joueurs_a_departager

            for match in self.matchs:

                if match.est_annule:
                    continue

                licences_match = {
                    match.joueur1.numero_de_licence,
                    match.joueur2.numero_de_licence
                }

                licences_recherchees = {
                    joueur1.numero_de_licence,
                    joueur2.numero_de_licence
                }

                if licences_match == licences_recherchees:

                    gagnant = match.get_vainqueur()

                    if gagnant is not None:
                        resultat += (
                            "Après confrontation directe, "
                            + gagnant.nom_complet
                            + " est devant.\n"
                        )
                    else:
                        resultat += (
                            "La confrontation directe est indisponible. "
                            "Un départage manuel est nécessaire.\n"
                        )

                    return resultat

        # Trois joueurs ou plus : départage par rapport de sets.
        statistiques = self.calculer_statistiques(joueurs_a_departager)
        rapports_sets = self.calculer_rapport_sets(statistiques)

        meilleur_rapport_sets = max(rapports_sets.values())

        joueurs_a_departager = [
            joueur for joueur in joueurs_a_departager
            if rapports_sets[joueur.numero_de_licence]
            == meilleur_rapport_sets
        ]

        if len(joueurs_a_departager) == 1:
            resultat += (
                "Après comparaison des rapports de sets, "
                + joueurs_a_departager[0].nom_complet
                + " est devant.\n"
            )
            return resultat

        # Si l'égalité persiste : départage par rapport de points.
        rapports_points = self.calculer_rapport_points(statistiques)

        meilleur_rapport_points = max(
            rapports_points[joueur.numero_de_licence]
            for joueur in joueurs_a_departager
        )

        joueurs_a_departager = [
            joueur for joueur in joueurs_a_departager
            if rapports_points[joueur.numero_de_licence]
            == meilleur_rapport_points
        ]

        if len(joueurs_a_departager) == 1:
            resultat += (
                "Après comparaison des rapports de points, "
                + joueurs_a_departager[0].nom_complet
                + " est devant.\n"
            )
            return resultat

        # Égalité persistante : tirage au sort manuel.
        if licence_gagnant_tirage is not None:

            for joueur in joueurs_a_departager:

                if joueur.numero_de_licence == licence_gagnant_tirage:
                    resultat += (
                        "Après tirage au sort manuel, "
                        + joueur.nom_complet
                        + " est retenu.\n"
                    )
                    return resultat

            raise ValueError(
                "Le joueur choisi ne fait pas partie des joueurs à égalité."
            )

        noms = ", ".join(
            joueur.nom_complet for joueur in joueurs_a_departager
        )

        resultat += (
            "L'égalité persiste après les rapports de sets et de points.\n"
            "Un tirage au sort manuel est nécessaire entre : "
            + noms + ".\n"
        )

        return resultat

    def determiner_classement(self, tirages_manuels=None, utilisateur=None):
        """Retourne le classement complet des joueurs de la poule.

En cas d'égalité persistante, l'organisateur peut fournir
l'ordre des joueurs obtenu par tirage au sort.

tirages_manuels est un dictionnaire :
{
    (licence1, licence2, ...): [licence_dans_l'ordre, ...]
}
"""
        if tirages_manuels is None:
            tirages_manuels = {}
        if tirages_manuels:
            if utilisateur is None:
                raise PermissionRefuseeError(
                    "Seul l'organisateur peut valider un tirage manuel."
                )

            utilisateur.verifier_permission("organisateur")
        if not self.joueurs:
            return []

        if any(not match.est_termine for match in self.matchs):
            raise ValueError(
                "Impossible de calculer le classement : "
                "tous les matchs ne sont pas terminés."
            )

        # Un abandon avant la moitié des matchs annule tous les résultats
        # du joueur : il est donc retiré du classement de la poule.
        joueurs_classes = [
            joueur for joueur in self.joueurs
            if joueur.numero_de_licence
            not in self.joueurs_exclus_classement
        ]

        if not joueurs_classes:
            return []

        # Compter les victoires uniquement pour les joueurs encore classés.
        victoires = {
            joueur.numero_de_licence: 0
            for joueur in joueurs_classes
        }

        for match in self.matchs:

            if match.est_annule:
                continue

            gagnant = match.get_vainqueur()

            if gagnant is not None:
                licence = gagnant.numero_de_licence

                if licence in victoires:
                    victoires[licence] += 1

        # Regrouper les joueurs ayant le même nombre de victoires.
        groupes = {}

        for joueur in joueurs_classes:
            nombre = victoires[joueur.numero_de_licence]
            groupes.setdefault(nombre, []).append(joueur)

        classement = []

        # Traiter les groupes du plus grand nombre de victoires au plus petit.
        for nombre_victoires in sorted(groupes, reverse=True):
            groupe = groupes[nombre_victoires]

            if len(groupe) == 1:
                classement.append(groupe)
                continue

            # Deux joueurs à égalité : confrontation directe.
            if len(groupe) == 2:

                joueur1, joueur2 = groupe

                match_direct = next(
                    (
                        match for match in self.matchs
                        if not match.est_annule
                        and {
                            match.joueur1.numero_de_licence,
                            match.joueur2.numero_de_licence
                        } == {
                            joueur1.numero_de_licence,
                            joueur2.numero_de_licence
                        }
                    ),
                    None
                )

                if match_direct is not None:
                    gagnant = match_direct.get_vainqueur()

                    if gagnant == joueur1:
                        classement.extend([[joueur1], [joueur2]])
                    elif gagnant == joueur2:
                        classement.extend([[joueur2], [joueur1]])
                    else:
                        classement.append(groupe)
                else:
                    classement.append(groupe)

                continue

            # Trois joueurs ou plus : statistiques des confrontations
            # entre les joueurs encore à égalité.
            statistiques = self.calculer_statistiques(groupe)
            rapports_sets = self.calculer_rapport_sets(statistiques)

            sous_groupes = {}

            for joueur in groupe:
                rapport = rapports_sets[joueur.numero_de_licence]
                sous_groupes.setdefault(rapport, []).append(joueur)

            # Classer les rapports de sets du meilleur au moins bon.
            for rapport_sets in sorted(sous_groupes, reverse=True):
                joueurs_egaux = sous_groupes[rapport_sets]

                if len(joueurs_egaux) == 1:
                    classement.append(joueurs_egaux)
                    continue

                # Si l'égalité persiste, comparer les rapports de points.
                # On conserve les statistiques des mêmes confrontations.
                rapports_points = self.calculer_rapport_points(statistiques)
                groupes_points = {}

                for joueur in joueurs_egaux:
                    rapport = rapports_points[joueur.numero_de_licence]
                    groupes_points.setdefault(rapport, []).append(joueur)

                for rapport_points in sorted(groupes_points, reverse=True):
                    joueurs_egaux = groupes_points[rapport_points]

                    if len(joueurs_egaux) == 1:
                        classement.append(joueurs_egaux)
                        continue

                    # L'égalité persiste : vérifier si un tirage manuel a été fourni.
                    licences = tuple(sorted(
                        joueur.numero_de_licence for joueur in joueurs_egaux
                    ))

                    ordre_tirage = tirages_manuels.get(licences)

                    if ordre_tirage is None:
                        # Aucun tirage fourni : on conserve le groupe à égalité.
                        classement.append(joueurs_egaux)
                        continue

                    licences_attendues = {
                        joueur.numero_de_licence for joueur in joueurs_egaux
                    }

                    if (
                            len(ordre_tirage) != len(joueurs_egaux)
                            or set(ordre_tirage) != licences_attendues
                    ):
                        raise ValueError(
                            "L'ordre du tirage doit contenir exactement "
                            "les licences des joueurs à égalité, sans doublon."
                        )

                    joueurs_par_licence = {
                        joueur.numero_de_licence: joueur
                        for joueur in joueurs_egaux
                    }

                    # Ajouter chaque joueur dans l'ordre tiré au sort.
                    for licence in ordre_tirage:
                        classement.append([joueurs_par_licence[licence]])

        return classement