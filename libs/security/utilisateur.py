"""
Représente un utilisateur connecté à l'application (EF-01).
"""

from libs.exceptions import AllErrors, PermissionRefuseeError


class Utilisateur:
    ROLES_VALIDES = ("organisateur", "comite")

    def __init__(self, username, role):
        username_propre = AllErrors.verify_str(username, "username")
        role_propre = AllErrors.verify_str(role, "role").lower()

        if role_propre not in self.ROLES_VALIDES:
            raise ValueError(
                f"Rôle invalide : '{role}'. Les rôles autorisés sont : {self.ROLES_VALIDES}"
            )

        self.__username = username_propre
        self.__role = role_propre

    @property
    def username(self):
        return self.__username

    @property
    def role(self):
        return self.__role

    def est_organisateur(self):
        """Retourne True si l'utilisateur est organisateur, sinon False."""
        return self.__role == "organisateur"

    def verifier_permission(self, role_requis):
        """Bloque l'action si l'utilisateur n'a pas le rôle nécessaire (EF-01.2)."""
        role_requis = AllErrors.verify_str(role_requis, "role_requis").lower()

        if role_requis not in self.ROLES_VALIDES:
            raise ValueError(f"Rôle requis invalide : '{role_requis}'")

        # L'organisateur a tous les droits ; seul le comité est bloqué sur une action réservée
        if role_requis == "organisateur" and not self.est_organisateur():
            raise PermissionRefuseeError(
                f"Accès refusé : '{self.__username}' ({self.__role}) ne peut pas effectuer cette action."
            )

    def __str__(self):
        return f"{self.__username} ({self.__role})"