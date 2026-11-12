"""Persistent store (SQLite) of the profiles already collected — POC-006.

Before this module, every run overwrote profils_extraits.csv: no memory of what
had already been seen, so two runs of the same boolean query brought back the
same batch. The store is now the source of truth; the CSV is an exported view
of it (see document/Backlog.md POC-006).

Deduplication key: the profile URL, normalised by clean_profile_url (same key
as the search, on purpose — a second normalisation rule here would be the real
bug). Also carries the two RGPD guardrails written down in POC-004 and
unattainable with an overwritten CSV: date_collecte (limited retention) and
ne_plus_traiter (right to object).

No Streamlit import here (see CLAUDE.md / ARCHITECTURE.md).
"""

import csv
import re
import sqlite3
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from source.backend.adapters.scraping.profile_search import clean_profile_url

DEFAULT_DB_PATH = Path("./profils.db")

SCHEMA_VERSION = 5

# Columns carried by a profile dict, in CSV order. Must stay aligned with
# PROFILE_CSV_FIELDS (csv_export.py) - a unit test guards the alignment.
PROFILE_COLUMNS = [
    "nom",
    "url",
    "localisation",
    "titre",
    "email",
    "email_web",
    "site_web",
    "categorie",
    "score",
    "justification",
    "commentaire_client",
    "date_collecte",
    "ne_plus_traiter",
    "date_visite_email",
    "date_enrichissement_web",
    "statut_coordonnees",
]

# Career-path columns (POC-016, schema v3): raw text of the profile page's
# "Experience" and "About" sections, and the date they were read. Deliberately
# kept out of PROFILE_COLUMNS: that list feeds the CSV and xlsx sent to the
# client, and the raw text must stay in the local store only (client decision,
# 03/11/2026). Out of _CHAMPS_COMPLETABLES too: no collection run writes them.
# date_lecture_parcours is stamped even when both sections read empty -
# "read, nothing found" is not "not read yet".
# Complementary reading (POC-016 step 7 bis, schema v4): what the first visit
# did not show - the full list of positions (/details/experience/) and the
# paragraphs cut by "… plus". Kept beside the first reading, never over it: the
# first text and its date stay, and the before / after measure reads both from
# the same store. Same privacy rule: out of PROFILE_COLUMNS and the exports.
COMPLEMENT_COLUMNS = [
    "texte_experience_complet",
    "texte_infos_complet",
    "date_lecture_complementaire",
]
PARCOURS_COLUMNS = [
    "texte_experience",
    "texte_infos",
    "date_lecture_parcours",
    *COMPLEMENT_COLUMNS,
]

# The four columns holding raw career text - what POC-016 step 11 deletes.
# The reading dates stay: they say "read", which profils_a_lire and the export
# rely on, and they carry no personal content.
TEXTE_PARCOURS_COLUMNS = [
    "texte_experience",
    "texte_infos",
    "texte_experience_complet",
    "texte_infos_complet",
]

# Frozen indicators (POC-016 step 11, schema v5): the export cells computed
# from the career text (csv_export.COLONNES_PARCOURS, proposition_contact
# aside - it derives from the title score, which survives), written once
# before the text is deleted so the workbook keeps showing them. Frozen at
# step 11 and not before (decision D3: rules could change until the client's
# answer). Kept out of PROFILE_COLUMNS like the text: the export reads them
# through colonnes_parcours, the re-import never writes them.
INDICATEURS_FIGES = [
    "verdict_experience",
    "motif_verdict",
    "coach_business_en_cours",
    "anciennete_coach",
    "activite_parallele",
    "fonction_publique",
    "ancien_dirigeant_prive",
    "lecture",
]
PREFIXE_FIGE = "fige_"
INDICATEURS_FIGES_COLUMNS = [
    *(PREFIXE_FIGE + c for c in INDICATEURS_FIGES),
    "date_figeage",
    "date_suppression_texte",
]

# Fields a collection run may complete on an already-known profile. Neither
# commentaire_client (client feedback, only importer_commentaires_csv writes
# it) nor date_collecte (frozen at first insert) nor ne_plus_traiter (only
# lifted deliberately) belong here.
_CHAMPS_COMPLETABLES = [
    "nom",
    "localisation",
    "titre",
    "email",
    "email_web",
    "site_web",
    "categorie",
    "score",
    "justification",
]

_CHAMPS_SCORING = ["categorie", "score", "justification"]

# Values accepted as "the client asked not to be contacted again" in a
# re-imported CSV. A blank or a 0 never lifts an existing marking.
_VALEURS_OPPOSITION = {"1", "true", "vrai", "oui", "yes", "x"}

# Validation status of the *web* contact details only (email_web/site_web),
# POC-009. The LinkedIn email of POC-002 is deliberately out of its scope: the
# person published it on their own profile, it is a fact rather than a
# candidate. The doubt - 1 confirmed true positive out of 25, measured on
# 10/07/2026 - is entirely on the web pipeline.
STATUT_CANDIDAT = "candidat"
STATUT_VALIDE = "valide"
STATUT_REJETE = "rejete"

# Statuses a human has ruled on. A run never overwrites them, neither the
# status itself nor the coordinates it qualifies: re-running the pipeline must
# not cost the human review a second time (POC-009 decision, 28/08/2026).
_STATUTS_HUMAINS = frozenset({STATUT_VALIDE, STATUT_REJETE})

@dataclass(frozen=True)
class _EtapeCoordonnees:
    """One contact-gathering step: what it fills, what it stamps, what it claims.

    statut_si_trouve is empty for a step whose result needs no human ruling.
    """

    champs: tuple[str, ...]
    colonne_marqueur: str
    statut_si_trouve: str = ""


_ETAPE_EMAIL_LINKEDIN = _EtapeCoordonnees(("email",), "date_visite_email")

_ETAPE_COORDONNEES_WEB = _EtapeCoordonnees(
    ("email_web", "site_web"), "date_enrichissement_web", STATUT_CANDIDAT
)

# Rulings a human may express in the re-imported CSV. candidat is deliberately
# absent: it is the machine's own word, only run_poc004 writes it.
_STATUTS_IMPORTABLES = frozenset({STATUT_VALIDE, STATUT_REJETE})

_SCHEMA = """
CREATE TABLE IF NOT EXISTS profils (
    url                     TEXT PRIMARY KEY,
    nom                     TEXT NOT NULL DEFAULT '',
    localisation            TEXT NOT NULL DEFAULT '',
    titre                   TEXT NOT NULL DEFAULT '',
    email                   TEXT NOT NULL DEFAULT '',
    email_web               TEXT NOT NULL DEFAULT '',
    site_web                TEXT NOT NULL DEFAULT '',
    categorie               TEXT NOT NULL DEFAULT '',
    score                   TEXT NOT NULL DEFAULT '',
    justification           TEXT NOT NULL DEFAULT '',
    commentaire_client      TEXT NOT NULL DEFAULT '',
    date_collecte           TEXT NOT NULL,
    ne_plus_traiter         INTEGER NOT NULL DEFAULT 0,
    date_visite_email       TEXT NOT NULL DEFAULT '',
    date_enrichissement_web TEXT NOT NULL DEFAULT '',
    statut_coordonnees      TEXT NOT NULL DEFAULT '',
    texte_experience        TEXT NOT NULL DEFAULT '',
    texte_infos             TEXT NOT NULL DEFAULT '',
    date_lecture_parcours   TEXT NOT NULL DEFAULT '',
    texte_experience_complet    TEXT NOT NULL DEFAULT '',
    texte_infos_complet         TEXT NOT NULL DEFAULT '',
    date_lecture_complementaire TEXT NOT NULL DEFAULT '',
    fige_verdict_experience      TEXT NOT NULL DEFAULT '',
    fige_motif_verdict           TEXT NOT NULL DEFAULT '',
    fige_coach_business_en_cours TEXT NOT NULL DEFAULT '',
    fige_anciennete_coach        TEXT NOT NULL DEFAULT '',
    fige_activite_parallele      TEXT NOT NULL DEFAULT '',
    fige_fonction_publique       TEXT NOT NULL DEFAULT '',
    fige_ancien_dirigeant_prive  TEXT NOT NULL DEFAULT '',
    fige_lecture                 TEXT NOT NULL DEFAULT '',
    date_figeage                 TEXT NOT NULL DEFAULT '',
    date_suppression_texte       TEXT NOT NULL DEFAULT ''
);
"""

# Columns added by each schema version, applied to a store created under an
# earlier one. Purely additive with an empty default: on the rows already
# there, "empty" reads as "never attempted", which is exactly true.
_MIGRATIONS: dict[int, list[str]] = {
    2: [
        "date_visite_email       TEXT NOT NULL DEFAULT ''",
        "date_enrichissement_web TEXT NOT NULL DEFAULT ''",
        "statut_coordonnees      TEXT NOT NULL DEFAULT ''",
    ],
    3: [
        "texte_experience        TEXT NOT NULL DEFAULT ''",
        "texte_infos             TEXT NOT NULL DEFAULT ''",
        "date_lecture_parcours   TEXT NOT NULL DEFAULT ''",
    ],
    4: [
        "texte_experience_complet    TEXT NOT NULL DEFAULT ''",
        "texte_infos_complet         TEXT NOT NULL DEFAULT ''",
        "date_lecture_complementaire TEXT NOT NULL DEFAULT ''",
    ],
    5: [f"{c} TEXT NOT NULL DEFAULT ''" for c in INDICATEURS_FIGES_COLUMNS],
}


@dataclass
class ResultatEnregistrement:
    """What a collection run actually added to the store."""

    nouveaux: list[str] = field(default_factory=list)
    deja_connus: list[str] = field(default_factory=list)
    sans_url: int = 0

    def __len__(self) -> int:
        return len(self.nouveaux)


@dataclass
class RapportReimport:
    """Outcome of re-importing a CSV annotated by the client.

    commentaires_remplaces lists (url, ancien, nouveau): a client comment
    always wins over a stored one, but the substitution is reported rather
    than applied silently (AGENTS.md - no silent correction of business data).
    """

    commentaires_ajoutes: list[str] = field(default_factory=list)
    commentaires_remplaces: list[tuple[str, str, str]] = field(default_factory=list)
    commentaires_inchanges: int = 0
    oppositions_ajoutees: list[str] = field(default_factory=list)
    statuts_tranches: list[tuple[str, str]] = field(default_factory=list)
    statuts_refuses: list[tuple[str, str]] = field(default_factory=list)
    urls_inconnues: list[str] = field(default_factory=list)
    lignes_sans_url: int = 0


@dataclass
class RapportCoordonnees:
    """Outcome of writing contact details back to the store — POC-009.

    valeurs_remplacees lists (url, colonne, ancienne, nouvelle): a fresh run
    observes a live source, so its non-empty value wins over a stored one, but
    the substitution is reported rather than applied silently (AGENTS.md - no
    silent correction of business data).

    figes_par_statut lists the profiles a human already ruled on (valide or
    rejete): their web coordinates and their status are left untouched, so a
    re-run never costs the review a second time.
    """

    profils_traites: list[str] = field(default_factory=list)
    coordonnees_trouvees: list[str] = field(default_factory=list)
    valeurs_remplacees: list[tuple[str, str, str, str]] = field(default_factory=list)
    figes_par_statut: list[str] = field(default_factory=list)
    urls_inconnues: list[str] = field(default_factory=list)
    sans_url: int = 0


def ouvrir_magasin(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open (creating it if needed) the profile store and return its connection.

    Creating the schema is idempotent, and a store created under an earlier
    schema version is migrated by migrer_schema (POC-009 plan, validated on
    28/08/2026 with an explicit backup - CLAUDE.md rule 5).
    """
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    migrer_schema(conn)
    return conn


def migrer_schema(conn: sqlite3.Connection) -> list[str]:
    """Bring an existing store up to SCHEMA_VERSION, returning the columns added.

    Idempotent and additive only: every step is an ALTER TABLE ADD COLUMN with
    an empty default, guarded by what PRAGMA table_info actually reports, so a
    store already migrated by hand is left alone rather than failing. No column
    is ever dropped, renamed or rewritten.

    Before POC-009 this function did not exist and ouvrir_magasin stamped
    user_version unconditionally - which would have marked a v1 store as v2
    without adding a single column.
    """
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version >= SCHEMA_VERSION:
        return []

    colonnes_presentes = {row["name"] for row in conn.execute("PRAGMA table_info(profils)")}
    ajoutees: list[str] = []

    for cible in range(version + 1, SCHEMA_VERSION + 1):
        for declaration in _MIGRATIONS.get(cible, []):
            nom = declaration.split()[0]
            if nom in colonnes_presentes:
                continue
            conn.execute(f"ALTER TABLE profils ADD COLUMN {declaration}")
            ajoutees.append(nom)

    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    conn.commit()
    return ajoutees


def urls_connues(conn: sqlite3.Connection) -> set[str]:
    """Every URL the store has ever seen — the set to exclude from a new run.

    Profiles marked ne_plus_traiter are deliberately included: the right to
    object is enforced by the very mechanism that deduplicates, so an opposed
    profile is never re-extracted.
    """
    return {row["url"] for row in conn.execute("SELECT url FROM profils")}


def enregistrer_profils(
    conn: sqlite3.Connection,
    profils: list[dict[str, str]],
    date_collecte: str | None = None,
) -> ResultatEnregistrement:
    """Store freshly extracted profiles without ever losing what is already there.

    A new URL is inserted with its collection date. A known URL is completed
    field by field: a non-empty incoming value refreshes the column, an empty
    one leaves the stored value untouched. date_collecte is never rewritten.
    """
    jour = date_collecte or date.today().isoformat()
    connues = urls_connues(conn)
    resultat = ResultatEnregistrement()

    for profil in profils:
        url = clean_profile_url(profil.get("url"))
        if not url:
            resultat.sans_url += 1
            continue

        valeurs = {champ: str(profil.get(champ, "") or "") for champ in _CHAMPS_COMPLETABLES}
        valeurs["url"] = url

        if url in connues:
            # COALESCE(NULLIF(...)) keeps the stored value when the incoming
            # one is empty: a new run never blanks an existing field.
            affectations = ", ".join(
                f"{champ} = COALESCE(NULLIF(:{champ}, ''), {champ})"
                for champ in _CHAMPS_COMPLETABLES
            )
            conn.execute(f"UPDATE profils SET {affectations} WHERE url = :url", valeurs)
            resultat.deja_connus.append(url)
        else:
            valeurs["commentaire_client"] = str(profil.get("commentaire_client", "") or "")
            valeurs["date_collecte"] = str(profil.get("date_collecte", "") or jour)
            colonnes = list(valeurs)
            conn.execute(
                f"INSERT INTO profils ({', '.join(colonnes)}) "
                f"VALUES ({', '.join(':' + c for c in colonnes)})",
                valeurs,
            )
            connues.add(url)
            resultat.nouveaux.append(url)

    conn.commit()
    return resultat


def mettre_a_jour_scoring(conn: sqlite3.Connection, profils: list[dict[str, str]]) -> int:
    """Write the scoring columns back to the store, returning the row count.

    commentaire_client is untouched on purpose: the scoring engine never owns
    the client's feedback (see scorer_profils, POC-003).
    """
    mises_a_jour = 0
    affectations = ", ".join(f"{champ} = :{champ}" for champ in _CHAMPS_SCORING)

    for profil in profils:
        url = clean_profile_url(profil.get("url"))
        if not url:
            continue
        valeurs = {champ: str(profil.get(champ, "") or "") for champ in _CHAMPS_SCORING}
        valeurs["url"] = url
        curseur = conn.execute(f"UPDATE profils SET {affectations} WHERE url = :url", valeurs)
        mises_a_jour += curseur.rowcount

    conn.commit()
    return mises_a_jour


def _ecrire_coordonnees(
    conn: sqlite3.Connection,
    profils: list[dict[str, str]],
    etape: _EtapeCoordonnees,
    jour: str,
) -> RapportCoordonnees:
    """Shared body of the two targeted contact-detail writes.

    The marker column is stamped for every processed profile, including the
    ones where nothing was found: that is the whole point of POC-009 - an
    empty coordinate column used to mean "not attempted", "attempted, nothing
    found" and "found but unreviewed" all at once.
    """
    rapport = RapportCoordonnees()
    champs = etape.champs

    for profil in profils:
        url = clean_profile_url(profil.get("url"))
        if not url:
            rapport.sans_url += 1
            continue

        row = conn.execute(
            f"SELECT {', '.join(champs)}, statut_coordonnees FROM profils WHERE url = :url",
            {"url": url},
        ).fetchone()
        if row is None:
            rapport.urls_inconnues.append(url)
            continue

        # A human already ruled on this one: stamp the marker so it leaves the
        # backlog, but touch neither the coordinates nor the status.
        if etape.statut_si_trouve and str(row["statut_coordonnees"] or "") in _STATUTS_HUMAINS:
            conn.execute(
                f"UPDATE profils SET {etape.colonne_marqueur} = :jour WHERE url = :url",
                {"jour": jour, "url": url},
            )
            rapport.figes_par_statut.append(url)
            rapport.profils_traites.append(url)
            continue

        valeurs = {champ: str(profil.get(champ, "") or "").strip() for champ in champs}
        trouve = any(valeurs.values())

        for champ, entrante in valeurs.items():
            stockee = str(row[champ] or "")
            if entrante and stockee and entrante != stockee:
                rapport.valeurs_remplacees.append((url, champ, stockee, entrante))

        # COALESCE(NULLIF(...)): an empty incoming value never blanks a filled
        # column, same rule as enregistrer_profils.
        affectations = [f"{champ} = COALESCE(NULLIF(:{champ}, ''), {champ})" for champ in champs]
        affectations.append(f"{etape.colonne_marqueur} = :jour")
        parametres = {**valeurs, "jour": jour, "url": url}

        if etape.statut_si_trouve and trouve:
            affectations.append("statut_coordonnees = :statut")
            parametres["statut"] = etape.statut_si_trouve

        conn.execute(
            f"UPDATE profils SET {', '.join(affectations)} WHERE url = :url", parametres
        )
        rapport.profils_traites.append(url)
        if trouve:
            rapport.coordonnees_trouvees.append(url)

    conn.commit()
    return rapport


def enregistrer_email_linkedin(
    conn: sqlite3.Connection,
    profils: list[dict[str, str]],
    date_visite: str | None = None,
) -> RapportCoordonnees:
    """Write back the public email read on the LinkedIn profile page (POC-002).

    No validation status is involved: the person published that address on
    their own profile. date_visite_email is stamped even when the profile
    showed no public email, so the profile leaves the backlog instead of being
    visited again at every run.
    """
    return _ecrire_coordonnees(
        conn, profils, _ETAPE_EMAIL_LINKEDIN, date_visite or date.today().isoformat()
    )


def enregistrer_coordonnees_web(
    conn: sqlite3.Connection,
    profils: list[dict[str, str]],
    date_enrichissement: str | None = None,
) -> RapportCoordonnees:
    """Write back the web enrichment results (POC-004), as candidates only.

    Anything found is stored as STATUT_CANDIDAT and never as validated: the
    measured relevance rate is 1 confirmed true positive out of 25, so a
    candidate is not a fact. Only a human turns it into valide or rejete, and
    a later run never downgrades that ruling.
    """
    return _ecrire_coordonnees(
        conn,
        profils,
        _ETAPE_COORDONNEES_WEB,
        date_enrichissement or date.today().isoformat(),
    )


def profils_a_visiter(profils: list[dict[str, str]]) -> list[dict[str, str]]:
    """Profiles whose LinkedIn page has never been visited for an email.

    Pure function over already-listed rows, so the backlog logic is testable
    without a database, a browser or a network (same split as POC-006's
    collecter_profils_inconnus). Feeding it lister_profils() output means
    ne_plus_traiter profiles are already excluded.
    """
    return [p for p in profils if not str(p.get("date_visite_email", "") or "").strip()]


LECTURE_ECRITE = "ecrit"
LECTURE_URL_INCONNUE = "inconnu"
LECTURE_OPPOSE = "oppose"
LECTURE_DEJA_LUE = "deja_lu"

# Columns profils_a_lire returns: what the reading run prints and visits.
_COLONNES_A_LIRE = ["url", "nom", "titre", "score", "date_collecte"]


def profils_a_lire(conn: sqlite3.Connection) -> list[dict[str, str]]:
    """Profiles whose career path (Experience, About) has never been read - POC-016.

    No score threshold: the client asked for every non-objecting profile
    (decision D1, 03/11/2026). Ordered by date_collecte, so batch 1 (collected
    before 07/10/2026) comes first and any later collection comes after.
    A query of its own rather than lister_profils(): that one feeds the
    exports and deliberately carries no career-path column.
    """
    requete = (
        f"SELECT {', '.join(_COLONNES_A_LIRE)} FROM profils "
        "WHERE ne_plus_traiter = 0 AND date_lecture_parcours = '' "
        "ORDER BY date_collecte, nom"
    )
    return [
        {colonne: str(row[colonne]) for colonne in _COLONNES_A_LIRE}
        for row in conn.execute(requete)
    ]


def enregistrer_lecture_parcours(
    conn: sqlite3.Connection,
    url: str,
    experience: str,
    infos: str,
    date_lecture: str | None = None,
) -> str:
    """Write one profile's career-path text and reading date, then commit - POC-016.

    One profile per call and one commit each, so that a run stopped midway
    (block page, crash, Ctrl-C) keeps every profile already read.

    Only the three first-reading columns are written. date_lecture_parcours is
    stamped even when both texts are empty: "read, nothing found" is not
    "not read yet", and the profile must leave the backlog. A profile already
    read is never rewritten - re-reading must be a deliberate decision, not a
    side effect - and an objecting profile is never written.

    Returns one of LECTURE_ECRITE, LECTURE_URL_INCONNUE, LECTURE_OPPOSE,
    LECTURE_DEJA_LUE.
    """
    url_propre = clean_profile_url(url)
    row = conn.execute(
        "SELECT ne_plus_traiter, date_lecture_parcours FROM profils WHERE url = :url",
        {"url": url_propre},
    ).fetchone()
    if row is None:
        return LECTURE_URL_INCONNUE
    if row["ne_plus_traiter"]:
        return LECTURE_OPPOSE
    if str(row["date_lecture_parcours"] or "").strip():
        return LECTURE_DEJA_LUE

    # The WHERE clause repeats the guards, so the write stays safe even if
    # the row changed between the check above and the update.
    curseur = conn.execute(
        "UPDATE profils SET texte_experience = :experience, texte_infos = :infos, "
        "date_lecture_parcours = :jour "
        "WHERE url = :url AND ne_plus_traiter = 0 AND date_lecture_parcours = ''",
        {
            "experience": (experience or "").strip(),
            "infos": (infos or "").strip(),
            "jour": date_lecture or date.today().isoformat(),
            "url": url_propre,
        },
    )
    conn.commit()
    return LECTURE_ECRITE if curseur.rowcount == 1 else LECTURE_DEJA_LUE


def profils_a_completer(conn: sqlite3.Connection, urls: list[str]) -> list[dict[str, str]]:
    """The listed profiles still due a complementary reading - POC-016 step 7 bis.

    Due: non-objecting, read once (date_lecture_parcours set), never completed
    (date_lecture_complementaire empty). The scope is a list of URLs chosen
    beforehand (the provisional verdicts and the empty readings), not a rule
    of the store: which profiles need the rest of their text is decided by the
    verdict, computed in core/ and never stored (decision D3). Returned in the
    order of urls, unknown or not-due URLs left out.
    """
    voulues = [clean_profile_url(u) for u in urls]
    requete = (
        f"SELECT {', '.join(_COLONNES_A_LIRE)} FROM profils "
        "WHERE ne_plus_traiter = 0 AND date_lecture_parcours != '' "
        "AND date_lecture_complementaire = ''"
    )
    dues = {
        row["url"]: {colonne: str(row[colonne]) for colonne in _COLONNES_A_LIRE}
        for row in conn.execute(requete)
    }
    return [dues[u] for u in dict.fromkeys(voulues) if u in dues]


LECTURE_NON_LUE = "non_lu"
LECTURE_DEJA_COMPLETEE = "deja_complete"


def enregistrer_lecture_complementaire(
    conn: sqlite3.Connection,
    url: str,
    experience: str,
    infos: str,
    date_lecture: str | None = None,
) -> str:
    """Write one profile's complementary reading beside the first one, then commit.

    POC-016 step 7 bis. Only the three COMPLEMENT_COLUMNS are written: the
    first reading (texte_experience, texte_infos, date_lecture_parcours) is
    never touched, so nothing read on the first visit can be lost. The date is
    stamped even when both texts are empty, as for the first reading. A profile
    never read, already completed or objecting is refused.

    Returns one of LECTURE_ECRITE, LECTURE_URL_INCONNUE, LECTURE_OPPOSE,
    LECTURE_NON_LUE, LECTURE_DEJA_COMPLETEE.
    """
    url_propre = clean_profile_url(url)
    row = conn.execute(
        "SELECT ne_plus_traiter, date_lecture_parcours, date_lecture_complementaire "
        "FROM profils WHERE url = :url",
        {"url": url_propre},
    ).fetchone()
    if row is None:
        return LECTURE_URL_INCONNUE
    if row["ne_plus_traiter"]:
        return LECTURE_OPPOSE
    if not str(row["date_lecture_parcours"] or "").strip():
        return LECTURE_NON_LUE
    if str(row["date_lecture_complementaire"] or "").strip():
        return LECTURE_DEJA_COMPLETEE

    # Guards repeated in the WHERE clause, as in enregistrer_lecture_parcours.
    curseur = conn.execute(
        "UPDATE profils SET texte_experience_complet = :experience, "
        "texte_infos_complet = :infos, date_lecture_complementaire = :jour "
        "WHERE url = :url AND ne_plus_traiter = 0 AND date_lecture_parcours != '' "
        "AND date_lecture_complementaire = ''",
        {
            "experience": (experience or "").strip(),
            "infos": (infos or "").strip(),
            "jour": date_lecture or date.today().isoformat(),
            "url": url_propre,
        },
    )
    conn.commit()
    return LECTURE_ECRITE if curseur.rowcount == 1 else LECTURE_DEJA_COMPLETEE


FIGEAGE_ECRIT = "fige"
FIGEAGE_URL_INCONNUE = "inconnu"
FIGEAGE_NON_LU = "non_lu"
FIGEAGE_DEJA_FIGE = "deja_fige"


def figer_indicateurs(
    conn: sqlite3.Connection,
    url: str,
    valeurs: dict[str, str],
    date_figeage: str | None = None,
) -> str:
    """Freeze one profile's export indicators before its text goes - POC-016 step 11.

    valeurs carries exactly INDICATEURS_FIGES (the cells colonnes_parcours
    computes from the text), with a non-empty verdict: a read profile always
    has one, "indéterminé" at worst, so an empty verdict means a caller bug.
    Written once, one commit: a frozen profile is never rewritten, and a
    profile never read has nothing to freeze.

    Returns one of FIGEAGE_ECRIT, FIGEAGE_URL_INCONNUE, FIGEAGE_NON_LU,
    FIGEAGE_DEJA_FIGE.
    """
    if set(valeurs) != set(INDICATEURS_FIGES):
        raise ValueError(f"indicateurs attendus : {INDICATEURS_FIGES}, recus : {sorted(valeurs)}")
    if not str(valeurs["verdict_experience"] or "").strip():
        raise ValueError(f"verdict vide pour {url} : rien a figer")

    url_propre = clean_profile_url(url)
    row = conn.execute(
        "SELECT date_lecture_parcours, date_figeage FROM profils WHERE url = :url",
        {"url": url_propre},
    ).fetchone()
    if row is None:
        return FIGEAGE_URL_INCONNUE
    if not str(row["date_lecture_parcours"] or "").strip():
        return FIGEAGE_NON_LU
    if str(row["date_figeage"] or "").strip():
        return FIGEAGE_DEJA_FIGE

    affectations = ", ".join(f"{PREFIXE_FIGE}{c} = :{c}" for c in INDICATEURS_FIGES)
    curseur = conn.execute(
        f"UPDATE profils SET {affectations}, date_figeage = :jour "
        "WHERE url = :url AND date_lecture_parcours != '' AND date_figeage = ''",
        {
            **{c: str(valeurs[c] or "") for c in INDICATEURS_FIGES},
            "jour": date_figeage or date.today().isoformat(),
            "url": url_propre,
        },
    )
    conn.commit()
    return FIGEAGE_ECRIT if curseur.rowcount == 1 else FIGEAGE_DEJA_FIGE


SUPPRESSION_A_FAIRE = "a_supprimer"
SUPPRESSION_DEJA_FAITE = "deja_supprime"
SUPPRESSION_NON_LU = "non_lu"
SUPPRESSION_URL_INCONNUE = "inconnu"
SUPPRESSION_NON_FIGE = "non_fige"

# Statuses that block the whole deletion: nothing is written while one remains.
_REFUS_SUPPRESSION = frozenset({SUPPRESSION_URL_INCONNUE, SUPPRESSION_NON_FIGE})


@dataclass
class RapportSuppression:
    """Outcome of supprimer_texte_parcours: one status per URL, and whether it wrote."""

    statuts: dict[str, str] = field(default_factory=dict)
    appliquee: bool = False

    @property
    def refus(self) -> dict[str, str]:
        return {u: s for u, s in self.statuts.items() if s in _REFUS_SUPPRESSION}

    @property
    def a_supprimer(self) -> list[str]:
        return [u for u, s in self.statuts.items() if s == SUPPRESSION_A_FAIRE]


def supprimer_texte_parcours(
    conn: sqlite3.Connection,
    urls: list[str],
    appliquer: bool = False,
    date_suppression: str | None = None,
) -> RapportSuppression:
    """Empty the raw career text of the listed profiles - POC-016 step 11.

    The lock (user decision, 12/11/2026): a read profile whose indicators are
    not frozen is refused, and so is an unknown URL; a single refusal blocks
    the whole batch, nothing written. Only TEXTE_PARCOURS_COLUMNS are emptied;
    the reading dates, the frozen indicators and every other column stay, and
    date_suppression_texte records the deletion. A profile never read has no
    text (nothing to do); one already emptied is left alone.

    appliquer=False reports without writing, as fusionner_profil. The write is
    one transaction, its WHERE clause repeating the lock. The caller runs
    VACUUM afterwards, so the text does not linger in the file's free pages.
    """
    rapport = RapportSuppression()
    for url in dict.fromkeys(clean_profile_url(u) for u in urls):
        row = conn.execute(
            "SELECT date_lecture_parcours, date_figeage, fige_verdict_experience, "
            "date_suppression_texte FROM profils WHERE url = :url",
            {"url": url},
        ).fetchone()
        if row is None:
            statut = SUPPRESSION_URL_INCONNUE
        elif str(row["date_suppression_texte"] or "").strip():
            statut = SUPPRESSION_DEJA_FAITE
        elif not str(row["date_lecture_parcours"] or "").strip():
            statut = SUPPRESSION_NON_LU
        elif not (
            str(row["date_figeage"] or "").strip()
            and str(row["fige_verdict_experience"] or "").strip()
        ):
            statut = SUPPRESSION_NON_FIGE
        else:
            statut = SUPPRESSION_A_FAIRE
        rapport.statuts[url] = statut

    if not appliquer or rapport.refus or not rapport.a_supprimer:
        return rapport

    vidage = ", ".join(f"{c} = ''" for c in TEXTE_PARCOURS_COLUMNS)
    jour = date_suppression or date.today().isoformat()
    with conn:
        for url in rapport.a_supprimer:
            curseur = conn.execute(
                f"UPDATE profils SET {vidage}, date_suppression_texte = :jour "
                "WHERE url = :url AND date_lecture_parcours != '' AND date_figeage != '' "
                "AND fige_verdict_experience != '' AND date_suppression_texte = ''",
                {"jour": jour, "url": url},
            )
            if curseur.rowcount != 1:
                # The row changed since the check: undo the whole batch.
                raise RuntimeError(f"suppression refusee en cours de route : {url}")
    rapport.appliquee = True
    return rapport


FUSION_FAITE = "fusionne"
FUSION_URL_INCONNUE = "inconnu"
FUSION_MEME_URL = "meme_url"
FUSION_IDENTIFIANTS_DIFFERENTS = "identifiants_differents"
FUSION_NOUVELLE_ANNOTEE = "nouvelle_annotee"
FUSION_ANNOTEE_DEJA_LUE = "annotee_deja_lue"

# What the merge takes from the row collected under the new address: the live
# URL and its reading. Everything else stays as on the annotated row - the
# client judged that title and that score, and lot 1 is the tuning set
# (POC-020 plan, decision 3).
_COLONNES_FUSIONNEES = ["url", *PARCOURS_COLUMNS]

# Trailing segment LinkedIn appends to a public address ("-6158a15"): it
# survives a change of the readable part, which is what makes two addresses
# recognisable as one person. At least one digit, so that a plain last name
# ("-piton") is never taken for an identifier.
_IDENTIFIANT_URL = re.compile(r"-([0-9a-z]*[0-9][0-9a-z]*)$")


def identifiant_url(url: str) -> str:
    """The trailing identifier of a LinkedIn profile address, or "" if none."""
    slug = unquote(clean_profile_url(url).rstrip("/").rsplit("/", 1)[-1]).lower()
    trouve = _IDENTIFIANT_URL.search(slug)
    return trouve.group(1) if trouve and len(trouve.group(1)) >= 5 else ""


@dataclass
class RapportFusion:
    """Outcome of fusionner_profil: the status, and every column it rewrote."""

    statut: str
    url_annotee: str
    url_nouvelle: str
    colonnes_reprises: list[tuple[str, str, str]] = field(default_factory=list)


def fusionner_profil(
    conn: sqlite3.Connection,
    url_annotee: str,
    url_nouvelle: str,
    appliquer: bool = False,
) -> RapportFusion:
    """Merge a profile collected again under a new address into its annotated row - POC-020.

    The annotated row (client comment, collection date, title, score, contact
    details) takes the new address and the reading done under it; the second
    row is then deleted, both in one transaction. Refused, with nothing
    written, when a row is missing, when both URLs are the same, when their
    trailing identifiers differ, when the new row carries a client comment
    (two annotations would have to be reconciled by a human) or when the
    annotated row already holds read text (nothing read may be overwritten).

    appliquer=False reports what would be done without writing: the default,
    so that a merge is always a deliberate second call.
    """
    ancienne, nouvelle = clean_profile_url(url_annotee), clean_profile_url(url_nouvelle)
    rapport = RapportFusion(FUSION_FAITE, ancienne, nouvelle)
    lignes = {
        row["url"]: dict(row)
        for row in conn.execute(
            "SELECT * FROM profils WHERE url IN (:a, :n)", {"a": ancienne, "n": nouvelle}
        )
    }

    if ancienne == nouvelle:
        rapport.statut = FUSION_MEME_URL
    elif ancienne not in lignes or nouvelle not in lignes:
        rapport.statut = FUSION_URL_INCONNUE
    elif not identifiant_url(ancienne) or identifiant_url(ancienne) != identifiant_url(nouvelle):
        rapport.statut = FUSION_IDENTIFIANTS_DIFFERENTS
    elif str(lignes[nouvelle]["commentaire_client"] or "").strip():
        rapport.statut = FUSION_NOUVELLE_ANNOTEE
    elif any(
        str(lignes[ancienne][c] or "").strip()
        for c in ("texte_experience", "texte_infos", "texte_experience_complet", "texte_infos_complet")
    ):
        rapport.statut = FUSION_ANNOTEE_DEJA_LUE
    if rapport.statut != FUSION_FAITE:
        return rapport

    rapport.colonnes_reprises = [
        (c, str(lignes[ancienne][c]), str(lignes[nouvelle][c]))
        for c in _COLONNES_FUSIONNEES
        if lignes[ancienne][c] != lignes[nouvelle][c]
    ]
    if not appliquer:
        return rapport

    # The second row goes first: url is the primary key, the annotated row
    # cannot take the new address while it is still in use.
    affectations = ", ".join(f"{c} = :{c}" for c in _COLONNES_FUSIONNEES)
    with conn:
        conn.execute("DELETE FROM profils WHERE url = :url", {"url": nouvelle})
        conn.execute(
            f"UPDATE profils SET {affectations} WHERE url = :ancienne",
            {**{c: lignes[nouvelle][c] for c in _COLONNES_FUSIONNEES}, "ancienne": ancienne},
        )
    return rapport


def profils_a_enrichir(profils: list[dict[str, str]]) -> list[dict[str, str]]:
    """Profiles the web enrichment has never been attempted on.

    Deliberately unaware of the score: the caller applies
    selectionner_profils_interessants first (client decision, 13/07/2026), so
    that the conditional selection and the backlog stay two separate rules.
    """
    return [p for p in profils if not str(p.get("date_enrichissement_web", "") or "").strip()]


def lister_profils(
    conn: sqlite3.Connection, inclure_ne_plus_traiter: bool = False
) -> list[dict[str, str]]:
    """Return the stored profiles as CSV-shaped dicts (every value a string).

    Profiles the client asked us to drop are excluded by default: they stay in
    the store so they keep being excluded from future collections, but they
    leave the exported view.
    """
    requete = f"SELECT {', '.join(PROFILE_COLUMNS)} FROM profils"
    if not inclure_ne_plus_traiter:
        requete += " WHERE ne_plus_traiter = 0"
    requete += " ORDER BY date_collecte, nom"

    return [
        {colonne: str(row[colonne]) for colonne in PROFILE_COLUMNS}
        for row in conn.execute(requete)
    ]


def marquer_ne_plus_traiter(conn: sqlite3.Connection, url: str) -> bool:
    """Mark a profile as "do not process again" (RGPD right to object).

    Returns False when the URL is unknown, so the caller can report it instead
    of believing the objection was recorded.
    """
    url_propre = clean_profile_url(url)
    if not url_propre:
        return False

    curseur = conn.execute(
        "UPDATE profils SET ne_plus_traiter = 1 WHERE url = :url", {"url": url_propre}
    )
    conn.commit()
    return curseur.rowcount > 0


def importer_commentaires_csv(conn: sqlite3.Connection, csv_path: Path) -> RapportReimport:
    """Re-import a CSV the client annotated, reconciled on the profile URL.

    Conflict rule (user decision, 26/08/2026): a filled client comment wins
    over the stored one and the substitution is reported; an empty CSV cell
    never erases stored feedback; an unknown URL is not created. The
    ne_plus_traiter column is read too, but only ever to add an objection -
    a blank or a 0 never lifts an existing marking.
    """
    rapport = RapportReimport()

    with open(csv_path, newline="", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))

    for ligne in lignes:
        url = clean_profile_url(ligne.get("url"))
        if not url:
            rapport.lignes_sans_url += 1
            continue

        row = conn.execute(
            "SELECT commentaire_client, ne_plus_traiter FROM profils WHERE url = :url",
            {"url": url},
        ).fetchone()
        if row is None:
            rapport.urls_inconnues.append(url)
            continue

        commentaire = str(ligne.get("commentaire_client", "") or "").strip()
        stocke = str(row["commentaire_client"] or "")
        if commentaire and commentaire != stocke:
            conn.execute(
                "UPDATE profils SET commentaire_client = :commentaire WHERE url = :url",
                {"commentaire": commentaire, "url": url},
            )
            if stocke:
                rapport.commentaires_remplaces.append((url, stocke, commentaire))
            else:
                rapport.commentaires_ajoutes.append(url)
        elif commentaire:
            rapport.commentaires_inchanges += 1

        opposition = str(ligne.get("ne_plus_traiter", "") or "").strip().lower()
        if opposition in _VALEURS_OPPOSITION and not row["ne_plus_traiter"]:
            conn.execute(
                "UPDATE profils SET ne_plus_traiter = 1 WHERE url = :url", {"url": url}
            )
            rapport.oppositions_ajoutees.append(url)

        _importer_statut_coordonnees(conn, url, ligne, rapport)

    conn.commit()
    return rapport


def _importer_statut_coordonnees(
    conn: sqlite3.Connection, url: str, ligne: dict[str, str], rapport: RapportReimport
) -> None:
    """Apply the human ruling on a profile's web contact details (POC-009).

    Only valide and rejete are accepted: candidat is the machine's own word,
    written by run_poc004 alone. A blank cell never clears an existing ruling,
    and an unrecognised value is reported rather than silently dropped - it is
    business data, and the review it stands for is expensive (1 confirmed true
    positive out of 25).
    """
    statut = str(ligne.get("statut_coordonnees", "") or "").strip().lower()
    if not statut or statut == STATUT_CANDIDAT:
        return

    if statut not in _STATUTS_IMPORTABLES:
        rapport.statuts_refuses.append((url, statut))
        return

    conn.execute(
        "UPDATE profils SET statut_coordonnees = :statut WHERE url = :url",
        {"statut": statut, "url": url},
    )
    rapport.statuts_tranches.append((url, statut))
