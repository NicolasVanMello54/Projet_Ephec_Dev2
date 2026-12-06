
from libs.exceptions import PermissionRefuseeError


class GestionTables:

    def __init__(self, numeros_tables):
        self.__tables = {}

        for numero in numeros_tables:
            if numero in self.__tables:
                raise ValueError("Ce numéro de table existe déjà.")

            self.__tables[numero] = None

    def _verifier_permission(self, utilisateur):
        """Seuls l'organisateur et le comité peuvent gérer les tables."""

        if utilisateur is None:
            raise PermissionRefuseeError(
                "Vous devez être connecté pour effectuer cette action."
            )

        utilisateur.verifier_permission("comite")

    def table_est_libre(self, numero):
        """Vérifie si une table est disponible."""

        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")

        return self.__tables[numero] is None

    def attribuer_match(self, numero, match, utilisateur):
        """Attribue un match à une table disponible."""

        self._verifier_permission(utilisateur)

        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")

        if not self.table_est_libre(numero):
            raise ValueError("Cette table est déjà occupée.")

        if match.est_termine:
            raise ValueError("Ce match est déjà terminé.")

        for match_attribue in self.__tables.values():
            if match_attribue is match:
                raise ValueError(
                    "Ce match est déjà attribué à une autre table."
                )

        self.__tables[numero] = match

    def liberer_table(self, numero, utilisateur):
        """Libère une table après la fin du match."""

        self._verifier_permission(utilisateur)

        if numero not in self.__tables:
            raise ValueError("Cette table n'existe pas.")

        if self.__tables[numero] is None:
            raise ValueError("Cette table est déjà libre.")

        if not self.__tables[numero].est_termine:
            raise ValueError(
                "Impossible de libérer une table avant la fin du match."
            )

        self.__tables[numero] = None

    def recuperer_table_match(self, match):
        """Retourne le numéro de table associé à un match."""

        for numero, match_attribue in self.__tables.items():
            if match_attribue is match:
                return numero

        return None

    @property
    def tables(self):
        """Retourne une copie du dictionnaire des tables."""

        return self.__tables.copy()
