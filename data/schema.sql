PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash BLOB NOT NULL,
    salt BLOB NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('organisateur', 'comite'))
);

CREATE TABLE IF NOT EXISTS club (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS joueur (
    licence TEXT PRIMARY KEY,
    nom TEXT NOT NULL,
    prenom TEXT NOT NULL,
    date_naissance TEXT NOT NULL,
    classement TEXT NOT NULL,
    club_id INTEGER NOT NULL,
    present INTEGER NOT NULL DEFAULT 1 CHECK(present IN (0, 1)),
    FOREIGN KEY (club_id) REFERENCES club(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS tableau (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT UNIQUE NOT NULL,
    age_maximum INTEGER,
    classement_min TEXT,
    classement_max TEXT,
    frais REAL NOT NULL DEFAULT 8.0 CHECK(frais >= 0)
);

CREATE TABLE IF NOT EXISTS poule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tableau_id INTEGER NOT NULL,
    nom TEXT NOT NULL,
    numero INTEGER NOT NULL CHECK(numero >= 1),
    cloturee INTEGER NOT NULL DEFAULT 0 CHECK(cloturee IN (0, 1)),
    UNIQUE (tableau_id, numero),
    FOREIGN KEY (tableau_id) REFERENCES tableau(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS inscription (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    licence TEXT NOT NULL,
    tableau_id INTEGER NOT NULL,
    poule_id INTEGER,
    date_reception TEXT NOT NULL,
    paye INTEGER NOT NULL DEFAULT 0 CHECK(paye IN (0, 1)),
    decale INTEGER NOT NULL DEFAULT 0 CHECK(decale IN (0, 1)),
    rang_tirage INTEGER,
    abandon INTEGER NOT NULL DEFAULT 0 CHECK(abandon IN (0, 1)),
    UNIQUE (licence, tableau_id),
    FOREIGN KEY (licence) REFERENCES joueur(licence)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    FOREIGN KEY (tableau_id) REFERENCES tableau(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (poule_id) REFERENCES poule(id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS table_jeu (
    numero INTEGER PRIMARY KEY CHECK(numero >= 1)
);

CREATE TABLE IF NOT EXISTS match (
    id TEXT PRIMARY KEY,
    poule_id INTEGER,
    phase TEXT NOT NULL CHECK(phase IN ('Poule', 'Élimination directe')),
    tour TEXT,
    position INTEGER,
    numero_table INTEGER,
    statut TEXT NOT NULL DEFAULT 'À jouer'
        CHECK(statut IN ('À jouer', 'En cours', 'Terminé', 'Forfait', 'Annulé')),
    FOREIGN KEY (numero_table) REFERENCES table_jeu(numero)
        ON UPDATE CASCADE
        ON DELETE SET NULL,
    FOREIGN KEY (poule_id) REFERENCES poule(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS participation (
    match_id TEXT NOT NULL,
    cote INTEGER NOT NULL CHECK(cote IN (1, 2)),
    inscription_id INTEGER NOT NULL,
    PRIMARY KEY (match_id, cote),
    UNIQUE (match_id, inscription_id),
    FOREIGN KEY (match_id) REFERENCES match(id)
        ON DELETE CASCADE,
    FOREIGN KEY (inscription_id) REFERENCES inscription(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS set_match (
    match_id TEXT NOT NULL,
    numero INTEGER NOT NULL CHECK(numero BETWEEN 1 AND 5),
    points1 INTEGER NOT NULL CHECK(points1 >= 0),
    points2 INTEGER NOT NULL CHECK(points2 >= 0),
    PRIMARY KEY (match_id, numero),
    FOREIGN KEY (match_id) REFERENCES match(id)
        ON DELETE CASCADE
);

-- Données initiales (4 tableaux officiels + 16 tables de jeu)
INSERT OR IGNORE INTO tableau (nom, age_maximum, classement_min, classement_max, frais) VALUES
    ('Jeunes',         14,   'NC', 'A0', 8.0),
    ('Débutants',      NULL, 'NC', 'E0', 8.0),
    ('Intermédiaires', NULL, 'D9', 'C0', 8.0),
    ('Confirmés',      NULL, 'B9', 'A0', 8.0);

INSERT OR IGNORE INTO table_jeu (numero) VALUES
    (1), (2), (3), (4), (5), (6), (7), (8),
    (9), (10), (11), (12), (13), (14), (15), (16);
