"""
La conversion tournoi <-> JSON est faite par les classes elles-mêmes (Tournoi.vers_dict / Tournoi.depuis_dict).
Ce module ajoute autour :
    * la copie de la version précédente (tournoi.json.bak) avant chaque sauvegarde ;
    * les archives (data/sauvegardes/) avant de recommencer un tournoi ou de restaurer une sauvegarde ;
    * les tirages au sort manuels de l'interface, qui ne font pas partie de l'objet Tournoi.
Le fichier Excel des joueurs n'est jamais modifié.
"""

import glob
import os
import shutil
from datetime import datetime

from libs.gestion_json import GestionJson
from libs.tournoi import Tournoi


class GestionSauvegardes:
    NB_ARCHIVES_MAX = 20

    def __init__(self, chemin="data/tournoi.json", dossier_archives="data/sauvegardes"):
        self.chemin = chemin
        self.version = None
        self.chemin_precedent = chemin + ".bak"
        self.dossier_archives = dossier_archives

    def existe(self):
        return os.path.exists(self.chemin)

    # Sauvegarde et chargement
    def sauvegarder(self, tournoi, tirages_manuels=None, fichier_excel=None):
        """Écrit le tournoi dans tournoi.json. L'ancienne version est d'abord copiée dans tournoi.json.bak."""
        donnees = tournoi.vers_dict()
        donnees["tirages_manuels"] = self._tirages_vers_json(tirages_manuels or {})
        donnees["fichier_excel"] = fichier_excel
        donnees["enregistre_le"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        dossier = os.path.dirname(self.chemin)
        if dossier:
            os.makedirs(dossier, exist_ok=True)
        # Le mode x échoue si un autre poste écrit déjà.
        verrou = self.chemin + ".lock"
        self.creer_verrou(verrou)
        try:
            self.verifier_version()
            if self.existe():
                shutil.copy2(self.chemin, self.chemin_precedent)
            GestionJson.ecrire_json(self.chemin, donnees)
            self.version = GestionJson.lire_json(self.chemin)
        finally:
            os.remove(verrou)

    def creer_verrou(self, chemin):
        try:
            with open(chemin, "x") as fichier:
                fichier.write("Sauvegarde en cours")
        except FileExistsError:
            raise OSError("Une autre sauvegarde est en cours. Réessayez dans quelques secondes.")

    def verifier_version(self):
        version_actuelle = GestionJson.lire_json(self.chemin)
        if version_actuelle != self.version:
            raise ValueError("Le fichier a changé sur un autre poste. Fermez puis rouvrez le tournoi avant de continuer.")

    def charger(self, chemin=None, utilisateur=None):
        """Relit une sauvegarde. Renvoie (tournoi, tirages_manuels, fichier_excel).
        Lève ValueError si le fichier n'existe pas ou n'est pas une sauvegarde valide."""
        chemin = chemin or self.chemin
        donnees = GestionJson.lire_json(chemin)
        if donnees is None:
            raise ValueError(f"La sauvegarde {chemin} n'existe pas.")
        try:
            tournoi = Tournoi.depuis_dict(donnees, utilisateur=utilisateur)
            if not tournoi.tableaux:
                raise ValueError("Aucun tableau dans la sauvegarde.")
            tirages = self._tirages_depuis_json(donnees.get("tirages_manuels", {}))
        except (KeyError, IndexError, TypeError, AttributeError) as erreur:
            raise ValueError(f"La sauvegarde {chemin} est incomplète : {erreur}")
        if chemin == self.chemin:
            self.version = donnees
        return tournoi, tirages, donnees.get("fichier_excel")

    # Archives
    def archiver(self, prefixe="tournoi", raison=None):
        if not self.existe():
            return None
        verrou = self.chemin + ".lock"
        self.creer_verrou(verrou)
        try:
            return self._deplacer_archive(prefixe, raison)
        finally:
            os.remove(verrou)

    def _deplacer_archive(self, prefixe, raison):
        """Déplace tournoi.json dans le dossier des archives.

        PRE : aucune.
        POST : renvoie le chemin de l'archive « <prefixe>_<date>_<heure>.json », ou None s'il n'y avait rien
               à archiver ; tournoi.json n'existe plus. Si le fichier est lisible, l'archive retient aussi
               la raison et la date de l'archivage (affichées dans la fenêtre « Restaurer une sauvegarde »).
               Un fichier illisible est déplacé tel quel. Seules les 20 archives les plus récentes sont gardées.
        """
        if not self.existe():
            return None
        os.makedirs(self.dossier_archives, exist_ok=True)

        horodatage = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        destination = os.path.join(self.dossier_archives, f"{prefixe}_{horodatage}.json")
        numero = 2
        while os.path.exists(destination):           # deux archives dans la même seconde
            destination = os.path.join(self.dossier_archives, f"{prefixe}_{horodatage}_{numero}.json")
            numero += 1

        try:
            donnees = GestionJson.lire_json(self.chemin, defaut={})
        except ValueError:
            donnees = None
        if prefixe != "tournoi_illisible":
            self.verifier_version()
        if not isinstance(donnees, dict) or prefixe == "tournoi_illisible":
            shutil.move(self.chemin, destination)
        else:
            donnees["archive"] = {"raison": raison or "Archive", "archive_le": datetime.now().strftime("%d/%m/%Y %H:%M:%S")}
            GestionJson.ecrire_json(destination, donnees)
            os.remove(self.chemin)
        self.version = None
        self._supprimer_vieilles_archives()
        return destination

    def _supprimer_vieilles_archives(self):
        for ancienne in self.lister_archives()[self.NB_ARCHIVES_MAX:]:
            os.remove(ancienne["chemin"])

    def lister_archives(self):
        """Liste les archives, de la plus récente à la plus ancienne, avec un résumé de chacune."""
        chemins = glob.glob(os.path.join(self.dossier_archives, "*.json"))
        chemins.sort(key=os.path.getmtime, reverse=True)
        return [self.resumer(chemin) for chemin in chemins]

    def resumer(self, chemin):
        """Résumé d'une sauvegarde pour la fenêtre « Restaurer une sauvegarde »."""
        try:
            self.charger(chemin)
            donnees = GestionJson.lire_json(chemin, defaut={})
        except ValueError:
            return {"chemin": chemin, "date": "?", "nb_joueurs": 0, "nb_matchs_joues": 0, "lisible": False,
                    "raison": "Fichier illisible", "etat": []}

        nb_matchs_joues = 0
        for tableau in donnees.get("tableaux", []):
            for poule in tableau.get("poules", []):
                for match in poule.get("matchs", []):
                    if match.get("est_termine"):
                        nb_matchs_joues += 1

        return {
            "chemin": chemin,
            "date": donnees.get("enregistre_le", "?"),
            "nb_joueurs": len(donnees.get("joueurs", {})),
            "nb_matchs_joues": nb_matchs_joues,
            "lisible": True,
            "raison": donnees.get("archive", {}).get("raison"),
            "etat": [self._ou_en_etait(tableau) for tableau in donnees.get("tableaux", [])],
        }

    @staticmethod
    def _ou_en_etait(tableau):
        """Une ligne qui dit où en était un tableau dans la sauvegarde : inscriptions, poules ou phase finale."""
        nom = tableau.get("nom", "?")
        poules = tableau.get("poules", [])
        if len(poules) == 0:
            cloture = ", clôturées" if tableau.get("inscriptions_closes") else ""
            return f"{nom} : inscriptions ({len(tableau.get('inscriptions', []))} inscrit(s){cloture})"

        phase_finale = tableau.get("phase_finale")
        if phase_finale is not None:
            for nom_tour, tour in zip(phase_finale.get("noms_tours", []), phase_finale.get("tours", [])):
                for case in tour:
                    match = case.get("match")
                    en_attente = match is None and not case.get("est_bye")
                    if en_attente or (match is not None and not match.get("est_termine") and not match.get("est_annule")):
                        return f"{nom} : phase finale, {nom_tour}"
            return f"{nom} : phase finale terminée"

        matchs = [match for poule in poules for match in poule.get("matchs", [])]
        joues = len([match for match in matchs if match.get("est_termine")])
        return f"{nom} : {len(poules)} poule(s), {joues}/{len(matchs)} match(s) joué(s)"

    # Tirages au sort manuels

    @staticmethod
    def _tirages_vers_json(tirages_manuels):
        # Dans gui.py : {tableau: {poule: {(licences triées): [ordre]}}}.
        # JSON n'accepte pas les tuples comme clés : on écrit une liste de paires [licences, ordre].
        resultat = {}
        for nom_tableau, par_poule in tirages_manuels.items():
            resultat[nom_tableau] = {}
            for nom_poule, tirages in par_poule.items():
                resultat[nom_tableau][nom_poule] = [[list(cle), list(ordre)] for cle, ordre in tirages.items()]
        return resultat

    @staticmethod
    def _tirages_depuis_json(donnees):
        resultat = {}
        for nom_tableau, par_poule in donnees.items():
            resultat[nom_tableau] = {}
            for nom_poule, paires in par_poule.items():
                resultat[nom_tableau][nom_poule] = {tuple(cle): list(ordre) for cle, ordre in paires}
        return resultat
