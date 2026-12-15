import random
from datetime import date, timedelta
from pathlib import Path
from openpyxl import Workbook

# Graine fixe pour générer toujours les mêmes 120 joueurs lors des tests
random.seed(42)
AUJOURDHUI = date.today()

wb = Workbook()
ws = wb.active
ws.title = "Joueurs"

# En-tête du tableau
ws.append(["nom", "prenom", "numero_de_licence", "club", "classement", "date_naissance", "tableau_demande","statut_financier"])

# 1. Données de test initiales (12 joueurs)
# Note : Jean Dupont a été passé à 2013-01-01 (13 ans) pour respecter la limite de 15 ans max en "Jeunes"
joueurs_initiaux = [
    ["Dupont", "Jean", "12345", "Wavre TT", "B14", "2013-01-01", "Jeunes", "Payé"],
    ["Martin", "Sophie", "67890", "Louvain TT", "C6", "2016-05-15", "Jeunes", "Non payé"],
    ["Durand", "Pierre", "54321", "Brussell TT", "B2", "2014-08-20", "Jeunes", "Payé"],
    ["Lefevre", "Marie", "98765", "Namur TT", "D4", "2002-03-10", "Debutants", "Payé"],
    ["Moreau", "Romy", "84329", "Anvers TT", "C2", "2003-07-25", "Debutants", "Non payé"],
    ["Thomas", "Leo", "73829", "Manage TT", "D6", "2001-11-05", "Debutants", "Payé"],
    ["Bernard", "Brandon", "21983", "Wavre TT", "C8", "1999-09-12", "Intermediaires", "Payé"],
    ["Pernelle", "Alice", "39431", "Liege TT", "C3", "2000-12-25", "Intermediaires", "Payé"],
    ["Savine", "Emma", "29394", "Liege TT", "C3", "2001-06-30", "Intermediaires", "Payé"],
    ["Sanchez", "Rick", "19204", "C-137 TT", "D17", "2004-02-18", "Confirmes", "Payé"],
    ["Smith", "Morty", "19384", "C-137 TT", "B3", "2005-08-08", "Confirmes", "Payé"],
    ["Abel", "Carl", "24018", "Namur TT", "A14", "2006-04-20", "Confirmes", "Payé"],
]

licences_utilisees = set()

for joueur in joueurs_initiaux:
    ws.append(joueur)
    licences_utilisees.add(joueur[2])

# 2. Listes de référence pour la génération aléatoire
noms = [
    "Lambert", "Dubois", "Laurent", "Simon", "Michel", "Lefebvre", "Leroy", "Roux",
    "David", "Bertrand", "Morel", "Fournier", "Girard", "Bonnet", "Dupuis", "Fontaine",
    "Rousseau", "Vincent", "Muller", "Faure", "Andre", "Mercier", "Blanc", "Guerin",
    "Boyer", "Garnier", "Chevalier", "Francois", "Legrand", "Gauthier", "Garcia", "Perrin",
    "Robin", "Clement", "Morin", "Nicolas", "Henry", "Roussel", "Mathieu", "Gautier",
    "Masson", "Marchand", "Duval", "Denis", "Dumont", "Marie", "Lemaire", "Noel",
    "Meyer", "Dufour", "Meunier", "Brun", "Blanchard", "Giraud", "Joly", "Riviere",
    "Lucas", "Brunet", "Gaillard", "Barbier", "Arnaud", "Martinez", "Gerard", "Roche",
    "Renard", "Schmitt", "Roy", "Leroux", "Colin", "Vidal", "Caron", "Picard",
    "Roger", "Fabre", "Aubert", "Lemoine", "Renaud", "Dumas", "Lacroix", "Olivier",
    "Philippe", "Bourgeois", "Pierre", "Benoit", "Rey", "Leclerc", "Payet", "Rolland",
    "Leclercq", "Guillaume", "Lecomte", "Lopez", "Jean", "Dupuy", "Guillot", "Hubert",
    "Berger", "Carpentier", "Sanchez", "Dupre", "Moulin", "Louis", "Deschamps", "Huet"
]

prenoms = [
    "Lucas", "Hugo", "Nathan", "Enzo", "Leo", "Louis", "Gabriel", "Arthur", "Jules", "Adam",
    "Noah", "Liam", "Ethan", "Tom", "Theo", "Sacha", "Maxime", "Antoine", "Paul", "Victor",
    "Emma", "Louise", "Jade", "Alice", "Chloe", "Lina", "Lea", "Manon", "Camille", "Sarah",
    "Ines", "Zoe", "Eva", "Lena", "Juliette", "Lou", "Mila", "Nina", "Clara", "Charlotte",
    "Matteo", "Romain", "Valentin", "Nicolas", "Julien", "Thomas", "Alexandre", "Quentin",
    "Elise", "Laura", "Marine", "Pauline", "Oceane", "Lucie", "Mathilde", "Clemence"
]

clubs = [
    "Wavre TT", "Louvain TT", "Brussell TT", "Namur TT", "Anvers TT",
    "Manage TT", "Liege TT", "Charleroi TT", "Mons TT", "Nivelles TT",
    "Ottignies TT", "Tournai TT", "Gand TT", "La Louviere TT"
]

# Configuration par tableau avec tranches d'âge exactes (minimum 7 ans partout)
config_tableaux = {
    "Jeunes": {
        "classements": ["NC", "E6", "E4", "E2", "E0", "D6", "D4", "D2", "C6"],
        "age_min": 7,
        "age_max": 14,  # Strictement moins de 15 ans (7 à 14 ans inclus)
    },
    # ... le reste reste inchangé
    "Debutants": {
        "classements": ["NC", "E6", "E4", "E2", "E0", "D6", "D4"],
        "age_min": 7,
        "age_max": 55,
    },
    "Intermediaires": {
        "classements": ["D2", "D0", "C6", "C4", "C2", "C0"],
        "age_min": 10,
        "age_max": 55,
    },
    "Confirmes": {
        "classements": ["B6", "B4", "B2", "B0", "A20", "A14"],
        "age_min": 14,
        "age_max": 50,
    },
}


def generer_licence_unique():
    while True:
        numero = str(random.randint(10000, 99999))
        if numero not in licences_utilisees:
            licences_utilisees.add(numero)
            return numero


def reculer_annees(ref_date, annees):
    """Retourne la date exacte d'il y a `annees` ans (gère le 29 février)."""
    try:
        return ref_date.replace(year=ref_date.year - annees)
    except ValueError:
        return ref_date.replace(year=ref_date.year - annees, day=28)


def generer_date_naissance(age_min, age_max):
    """Génère une date de naissance garantissant age_min <= age <= age_max aujourd'hui."""
    # Plus jeune possible : né il y a exactement `age_min` ans (ou avant)
    date_max = reculer_annees(AUJOURDHUI, age_min)
    # Plus âgé possible : né le lendemain du jour où il aurait (age_max + 1) ans
    date_min = reculer_annees(AUJOURDHUI, age_max + 1) + timedelta(days=1)

    jours_ecart = (date_max - date_min).days
    date_aleatoire = date_min + timedelta(days=random.randint(0, jours_ecart))
    return date_aleatoire.strftime("%Y-%m-%d")


# 3. Génération des 108 joueurs supplémentaires (27 par tableau)
for tableau, regles in config_tableaux.items():
    for _ in range(27):
        nom = random.choice(noms)
        prenom = random.choice(prenoms)
        licence = generer_licence_unique()
        club = random.choice(clubs)
        classement = random.choice(regles["classements"])
        date_naissance = generer_date_naissance(regles["age_min"], regles["age_max"])

        statut_financier = random.choice(["Payé", "Non payé"])
        ws.append([nom, prenom, licence, club, classement, date_naissance, tableau, statut_financier])

dossier_script = Path(__file__).resolve().parent
chemin_excel = dossier_script / "joueurs.xlsx"

wb.save(chemin_excel)
print(f"Fichier Excel cree avec succes dans : {chemin_excel} ({ws.max_row - 1} joueurs)")







