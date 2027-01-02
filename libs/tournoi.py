"""
Reprise de :
- La classe TableauJoueurs et ses recherches (anciennement dans libs/gestion_donnees.py)
- La génération aléatoire des groupes (anciennement dans libs/gestion_groupes.py)
Centralise les joueurs, les poules et le classement global sans passer par des fichiers Excel intermédiaires.
"""




import unicodedata
from datetime import date
from calendar import monthrange
from libs.tableau import Tableau
from libs.inscription import Inscription
from libs.gestion_tables import GestionTables
from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError
from libs.joueur import Joueur
from libs.gestion_json import GestionJson
from libs.gestion_appels import GestionAppels


class Tournoi:
    def __init__(self, nom="Tournoi TTC Les Raquettes du Bois", date_debut=None, utilisateur=None, numeros_tables=None):
        self.__nom = nom
        if date_debut is None:
            self.__date_debut = date.today()
        elif isinstance(date_debut, str):
            self.__date_debut = date.fromisoformat(date_debut)
        else:
            self.__date_debut = date_debut

        self.__joueurs = {}
        self.__utilisateur = utilisateur
        self.__tableaux = self._creer_tableaux_par_defaut()
        self.erreurs_import = []

        if numeros_tables is None:
            numeros_tables = range(1, 17)
        self.gestion_tables = GestionTables(numeros_tables)
        self.gestion_appels = GestionAppels()

    @staticmethod
    def _creer_tableaux_par_defaut():
        return [
            Tableau("Jeunes", age_maximum=14, classement_min="NC", classement_max="A0"),
            Tableau("Débutants", age_maximum=None, classement_min="NC", classement_max="E0"),
            Tableau("Intermédiaires", age_maximum=None, classement_min="D6", classement_max="D0"),
            Tableau("Confirmés", age_maximum=None, classement_min="C6", classement_max="A0")
        ]

    @property
    def nom(self):
        return self.__nom

    @property
    def date_debut(self):
        return self.__date_debut

    @property
    def joueurs(self):
        return self.__joueurs

    @property
    def tableaux(self):
        return self.__tableaux.copy()

    @property
    def noms_tableaux(self):
        return [tableau.nom for tableau in self.__tableaux]

    @property
    def utilisateur(self):
        return self.__utilisateur

    @property
    def poules(self):
        toutes = []
        for tableau in self.__tableaux:
            toutes.extend(tableau.poules)
        return toutes

    def definir_utilisateur(self, utilisateur):
        self.__utilisateur = utilisateur

    def _verifier_organisateur(self):
        if self.__utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté en tant qu'organisateur.")
        self.__utilisateur.verifier_permission("organisateur")

    @staticmethod
    def _normaliser_nom(texte):
        if texte is None:
            return ""
        propre = str(texte).strip().lower()
        propre = unicodedata.normalize("NFD", propre)
        resultat = ""
        for caractere in propre:
            if unicodedata.category(caractere) != "Mn":
                resultat += caractere
        if resultat.endswith("s"):
            resultat = resultat[:-1]
        return resultat

    @staticmethod
    def _decouper_tableaux_demandes(tableau_demande):
        if tableau_demande is None:
            return []
        texte = str(tableau_demande)
        for separateur in (";", "/", "+"):
            texte = texte.replace(separateur, ",")
        noms = []
        for morceau in texte.split(","):
            propre = morceau.strip()
            if propre != "":
                noms.append(propre)
        return noms

    def ajouter_joueurs(self, dico_joueurs):
        self.__joueurs = {}
        self.__tableaux = self._creer_tableaux_par_defaut()
        self.erreurs_import = []

        for joueur in dico_joueurs.values():
            noms_tableaux = self._decouper_tableaux_demandes(joueur.tableau_demande)
            # Une fiche refusée reste recherchable, sans frais d'inscription.
            self.__joueurs[joueur.numero_de_licence] = joueur
            joueur.tableau_demande = ""
            if not noms_tableaux:
                self.erreurs_import.append(f"{joueur.nom_complet} : aucun tableau choisi.")
            for nom_tableau in noms_tableaux:
                try:
                    self.inscrire_joueur(joueur, nom_tableau)
                except ValueError as erreur:
                    self.erreurs_import.append(str(erreur))

    def recup_tableau(self, nom):
        cible = self._normaliser_nom(nom)
        for tableau in self.__tableaux:
            if self._normaliser_nom(tableau.nom) == cible:
                return tableau
        raise ValueError(f"Le tableau '{nom}' n'existe pas.")

    def _nb_inscriptions_joueur(self, joueur):
        total = 0
        for tableau in self.__tableaux:
            for inscription in tableau.inscriptions:
                if inscription.joueur.numero_de_licence == joueur.numero_de_licence:
                    total += 1
        return total

    def inscrire_joueur(self, joueur, tableau, date_rec=None):
        if isinstance(tableau, str):
            tableau = self.recup_tableau(tableau)

        if tableau not in self.__tableaux:
            raise ValueError("Ce tableau ne fait pas partie du tournoi.")

        if self._nb_inscriptions_joueur(joueur) >= 2:
            raise ValueError(f"{joueur.nom_complet} est déjà inscrit dans 2 tableaux (maximum autorisé).")

        if not tableau.est_eligible(joueur, self.date_debut):
            raise ValueError(f"{joueur.nom_complet} ({joueur.classement}, {joueur.age} ans) n'est pas éligible pour le tableau '{tableau.nom}'.")

        inscription = Inscription(joueur, tableau, date_reception=date_rec)
        if date_rec is not None:
            debut = self.date_debut
            mois = debut.month - 2
            annee = debut.year
            if mois < 1:
                mois += 12
                annee -= 1
            dernier_jour = monthrange(annee, mois)[1]
            ouverture = date(annee, mois, min(debut.day, dernier_jour))
            if not ouverture <= inscription.date_reception <= debut:
                raise ValueError("Inscription hors délai.")
        tableau.ajouter_inscription(inscription)

        if joueur.numero_de_licence not in self.__joueurs:
            self.__joueurs[joueur.numero_de_licence] = joueur

        joueur.tableau_demande = ", ".join(t.nom for t in self.tableaux if joueur in t.recup_joueurs_inscrits())
        return inscription

    def recup_tous_les_joueurs(self):
        return list(self.__joueurs.values())

    def recup_joueur_licence(self, numero_licence):
        for licence, joueur in self.__joueurs.items():
            if str(licence) == str(numero_licence):
                return joueur
        raise JoueurIntrouvable(f"Le joueur avec le numéro de licence {numero_licence} est introuvable.")

    def recup_joueurs_par_nom(self, nom):
        resultat = []
        for joueur in self.__joueurs.values():
            if nom.lower() in joueur.nom.lower():
                resultat.append(joueur)
        return resultat

    def recup_joueurs_par_club(self, club):
        resultat = []
        for joueur in self.__joueurs.values():
            if joueur.club == club:
                resultat.append(joueur)
        return resultat

    def recup_joueurs_par_tableau(self, nom_tableau):
        tableau = self.recup_tableau(nom_tableau)
        return tableau.recup_joueurs_inscrits()

    def recup_poule(self, nom_poule):
        for tableau in self.__tableaux:
            for poule in tableau.poules:
                if poule.nom == nom_poule:
                    return poule
        raise ValueError(f"La poule '{nom_poule}' n'existe pas.")

    def recup_poule_du_joueur(self, joueur, nom_tableau=None):
        if nom_tableau is not None:
            return self.recup_tableau(nom_tableau).recup_poule_du_joueur(joueur)
        for tableau in self.__tableaux:
            for poule in tableau.poules:
                if joueur in poule.joueurs:
                    return poule
        raise JoueurIntrouvable(f"{joueur.nom_complet} n'est dans aucune poule.")

    def verifier_tables(self, tableau):
        for match in tableau.recup_tous_les_matchs():
            if self.gestion_tables.recuperer_table_match(match) is not None or match.identifiant in self.gestion_appels.appels:
                raise ValueError(f"{tableau.nom} : une table ou un appel est déjà en cours.")

    def deplacer_joueur(self, joueur, nom_poule_cible, nom_tableau=None, partenaire=None):
        self._verifier_organisateur()
        if nom_tableau is not None:
            tableau = self.recup_tableau(nom_tableau)
            self.verifier_tables(tableau)
            return tableau.deplacer_joueur(joueur, nom_poule_cible, self.__utilisateur, partenaire)

        for tableau in self.__tableaux:
            for poule in tableau.poules:
                if poule.nom == nom_poule_cible:
                    self.verifier_tables(tableau)
                    return tableau.deplacer_joueur(joueur, nom_poule_cible, self.__utilisateur, partenaire)
        raise ValueError(f"La poule '{nom_poule_cible}' n'existe pas.")

    @staticmethod
    def cle_classement(classement):
        return Tableau._cle_classement(classement)

    def generer_poules(self, taille_poule=4, nom_tableau=None):
        self._verifier_organisateur()
        if nom_tableau is not None:
            tableau = self.recup_tableau(nom_tableau)
            self.verifier_tables(tableau)
            return tableau.generer_poules(taille_poule, self.__utilisateur)

        poules_generees = []
        # Vérifier toutes les catégories avant de modifier la première.
        a_generer = []
        for tableau in self.tableaux:
            nombre = len(tableau.recup_joueurs_valides())
            if nombre == 0 and not tableau.poules:
                continue
            self.verifier_tables(tableau)
            tableau.verifier_modification()
            if nombre in (0, 1, 2, 5):
                raise ValueError(f"{tableau.nom} : impossible de répartir {nombre} joueur(s).")
            a_generer.append(tableau)
        if not a_generer:
            raise ValueError("Aucun joueur valide.")
        for tableau in a_generer:
            poules_generees.extend(tableau.generer_poules(taille_poule, self.utilisateur))
        return poules_generees

    def generer_phase_finale(self, nom_tableau, tirages_manuels_par_poule=None):
        self._verifier_organisateur()
        tableau = self.recup_tableau(nom_tableau)
        return tableau.generer_phase_finale(self.__utilisateur, tirages_manuels_par_poule)

    def recup_tous_les_matchs(self, inclure_phase_finale=False, nom_tableau=None):
        if nom_tableau is not None:
            tableau = self.recup_tableau(nom_tableau)
            return tableau.recup_tous_les_matchs(inclure_phase_finale)

        tous_les_matchs = []
        for tableau in self.__tableaux:
            tous_les_matchs.extend(tableau.recup_tous_les_matchs(inclure_phase_finale))
        return tous_les_matchs

    def determiner_classement_complet(self, tirages_manuels_par_poule=None, nom_tableau=None):
        if tirages_manuels_par_poule is None:
            tirages_manuels_par_poule = {}

        if nom_tableau is not None:
            tableau = self.recup_tableau(nom_tableau)
            return tableau.determiner_classement_complet(tirages_manuels_par_poule, self.__utilisateur)

        resultat_total = ""
        for tableau in self.__tableaux:
            if len(tableau.poules) > 0:
                tirages_tab = tirages_manuels_par_poule.get(tableau.nom, tirages_manuels_par_poule)
                resultat_total += tableau.determiner_classement_complet(tirages_tab, self.__utilisateur)

        if resultat_total == "":
            return "Aucune poule générée."
        return resultat_total


    def vers_dict(self):
        joueurs_dico = {}
        for licence, joueur in self.__joueurs.items():
            joueurs_dico[str(licence)] = joueur.vers_dict()

        tableaux_dico = []
        for tableau in self.__tableaux:
            tableaux_dico.append(tableau.vers_dict())

        return {
            "nom": self.__nom,
            "date_debut": self.__date_debut.isoformat(),
            "joueurs": joueurs_dico,
            "tableaux": tableaux_dico,
            "tables": self.gestion_tables.vers_dict(),
            "appels": self.gestion_appels.vers_dict(),
            "erreurs_import": self.erreurs_import
        }

    @staticmethod
    def depuis_dict(dico, utilisateur=None):
        tournoi = Tournoi(
            nom=dico["nom"],
            date_debut=dico["date_debut"],
            utilisateur=utilisateur
        )

        # 1. On recree d'abord tous les joueurs une seule fois
        joueurs_par_licence = {}
        for licence, j_dico in dico["joueurs"].items():
            joueurs_par_licence[str(licence)] = Joueur.depuis_dict(j_dico)
        tournoi.__joueurs = joueurs_par_licence

        # 2. On recree les tableaux (avec leurs inscriptions, poules, matchs et phases finales)
        tournoi.__tableaux = []
        for tab_dico in dico["tableaux"]:
            tournoi.__tableaux.append(Tableau.depuis_dict(tab_dico, joueurs_par_licence))

        tournoi.erreurs_import = list(dico.get("erreurs_import", []))

        # 3. On fait un petit dico {id_match: objet_Match} pour reconnecter les tables de jeu
        matchs_par_id = {}
        for match in tournoi.recup_tous_les_matchs(inclure_phase_finale=True):
            matchs_par_id[match.identifiant] = match

        tournoi.gestion_tables.charger_depuis_dict(dico["tables"], matchs_par_id)
        tournoi.gestion_tables.liberer_matchs_finis()
        tournoi.gestion_appels = GestionAppels.depuis_dict(dico.get("appels", {}))
        return tournoi

    def sauvegarder(self, chemin="data/tournoi.json"):
        donnees = self.vers_dict()
        GestionJson.ecrire_json(chemin, donnees)

    @staticmethod
    def charger(chemin="data/tournoi.json", utilisateur=None):
        donnees = GestionJson.lire_json(chemin, defaut=None)
        if donnees is None:
            # Premier lancement : pas encore de fichier, on part d'un tournoi vide
            return Tournoi(utilisateur=utilisateur)
        return Tournoi.depuis_dict(donnees, utilisateur=utilisateur)
