"""
Reprise de :
- creer_matchs() (anciennement dans libs/gestion_matchs.py)
- determiner_vainqueurs_poules() (anciennement dans libs/gestion_classements.py)
Permet de gérer les matchs et le classement d'une poule directement en mémoire.
"""



import random
from libs.match import Match
from libs.exceptions import PermissionRefuseeError


class Poule:
    def __init__(self, nom, joueurs,creer_matchs_auto=True):
        self.nom = nom
        self.joueurs = list(joueurs)
        self.matchs = []
        self.cloturee = False
        self.__joueurs_abandonnes = set()
        if creer_matchs_auto:
            self.creer_matchs()

    @property
    def joueurs_abandonnes(self):
        return set(self.__joueurs_abandonnes)

    def creer_matchs(self):
        self.matchs = []
        self.cloturee = False
        self.__joueurs_abandonnes = set()
        for i in range(len(self.joueurs)):
            for j in range(i + 1, len(self.joueurs)):
                match = Match(self.joueurs[i], self.joueurs[j], self.nom, phase="Poule")
                self.matchs.append(match)

    def declarer_abandon(self, joueur, utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError("Seul l'organisateur peut déclarer un abandon.")
        utilisateur.verifier_permission("organisateur")

        if self.cloturee:
            raise ValueError("Cette poule est clôturée.")
        if joueur not in self.joueurs:
            raise ValueError("Ce joueur ne fait pas partie de cette poule.")
        if joueur.numero_de_licence in self.__joueurs_abandonnes:
            raise ValueError("Ce joueur a déjà abandonné.")

        matchs_joueur = []
        for match in self.matchs:
            if match.joueur1 is joueur or match.joueur2 is joueur:
                matchs_joueur.append(match)

        nb_joues = 0
        for match in matchs_joueur:
            if match.est_termine and not match.est_annule:
                nb_joues += 1

        if nb_joues < len(matchs_joueur) / 2:
            for match in matchs_joueur:
                if not match.est_annule:
                    match.annuler_match(utilisateur)
        else:
            for match in matchs_joueur:
                if not match.est_termine:
                    match.enregistrer_forfait(joueur, utilisateur)

        self.__joueurs_abandonnes.add(joueur.numero_de_licence)

    def calculer_statistiques(self, joueurs_a_comparer):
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

            lic1 = match.joueur1.numero_de_licence
            lic2 = match.joueur2.numero_de_licence
            if lic1 in statistiques and lic2 in statistiques:
                for set_joue in match.sets:
                    statistiques[lic1]["points_gagnes"] += set_joue.point1
                    statistiques[lic1]["points_perdus"] += set_joue.point2
                    statistiques[lic2]["points_gagnes"] += set_joue.point2
                    statistiques[lic2]["points_perdus"] += set_joue.point1

                    if set_joue.gagnant_set() == 1:
                        statistiques[lic1]["sets_gagnes"] += 1
                        statistiques[lic2]["sets_perdus"] += 1
                    else:
                        statistiques[lic2]["sets_gagnes"] += 1
                        statistiques[lic1]["sets_perdus"] += 1

        return statistiques

    def calculer_rapport_sets(self, statistiques):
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

    def _match_entre(self, joueur1, joueur2):
        id1 = joueur1.numero_de_licence
        id2 = joueur2.numero_de_licence
        for match in self.matchs:
            m1 = match.joueur1.numero_de_licence
            m2 = match.joueur2.numero_de_licence
            if (m1 == id1 and m2 == id2) or (m1 == id2 and m2 == id1):
                return match
        return None

    def est_terminee(self):
        if len(self.matchs) == 0:
            return False
        for match in self.matchs:
            if not match.est_termine:
                return False
        return True

    def effectuer_tirage_au_sort(self, joueurs):
        copie = list(joueurs)
        random.shuffle(copie)
        return copie

    def _appliquer_tirage_manuel(self, joueurs_egaux, tirages_manuels):
        licences = tuple(sorted(str(j.numero_de_licence) for j in joueurs_egaux))
        ordre_tirage = tirages_manuels.get(licences)
        if ordre_tirage is None:
            licences_brutes = tuple(sorted(j.numero_de_licence for j in joueurs_egaux))
            ordre_tirage = tirages_manuels.get(licences_brutes)
        if ordre_tirage is None:
            return None

        licences_attendues = set()
        joueurs_par_licence = {}
        for j in joueurs_egaux:
            cle = str(j.numero_de_licence)
            licences_attendues.add(cle)
            joueurs_par_licence[cle] = j

        ordre_str = [str(lic) for lic in ordre_tirage]
        if len(ordre_str) != len(joueurs_egaux) or set(ordre_str) != licences_attendues:
            raise ValueError("L'ordre du tirage doit contenir exactement les licences des joueurs à égalité, sans doublon.")

        resultat = []
        for lic in ordre_str:
            resultat.append(joueurs_par_licence[lic])
        return resultat

    def recup_egalites_persistantes(self, tirages_manuels=None, utilisateur=None):
        if tirages_manuels is None:
            tirages_manuels = {}
        victoires = {}
        for joueur in self.joueurs:
            victoires[joueur.numero_de_licence] = 0
        for match in self.matchs:
            gagnant = match.get_vainqueur()
            if gagnant is not None:
                victoires[gagnant.numero_de_licence] += 1

        actifs = [j for j in self.joueurs if j.numero_de_licence not in self.__joueurs_abandonnes]
        niveaux = sorted({victoires[j.numero_de_licence] for j in actifs}, reverse=True)
        egalites = []

        for nb_v in niveaux:
            groupe = [j for j in actifs if victoires[j.numero_de_licence] == nb_v]
            if len(groupe) <= 2:
                continue
            matchs_finis = True
            for i in range(len(groupe)):
                for j in range(i + 1, len(groupe)):
                    m = self._match_entre(groupe[i], groupe[j])
                    if m is None or not m.est_termine:
                        matchs_finis = False
            if not matchs_finis:
                continue

            stats = self.calculer_statistiques(groupe)
            rap_sets = self.calculer_rapport_sets(stats)
            rap_pts = self.calculer_rapport_points(stats)
            sous_groupes = {}
            for joueur in groupe:
                lic = joueur.numero_de_licence
                cle = (rap_sets[lic], rap_pts[lic])
                sous_groupes.setdefault(cle, []).append(joueur)

            for egaux in sous_groupes.values():
                if len(egaux) > 1 and self._appliquer_tirage_manuel(egaux, tirages_manuels) is None:
                    egalites.append(egaux)

        return egalites

    def recup_classement(self, tirages_manuels=None, utilisateur=None):
        if tirages_manuels is None:
            tirages_manuels = {}
        if tirages_manuels:
            if utilisateur is None:
                raise PermissionRefuseeError("Seul l'organisateur peut valider un tirage manuel.")
            utilisateur.verifier_permission("organisateur")
        return self._calculer_classement(tirages_manuels)

    def _calculer_classement(self, tirages_manuels):
        victoires = {}
        for joueur in self.joueurs:
            victoires[joueur.numero_de_licence] = 0

        for match in self.matchs:
            gagnant = match.get_vainqueur()
            if gagnant is not None:
                victoires[gagnant.numero_de_licence] += 1

        actifs = []
        abandonnes = []
        for joueur in self.joueurs:
            if joueur.numero_de_licence in self.__joueurs_abandonnes:
                abandonnes.append(joueur)
            else:
                actifs.append(joueur)

        niveaux_victoires = []
        for joueur in actifs:
            nb = victoires[joueur.numero_de_licence]
            if nb not in niveaux_victoires:
                niveaux_victoires.append(nb)
        niveaux_victoires.sort(reverse=True)

        classement = []
        notes_egalite = []

        for nb_v in niveaux_victoires:
            groupe = []
            for joueur in actifs:
                if victoires[joueur.numero_de_licence] == nb_v:
                    groupe.append(joueur)

            if len(groupe) == 1:
                classement.append(groupe[0])

            elif len(groupe) == 2:
                j1 = groupe[0]
                j2 = groupe[1]
                match = self._match_entre(j1, j2)
                gagnant = match.get_vainqueur() if match is not None else None

                if gagnant is not None and gagnant.numero_de_licence == j2.numero_de_licence:
                    classement.append(j2)
                    classement.append(j1)
                elif gagnant is not None and gagnant.numero_de_licence == j1.numero_de_licence:
                    classement.append(j1)
                    classement.append(j2)
                else:
                    ordre = self._appliquer_tirage_manuel(groupe, tirages_manuels)
                    if ordre is not None:
                        classement.extend(ordre)
                    else:
                        classement.append(j1)
                        classement.append(j2)
                        notes_egalite.append(f"Match pas encore joué ou annulé entre {j1.nom_complet} et {j2.nom_complet}.")

            else:
                stats = self.calculer_statistiques(groupe)
                rap_sets = self.calculer_rapport_sets(stats)
                rap_pts = self.calculer_rapport_points(stats)

                groupes_rapports = {}
                for joueur in groupe:
                    lic = joueur.numero_de_licence
                    cle = (rap_sets[lic], rap_pts[lic])
                    if cle not in groupes_rapports:
                        groupes_rapports[cle] = []
                    groupes_rapports[cle].append(joueur)

                matchs_finis = True
                for i in range(len(groupe)):
                    for j in range(i + 1, len(groupe)):
                        match = self._match_entre(groupe[i], groupe[j])
                        if match is None or not match.est_termine:
                            matchs_finis = False

                for cle in sorted(groupes_rapports.keys(), reverse=True):
                    egaux = groupes_rapports[cle]
                    if len(egaux) == 1:
                        classement.append(egaux[0])
                    else:
                        ordre = self._appliquer_tirage_manuel(egaux, tirages_manuels)
                        if ordre is not None:
                            classement.extend(ordre)
                        else:
                            classement.extend(egaux)
                            if matchs_finis:
                                noms = ", ".join(j.nom_complet for j in egaux)
                                notes_egalite.append(f"Égalité parfaite entre {noms} -> tirage au sort.")

        classement.extend(abandonnes)
        return classement, victoires, notes_egalite

    def recup_qualifies(self, tirages_manuels=None, utilisateur=None):
        if not self.est_terminee():
            raise ValueError(f"La poule '{self.nom}' n'est pas encore terminée.")

        classement, _, notes_egalite = self.recup_classement(tirages_manuels, utilisateur)
        actifs = [j for j in classement if j.numero_de_licence not in self.__joueurs_abandonnes]
        if len(actifs) < 2:
            raise ValueError(f"Pas assez de joueurs actifs dans la poule '{self.nom}'.")

        for note in notes_egalite:
            if "tirage au sort" in note:
                raise ValueError(f"Égalité parfaite non résolue dans '{self.nom}' : tirage manuel requis.")

        return actifs[0], actifs[1]

    def lignes_classement(self, tirages_manuels=None):
        """Résultats à afficher dans le terminal et dans l'interface, même pour le comité."""
        classement, victoires, notes = self._calculer_classement(tirages_manuels or {})
        lignes = []
        termine = self.est_terminee()
        for rang, joueur in enumerate(classement, start=1):
            licence = joueur.numero_de_licence
            statut = ""
            if licence in self.__joueurs_abandonnes:
                statut = "Abandon"
            elif rang <= 2 and termine and not notes:
                statut = "Qualifié"
            lignes.append((rang, joueur.nom_complet, victoires[licence], statut))
        return lignes, notes

    def determiner_vainqueur(self, tirages_manuels=None, utilisateur=None):
        lignes, notes_egalite = self.lignes_classement(tirages_manuels)
        resultat = f"\n=== {self.nom} ===\n"
        for rang, nom, nb_v, statut in lignes:
            resultat += f"{rang}. {nom} - {nb_v} victoire(s)"
            if statut:
                resultat += f" ({statut})"
            resultat += "\n"

        for note in notes_egalite:
            resultat += f"   /!\\ {note}\n"

        return resultat


    def vers_dict(self):
        licences_joueurs = []
        for j in self.joueurs:
            licences_joueurs.append(str(j.numero_de_licence))

        licences_abandons = []
        for lic in self.__joueurs_abandonnes:
            licences_abandons.append(str(lic))

        matchs_dico = []
        for m in self.matchs:
            matchs_dico.append(m.vers_dict())

        return {
            "nom": self.nom,
            "cloturee": self.cloturee,
            "joueurs": licences_joueurs,
            "joueurs_abandonnes": licences_abandons,
            "matchs": matchs_dico
        }

    @staticmethod
    def depuis_dict(dico, joueurs_par_licence):
        joueurs = []
        for lic in dico["joueurs"]:
            joueurs.append(joueurs_par_licence[str(lic)])

        # creer_matchs_auto=False sinon ca genere des nouveaux matchs vides
        poule = Poule(dico["nom"], joueurs, creer_matchs_auto=False)
        poule.cloturee = dico["cloturee"]

        for m_dico in dico["matchs"]:
            poule.matchs.append(Match.depuis_dict(m_dico, joueurs_par_licence))

        # On repasse la liste en set pour les abandons
        poule.__joueurs_abandonnes = set(dico["joueurs_abandonnes"])
        return poule
