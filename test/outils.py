"""Objets communs aux fichiers de tests (joueurs, utilisateurs, scores)."""
from libs.joueur import Joueur
from libs.security.utilisateur import Utilisateur
from libs.tournoi import Tournoi

ORGANISATEUR = Utilisateur("admin", "organisateur")
COMITE = Utilisateur("comite", "comite")

# Scores de match prêts à l'emploi : le joueur 1 gagne (ou perd) 3 sets à 0
SETS_J1_GAGNE = [(11, 5), (11, 6), (11, 4)]
SETS_J2_GAGNE = [(5, 11), (6, 11), (4, 11)]


def creer_joueur(licence, nom="Dupont", prenom="Jean", club=None, classement="C2",
                 tableau="Intermédiaires", paye=True, date_naissance="2000-01-01"):
    """Crée un joueur adulte, payé par défaut, inscrit dans le tableau demandé.

    Si aucun club n'est donné, chaque joueur reçoit un club différent : la génération
    des poules ne fait donc aucun échange pour éviter deux joueurs du même club.
    """
    if club is None:
        club = "Club " + str(licence)
    return Joueur(nom, prenom, str(licence), club, classement, date_naissance, tableau,
                  statut_financier="Payé" if paye else "Non payé")


def creer_tournoi(joueurs, utilisateur=ORGANISATEUR):
    """Crée un tournoi connecté avec l'utilisateur donné et y inscrit les joueurs."""
    tournoi = Tournoi(utilisateur=utilisateur)
    tournoi.ajouter_joueurs({joueur.numero_de_licence: joueur for joueur in joueurs})
    return tournoi