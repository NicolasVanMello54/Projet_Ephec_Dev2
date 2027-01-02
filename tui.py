from getpass import getpass
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.security.gestion_auth import GestionAuth
from libs.gestion_sauvegarde import GestionSauvegardes
from libs.gestion_accueil import GestionAccueil

sauvegardes = GestionSauvegardes()


def enregistrer(tournoi):
    sauvegardes.sauvegarder(tournoi, tournoi.tirages, tournoi.fichier_excel)


def se_connecter(auth):
    while True:
        print("\n=== CONNEXION ===")
        identifiant = input("Identifiant : ").strip()
        mdp = getpass("Mot de passe : ").strip()
        try:
            utilisateur = auth.authentifier(identifiant, mdp)
            print(f"Connecté en tant que {utilisateur}")
            return utilisateur
        except Exception as e:
            print(f"Erreur : {e}")


def demander_sets():
    saisie = input("Sets (ex: 11-7 11-5 11-8) : ").strip()
    sets = []
    for morceau in saisie.split():
        p1, p2 = morceau.split("-")
        sets.append((int(p1), int(p2)))
    return sets


def choisir_tableau(tournoi):
    print("\n--- Tableaux disponibles ---")
    noms = tournoi.noms_tableaux
    for i, nom in enumerate(noms, start=1):
        print(f"{i}. {nom}")

    choix = int(input("Numéro du tableau : "))
    if 1 <= choix <= len(noms):
        return noms[choix - 1]
    print("Numéro invalide.")
    return None


def charger_joueurs(tournoi):
    tournoi.utilisateur.verifier_permission("organisateur")
    chemin = input("Chemin du fichier Excel [data/joueurs.xlsx] : ").strip()
    if chemin == "":
        chemin = "data/joueurs.xlsx"

    joueurs = GestionExcel.lire_joueurs(chemin)
    if not joueurs:
        raise ValueError("Le fichier est vide.")
    if tournoi.joueurs:
        if input("Archiver puis remplacer le tournoi actuel ? (o/n) : ").lower() != "o":
            return
        sauvegardes.archiver("avant_import")
    GestionAccueil(tournoi).recommencer(joueurs)
    tournoi.fichier_excel = chemin
    tournoi.tirages = {}
    enregistrer(tournoi)
    print(f"{len(tournoi.recup_tous_les_joueurs())} joueurs chargés.")

    if len(tournoi.erreurs_import) > 0:
        print(f"Attention : {len(tournoi.erreurs_import)} inscription(s) refusée(s).")


def afficher_joueurs(tableau):
    joueurs = tableau.recup_joueurs_inscrits()
    if len(joueurs) == 0:
        print("Aucun joueur inscrit dans ce tableau.")
        return

    print(f"\n--- Joueurs ({tableau.nom}) ---")
    for j in joueurs:
        print(f"- {j.nom_complet} | Licence : {j.numero_de_licence} | {j.classement} | {j.club} | {j.statut_financier}")


def valider_paiement(tournoi):
    licence = input("Numéro de licence du joueur : ").strip()
    joueur = tournoi.recup_joueur_licence(licence)
    joueur.valider_paiement()
    enregistrer(tournoi)
    print(f"Paiement validé pour {joueur.nom_complet}.")


def generer_poules(tournoi, nom_tableau):
    taille = int(input("Nombre de joueurs par poule (3 ou 4) : "))
    tournoi.generer_poules(taille, nom_tableau=nom_tableau)
    enregistrer(tournoi)
    print(f"Poules générées pour le tableau {nom_tableau} !")


def afficher_poules(tableau):
    if len(tableau.poules) == 0:
        print("Aucune poule générée pour ce tableau.")
        return

    for poule in tableau.poules:
        print(f"\n--- {poule.nom} ---")
        for j in poule.joueurs:
            print(f"  - {j.nom_complet} ({j.club} - {j.classement})")


def choisir_match_poule(tournoi, tableau):
    matchs = tableau.recup_tous_les_matchs(inclure_phase_finale=False)
    if len(matchs) == 0:
        print("Aucun match disponible.")
        return None

    print("\n--- Matchs de poule ---")
    for i, m in enumerate(matchs, start=1):
        score = f"{m.score1}-{m.score2}" if m.est_termine else "vs"
        table = tournoi.gestion_tables.recuperer_table_match(m)
        info_table = f" | Table {table}" if table is not None else ""
        print(f"{i}. [{m.poule}] {m.joueur1.nom_complet} {score} {m.joueur2.nom_complet} ({m.statut}{info_table})")

    num = int(input("Numéro du match : "))
    if 1 <= num <= len(matchs):
        return matchs[num - 1]
    print("Numéro de match invalide.")
    return None


def assigner_table(tournoi, tableau, utilisateur):
    match = choisir_match_poule(tournoi, tableau)
    if match is None:
        return
    num_table = int(input("Numéro de table (1 à 16) : "))
    tournoi.gestion_tables.attribuer_match(num_table, match, utilisateur)
    enregistrer(tournoi)
    print(f"Match attribué à la table {num_table}.")


def encoder_score_poule(tournoi, tableau, utilisateur):
    match = choisir_match_poule(tournoi, tableau)
    if match is None:
        return
    sets = demander_sets()
    match.definir_score(sets, utilisateur)


    num_table = tournoi.gestion_tables.recuperer_table_match(match)
    if num_table is not None:
        tournoi.gestion_tables.liberer_table(num_table, utilisateur)
        print(f"Table {num_table} libérée.")
    enregistrer(tournoi)
    print(f"Score enregistré : {match.score1} - {match.score2}")


def gerer_phase_finale(tournoi, tableau, utilisateur):
    if tableau.phase_finale is None:
        tournoi.generer_phase_finale(tableau.nom, tournoi.tirages.get(tableau.nom, {}))
        enregistrer(tournoi)

    phase = tableau.phase_finale
    print("\n" + phase.afficher_arbre_texte())

    reponse = input("Encoder un score de phase finale ? (o/n) : ").strip().lower()
    if reponse != "o":
        return

    matchs_jouables = []
    for i_tour, tour in enumerate(phase.tours):
        for i_match, case in enumerate(tour):
            if not case.est_bye and case.match is not None:
                matchs_jouables.append((i_tour, i_match, case))

    if len(matchs_jouables) == 0:
        print("Aucun match jouable pour le moment.")
        return

    for i, (_, _, case) in enumerate(matchs_jouables, start=1):
        print(f"{i}. {case} ({case.match.statut})")

    num = int(input("Numéro du match : "))
    if not (1 <= num <= len(matchs_jouables)):
        print("Numéro invalide.")
        return

    i_tour, i_match, _ = matchs_jouables[num - 1]
    phase.enregistrer_score(i_tour, i_match, demander_sets(), utilisateur)
    enregistrer(tournoi)
    print("Score enregistré !")


def exporter_excel(tournoi):
    fichier = input("Nom du fichier [export_tournoi.xlsx] : ").strip()
    if fichier == "":
        fichier = "export_tournoi.xlsx"
    matchs = tournoi.recup_tous_les_matchs(inclure_phase_finale=True)
    GestionExcel.enregistrer_excel(matchs, fichier)
    print(f"Résultats exportés dans {fichier}.")


def afficher_menu(nom_tableau, utilisateur):
    print("\n========================================")
    print(f"  TOURNOI - Tableau : {nom_tableau}")
    print(f"  Connecté : {utilisateur}")
    print("========================================")
    print("1. Changer de tableau")
    print("2. Charger les joueurs (Excel)")
    print("3. Afficher les joueurs du tableau")
    print("4. Valider le paiement d'un joueur")
    print("5. Générer les poules")
    print("6. Afficher les poules")
    print("7. Assigner une table à un match")
    print("8. Encoder le score d'un match de poule")
    print("9. Afficher le classement des poules")
    print("10. Phase finale (voir / encoder)")
    print("11. Exporter en Excel")
    print("0. Quitter")


def main():
    auth = GestionAuth()
    utilisateur = se_connecter(auth)
    try:
        if sauvegardes.existe():
            tournoi, tirages, fichier = sauvegardes.charger()
        else:
            tournoi, tirages, fichier = Tournoi(), {}, None
    except ValueError as erreur:
        archive = GestionSauvegardes().archiver("tournoi_illisible")
        print(f"Sauvegarde illisible ({erreur}).\nElle est mise de côté dans {archive} ; le tournoi démarre vide.")
        tournoi, tirages, fichier = Tournoi(), {}, None
    tournoi.tirages = tirages
    tournoi.fichier_excel = fichier
    tableau_actif = tournoi.noms_tableaux[0]

    tournoi.definir_utilisateur(utilisateur)

    while True:
        afficher_menu(tableau_actif, utilisateur)
        choix = input("\nVotre choix : ").strip()
        tableau = tournoi.recup_tableau(tableau_actif)

        try:
            if choix == "1":
                nouveau = choisir_tableau(tournoi)
                if nouveau is not None:
                    tableau_actif = nouveau
            elif choix == "2":
                charger_joueurs(tournoi)
            elif choix == "3":
                afficher_joueurs(tableau)
            elif choix == "4":
                valider_paiement(tournoi)
            elif choix == "5":
                generer_poules(tournoi, tableau_actif)
            elif choix == "6":
                afficher_poules(tableau)
            elif choix == "7":
                assigner_table(tournoi, tableau, utilisateur)
            elif choix == "8":
                encoder_score_poule(tournoi, tableau, utilisateur)
            elif choix == "9":
                print(tournoi.determiner_classement_complet(tournoi.tirages.get(tableau_actif, {}), nom_tableau=tableau_actif))
            elif choix == "10":
                gerer_phase_finale(tournoi, tableau, utilisateur)
            elif choix == "11":
                exporter_excel(tournoi)
            elif choix == "0":
                print("Au revoir !")
                break
            else:
                print("Choix invalide.")
        except Exception as e:
            print(f"Erreur : {e}")


if __name__ == "__main__":
    main()
