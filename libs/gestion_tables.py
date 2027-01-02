from libs.exceptions import PermissionRefuseeError
from libs.exceptions import PaiementRequisError



class GestionTables:
    def __init__(self, numeros_tables):
        self.__tables = {}
        for numero in numeros_tables:
            if numero in self.__tables:
                raise ValueError("Ce numéro de table existe déjà.")
            self.__tables[numero] = None

    def _verifier_permission(self, utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté pour effectuer cette action.")
        utilisateur.verifier_permission("comite")

    def liberer_matchs_finis(self):
        for numero, match in self.__tables.items():
            if match is not None and match.est_termine:
                self.__tables[numero] = None

    def table_est_libre(self, numero):
        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")
        return self.__tables[numero] is None

    def attribuer_match(self, numero, match, utilisateur):
        self._verifier_permission(utilisateur)
        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")
        if not self.table_est_libre(numero):
            raise ValueError("Cette table est déjà occupée.")
        if match.est_termine or match.est_annule:
            raise ValueError("Ce match est déjà terminé.")
        for match_attribue in self.__tables.values():
            if match_attribue is match:
                raise ValueError("Ce match est déjà attribué à une autre table.")

        listeJoueurs = [match.joueur1, match.joueur2]
        for joueur in listeJoueurs:
            if not joueur.present:
                raise ValueError(f"{joueur.nom_complet} est absent.")
            for autre in self.__tables.values():
                if autre is not None and joueur in (autre.joueur1, autre.joueur2):
                    raise ValueError(f"{joueur.nom_complet} joue déjà sur une autre table.")
            if joueur.statut_financier == "Non payé":
                raise PaiementRequisError("Attribution bloquée : " + str(joueur.nom_complet) + " est 'Non payé' (" + str(joueur.montant_inscription) + " € à régler).")
        #on parcourt la liste des joueurs et on regarde si c'est pas payé, si c'est le cas, lever une erreur

        self.__tables[numero] = match

    def liberer_table(self, numero, utilisateur):
        self._verifier_permission(utilisateur)
        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")
        if self.__tables[numero] is None:
            raise ValueError("Cette table est déjà libre.")
        if not self.__tables[numero].est_termine:
            raise ValueError("Impossible de libérer une table avant la fin du match.")
        self.__tables[numero] = None

    def recuperer_table_match(self, match):
        for numero, match_attribue in self.__tables.items():
            if match_attribue is match:
                return numero
        return None

    @property
    def tables(self):
        return self.__tables.copy()


    def vers_dict(self):
        # On stocke juste l'identifiant du match pour chaque table (ou None si libre)
        resultat = {}
        for numero, match in self.__tables.items():
            if match is None:
                resultat[str(numero)] = None
            else:
                resultat[str(numero)] = match.identifiant
        return resultat

    def charger_depuis_dict(self, dico, matchs_par_id):
        # En json les cles sont toujours des chaines de caracteres, donc on repasse le numero en int
        self.__tables = {}
        for numero_str, id_match in dico.items():
            numero = int(numero_str)
            if id_match is None:
                self.__tables[numero] = None
            else:
                self.__tables[numero] = matchs_par_id.get(id_match)
