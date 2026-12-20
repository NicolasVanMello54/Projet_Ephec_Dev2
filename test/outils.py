from libs import Joueur
from libs.security.utilisateur import Utilisateur
from libs.tournoi import Tournoi


ORGANISATEUR = Utilisateur("admin", "organisateur")
COMITE = Utilisateur("comite", "comité")

#scores du match qu'on va utiliser pour les tests
#Dans les deux cas, au moins un joueur va gagner
SETS_J1_GAGNE = [(11, 5), (11, 6), (11, 4)]
SETS_J2_GAGNE = [(5, 11), (6, 11), (4, 11)]

# valeurs par defaut pour creer un joueur

def creer_joueur(licence, nom="Dupont", prenom="Jean", club=None, classement="C2", tableau="Intermédiaires", paye=True, date_naissance="2000-01-01"):
    #Chaque joueur recoit un club different si aucun club n'est donné ie son club+num_licence pour en faire des données differentes
    if club is None:
        club= "Club" + str(licence)
    return Joueur(nom, prenom, str(licence), club, classement, date_naissance, tableau, statut_financier="Payé" if paye else "Non payé")

# seul l'organisateur peut creer un tournoi et ajouter des joueurs
def creer_tournoi(joueurs, utilisateur=ORGANISATEUR):
    tournoi = Tournoi(utilisateur=utilisateur)
    tournoi.ajouter_joueurs({joueur.numero_de_licence: joueur for joueur in joueurs})
    return tournoi