"""POC-020 entry script: merge a profile whose LinkedIn address changed.

Charlotte Levêque (identifier 6158a15) was annotated by the client under an
old address (lot 1, empty page at reading time) and collected again under a new
one by POC-019. The annotated row takes the new address and its reading, the
second row is deleted (POC-020 plan, validated on 12/11/2026).

Dry run by default: prints what would change, writes nothing. --appliquer
writes, in one transaction. Take a dated backup of the store first.

No LinkedIn run, no browser, no network call. Raw career text is never
printed, only its length.

Usage:
    python -m source.backend.adapters.storage.run_poc020 [--appliquer]

Run standalone (never via `streamlit run`, see CLAUDE.md rule 6).
"""

import argparse
import sys
from pathlib import Path

from source.backend.adapters.storage.profile_store import (
    DEFAULT_DB_PATH,
    FUSION_FAITE,
    fusionner_profil,
    ouvrir_magasin,
)

URL_ANNOTEE = (
    "https://www.linkedin.com/in/"
    "charlotte-lev%C3%AAque%F0%9F%94%A5coaching-professionnel-6158a15/"
)
URL_NOUVELLE = "https://www.linkedin.com/in/charlotte-lev%C3%AAque-coach-professionnelle-6158a15/"


def _apercu(colonne: str, valeur: str) -> str:
    # Raw text stays in the store (client decision, 03/11/2026): length only.
    if colonne.startswith("texte_"):
        return f"<{len(valeur)} car.>"
    return repr(valeur)


def main(argv: list[str] | None = None, db_path: Path = DEFAULT_DB_PATH) -> int:
    sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--appliquer", action="store_true", help="ecrire la fusion")
    args = parser.parse_args(argv)

    if not db_path.exists():
        print(f"Magasin introuvable : {db_path.resolve()}")
        return 1

    conn = ouvrir_magasin(db_path)
    try:
        avant = conn.execute("SELECT COUNT(*) FROM profils").fetchone()[0]
        rapport = fusionner_profil(conn, URL_ANNOTEE, URL_NOUVELLE, appliquer=args.appliquer)
        apres = conn.execute("SELECT COUNT(*) FROM profils").fetchone()[0]
    finally:
        conn.close()

    print(f"Ligne annotee : {rapport.url_annotee}")
    print(f"Ligne nouvelle : {rapport.url_nouvelle}")
    if rapport.statut != FUSION_FAITE:
        print(f"Fusion refusee : {rapport.statut} — rien n'a ete ecrit")
        return 1

    print("Colonnes reprises de la ligne nouvelle (ancienne -> nouvelle) :")
    for colonne, ancienne, nouvelle in rapport.colonnes_reprises:
        print(f"  {colonne}: {_apercu(colonne, ancienne)} -> {_apercu(colonne, nouvelle)}")
    if args.appliquer:
        print(f"Fusion ecrite : {avant} -> {apres} profils")
    else:
        print(f"Apercu seulement, rien n'a ete ecrit ({avant} profils) — relancer avec --appliquer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
