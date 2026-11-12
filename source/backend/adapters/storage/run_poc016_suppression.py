"""POC-016 step 11 entry script: freeze the export indicators, then delete the raw text.

Three steps, each a deliberate call (plan_POC-016.md, step 11):

    python -m source.backend.adapters.storage.run_poc016_suppression --figer
    python -m source.backend.adapters.storage.run_poc016_suppression --controler
    python -m source.backend.adapters.storage.run_poc016_suppression --supprimer
    python -m source.backend.adapters.storage.run_poc016_suppression --supprimer --appliquer

--figer opens the store (migrating it to v5) and writes, once per read profile,
the indicators the export computes from the text (figer_indicateurs).
--controler is read-only: the export built from the frozen indicators must be
identical, cell by cell, to the export computed from the text.
--supprimer replays that check, then reports what the deletion would do;
with --appliquer, and only if the check found 0 difference and the lock
refused nothing, it empties the four text columns, runs VACUUM and
integrity_check, looks for the deleted text in the file's bytes, and checks
the export again against the one computed from the text before.

The report shows counts and URLs only, never the raw text. No LinkedIn run,
no browser, no network call. Take a dated backup of the store and the journal
before --figer (CLAUDE.md rule 5).

Run standalone (never via `streamlit run`, see CLAUDE.md rule 6).
"""

import csv
import sqlite3
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from source.backend.adapters.storage.csv_export import (
    IndicateursIndisponibles,
    export_profiles_to_csv,
    indicateurs_du_texte,
)
from source.backend.adapters.storage.profile_store import (
    DEFAULT_DB_PATH,
    TEXTE_PARCOURS_COLUMNS,
    figer_indicateurs,
    ouvrir_magasin,
    supprimer_texte_parcours,
)
from source.backend.adapters.storage.run_poc015 import lister_profils_lecture_seule
from source.backend.core.profile_scoring import charger_regles

# Shortest text line searched for in the file after VACUUM: long enough to be
# specific to one profile's text, rather than a word any column may hold.
LONGUEUR_EXTRAIT = 40


@dataclass
class Controle:
    """Export from the text against export from the frozen indicators."""

    lignes: int = 0
    colonnes: int = 0
    ecarts: list[tuple[str, str]] = field(default_factory=list)  # (url, colonne)
    erreur: str = ""

    @property
    def conforme(self) -> bool:
        return not self.erreur and not self.ecarts and self.lignes > 0


def _urls_lues(conn: sqlite3.Connection) -> list[str]:
    return [
        r["url"]
        for r in conn.execute(
            "SELECT url FROM profils WHERE date_lecture_parcours != '' ORDER BY url"
        )
    ]


def figer_magasin(conn: sqlite3.Connection, date_figeage: str | None = None) -> Counter:
    """Freeze every read profile's indicators, objecting profiles included."""
    statuts: Counter = Counter()
    for row in conn.execute("SELECT * FROM profils WHERE date_lecture_parcours != ''").fetchall():
        profil = {k: str(row[k] or "") for k in row.keys()}
        valeurs = indicateurs_du_texte(profil)
        statuts[figer_indicateurs(conn, profil["url"], valeurs, date_figeage)] += 1
    return statuts


def exporter(profils: list[dict[str, str]], depuis_figes: bool | None) -> list[dict[str, str]]:
    """The export rows exactly as the CSV file holds them."""
    with tempfile.TemporaryDirectory() as dossier:
        chemin = Path(dossier) / "export.csv"
        export_profiles_to_csv(profils, chemin, charger_regles(), depuis_figes)
        with open(chemin, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))


def comparer(avant: list[dict[str, str]], apres: list[dict[str, str]]) -> Controle:
    """Cell-by-cell comparison of two exports of the same profiles, same order."""
    controle = Controle(lignes=len(avant), colonnes=len(avant[0]) if avant else 0)
    if [l["url"] for l in avant] != [l["url"] for l in apres]:
        controle.erreur = "les deux exports n'ont pas les memes lignes"
        return controle
    for ligne_a, ligne_b in zip(avant, apres):
        if list(ligne_a) != list(ligne_b):
            controle.erreur = "les deux exports n'ont pas le meme en-tete"
            return controle
        controle.ecarts += [(ligne_a["url"], c) for c in ligne_a if ligne_a[c] != ligne_b[c]]
    return controle


def _profils_tries(db_path: Path) -> list[dict[str, str]]:
    profils = lister_profils_lecture_seule(db_path)
    profils.sort(key=lambda p: int(p["score"] or 0), reverse=True)  # run_poc015's order
    return profils


def controler(db_path: Path) -> tuple[Controle, list[dict[str, str]]]:
    """Read-only check; also returns the export computed from the text, as reference."""
    profils = _profils_tries(db_path)
    try:
        reference = exporter(profils, depuis_figes=False)
        figes = exporter(profils, depuis_figes=True)
    except IndicateursIndisponibles as erreur:
        return Controle(erreur=str(erreur)), []
    return comparer(reference, figes), reference


def extraits_du_texte(conn: sqlite3.Connection) -> set[str]:
    """Long text lines specific to the career text, to look for in the file afterwards.

    A line also found in another column (a title repeated as a position, a
    location) is left out: it legitimately stays in the file.
    """
    autres = [c for c in _colonnes(conn) if c not in TEXTE_PARCOURS_COLUMNS]
    reste = "\n".join(
        str(v or "") for row in conn.execute(f"SELECT {', '.join(autres)} FROM profils") for v in row
    )
    extraits: set[str] = set()
    for row in conn.execute(f"SELECT {', '.join(TEXTE_PARCOURS_COLUMNS)} FROM profils"):
        for texte in row:
            extraits |= {
                ligne
                for ligne in (l.strip() for l in str(texte or "").splitlines())
                if len(ligne) >= LONGUEUR_EXTRAIT and ligne not in reste
            }
    return extraits


def extraits_restants(db_path: Path, extraits: set[str]) -> int:
    """How many of the extracts are still found in the store file's bytes."""
    contenu = Path(db_path).read_bytes()
    return sum(1 for e in extraits if e.encode("utf-8") in contenu)


def _colonnes(conn: sqlite3.Connection) -> list[str]:
    return [r["name"] for r in conn.execute("PRAGMA table_info(profils)")]


def _textes_non_vides(conn: sqlite3.Connection) -> int:
    condition = " OR ".join(f"{c} != ''" for c in TEXTE_PARCOURS_COLUMNS)
    return conn.execute(f"SELECT COUNT(*) FROM profils WHERE {condition}").fetchone()[0]


def _afficher_controle(titre: str, controle: Controle) -> None:
    print(f"\n{titre} : {controle.lignes} lignes, {controle.colonnes} colonnes")
    if controle.erreur:
        print(f"  ERREUR : {controle.erreur}")
    print(f"  cellules divergentes : {len(controle.ecarts)}")
    for url, colonne in controle.ecarts[:20]:
        print(f"    {url}  {colonne}")


def main(arguments: list[str] | None = None, db_path: Path = DEFAULT_DB_PATH) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    arguments = sys.argv[1:] if arguments is None else arguments
    if not db_path.exists():
        print(f"Magasin introuvable : {db_path.resolve()}")
        return 1

    if "--figer" in arguments:
        conn = ouvrir_magasin(db_path)
        try:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            print(f"Magasin en version {version}")
            for statut, nombre in sorted(figer_magasin(conn).items()):
                print(f"  {nombre:>3}  {statut}")
        finally:
            conn.close()
        return 0

    if "--controler" in arguments:
        controle, _ = controler(db_path)
        _afficher_controle("Export depuis le texte / depuis les indicateurs figes", controle)
        return 0 if controle.conforme else 1

    if "--supprimer" not in arguments:
        print(__doc__)
        return 1

    controle, reference = controler(db_path)
    _afficher_controle("Controle avant suppression", controle)
    if not controle.conforme:
        print("\nSuppression REFUSEE : le controle n'est pas conforme.")
        return 1

    conn = ouvrir_magasin(db_path)
    try:
        urls = _urls_lues(conn)
        rapport = supprimer_texte_parcours(conn, urls, appliquer=False)
        print(f"\nVerrou : {dict(Counter(rapport.statuts.values()))}")
        if rapport.refus:
            print(f"Suppression REFUSEE par le verrou : {rapport.refus}")
            return 1
        print(f"Profils dont le texte serait vide : {len(rapport.a_supprimer)}")
        if "--appliquer" not in arguments:
            print("Apercu seulement (ajouter --appliquer pour supprimer).")
            return 0

        extraits = extraits_du_texte(conn)
        rapport = supprimer_texte_parcours(conn, urls, appliquer=True)
        conn.execute("VACUUM")
        integrite = conn.execute("PRAGMA integrity_check").fetchone()[0]
        restants = _textes_non_vides(conn)
    finally:
        conn.close()

    print(f"\nTexte vide pour {len(rapport.a_supprimer)} profils (appliquee : {rapport.appliquee})")
    print(f"Profils portant encore du texte : {restants}")
    print(f"VACUUM fait ; integrity_check : {integrite}")
    print(
        f"Extraits du texte recherches dans le fichier : {len(extraits)}, "
        f"retrouves : {extraits_restants(db_path, extraits)}"
    )
    apres = comparer(reference, exporter(_profils_tries(db_path), depuis_figes=None))
    _afficher_controle("Controle apres suppression (export calcule sur le texte avant)", apres)
    return 0 if apres.conforme and integrite == "ok" and not restants else 1


if __name__ == "__main__":
    sys.exit(main())
