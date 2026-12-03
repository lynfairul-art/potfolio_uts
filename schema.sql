CREATE TABLE IF NOT EXISTS profile (
    id       INTEGER PRIMARY KEY CHECK (id = 1),
    name     TEXT NOT NULL,
    title    TEXT NOT NULL,
    about    TEXT NOT NULL,
    email    TEXT NOT NULL,
    phone    TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    github   TEXT NOT NULL DEFAULT '',
    linkedin TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS skills (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    category TEXT NOT NULL,
    level    INTEGER NOT NULL CHECK (level BETWEEN 0 AND 100)
);

CREATE TABLE IF NOT EXISTS experiences (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company     TEXT NOT NULL,
    position    TEXT NOT NULL,
    period      TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS projects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    tech        TEXT NOT NULL,
    link        TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS education (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    school      TEXT NOT NULL,
    major       TEXT NOT NULL,
    period      TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);
