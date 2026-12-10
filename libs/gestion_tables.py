from libs.exceptions import PaiementRequisError

class GestionTables:

    def __init__(self, numeros_tables):
        self.__tables = {}

        for numero in numeros_tables:
            self.__tables[numero] = None
    def table_est_libre(self, numero):
        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")

        return self.__tables[numero] is None
    def attribuer_match(self, numero, match):
        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")

        if not self.table_est_libre(numero):
            raise ValueError("Cette table est déjà occupée.")

        if match.est_termine:
            raise ValueError("Ce match est déjà terminé.")

        listeJoueurs = [match.joueur1, match.joueur2]
        for joueur in listeJoueurs:
            if joueur.statut_financier == "Non payé":
                raise PaiementRequisError("Attribution bloquée : " + str(joueur.nom_complet) + " est 'Non payé' (" + str(joueur.montant_inscription) + " € à régler).")
        #on parcourt la liste des joueurs et on regarde si c'est pas payé, si c'est le cas, lever une erreur

        self.__tables[numero] = match
    def liberer_table(self, numero):
        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")

        if self.__tables[numero] is None:
            raise ValueError("Cette table est déjà libre.")

        if not self.__tables[numero].est_termine:
            raise ValueError("Le match n'est pas encore terminé.")

        self.__tables[numero] = None