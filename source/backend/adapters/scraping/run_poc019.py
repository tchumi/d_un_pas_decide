"""POC-019 entry script: collect new profiles and read them in the same pass.

One LinkedIn session, three phases, in this order:
1. search (the configured queries, as run_poc001) - no profile page is
   visited while paginating; each collected profile is scored on its card
   title (scorer_profils) and written to the store with the journal;
2. reading: the profile page of every profile this pass collected
   (Experience, About), written one by one (as run_poc002);
3. complement: the positions' detail page of the profiles whose list is
   truncated and whose verdict is provisional (as run_poc002 --complement).

A block page stops the pass at once, in any phase: nothing more is loaded.
Everything already collected or read stays in the store. --reprise resumes
without searching: it reads the batch's profiles still unread, then
completes the ones due. The batch is every profile collected from
LOT_DEBUT on, so a resumption never touches the earlier profiles.

Usage:
    python -m source.backend.adapters.scraping.run_poc019 --profils 10
    python -m source.backend.adapters.scraping.run_poc019 --reprise

Run standalone (never via `streamlit run`, see CLAUDE.md rule 6).
"""

import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from source.backend.adapters.scraping.browser_session import (
    ensure_logged_in,
    open_browser_session,
)
from source.backend.adapters.scraping.profile_search import (
    MAX_PAGES,
    ResultatRecherche,
    ResultatRequete,
    parcourir_requetes,
    pause_humaine,
    search_and_extract,
)
from source.backend.adapters.scraping.run_poc001 import afficher_bilan, lignes_journal
from source.backend.adapters.scraping.run_poc002 import (
    ARRET_BLOCAGE,
    BilanLecture,
    _afficher_bilan,
    _lecteur_complement,
    _lecteur_playwright,
    lire_lot,
    page_bloquee,
    urls_a_completer,
)
from source.backend.adapters.storage.journal_collecte import (
    JOURNAL_COLLECTE,
    journaliser_collecte,
)
from source.backend.adapters.storage.profile_store import (
    DEFAULT_DB_PATH,
    enregistrer_lecture_complementaire,
    enregistrer_lecture_parcours,
    enregistrer_profils,
    ouvrir_magasin,
    profils_a_completer,
    profils_a_lire,
    urls_connues,
)
from source.backend.adapters.storage.run_poc014_evaluation import lire_profils_lecture_seule
from source.backend.core.profile_scoring import ReglesScoring, charger_regles, scorer_profils
from source.backend.core.requetes_recherche import Requete, charger_requetes

PROFILE_DIR = Path("./browser_profile")

# First collection day of the current batch (POC-021): every profile
# collected from this date on belongs to it. It bounds --reprise, so a
# resumption never revisits the 181 earlier profiles, whose indicators are
# frozen (POC-016 step 11): completing one would change its text.
LOT_DEBUT = "2026-12-08"

# Pause between two phases of the pass (search -> reading -> complement),
# in seconds: as long as the one between two searches in run_poc001.
PAUSE_ENTRE_PHASES = (8.0, 15.0)

LireProfil = Callable[[dict[str, str]], tuple[str, object]]


@dataclass
class BilanCollecte:
    """Outcome of the search phase: per-query results, what was stored, any block."""

    bilans: list[ResultatRequete] = field(default_factory=list)
    nouveaux: list[str] = field(default_factory=list)
    journalisees: int = 0
    blocage: str = ""


@dataclass
class BilanSuite:
    """Outcome of the reading and complement phases (None: phase not run)."""

    lecture: BilanLecture | None = None
    complement: BilanLecture | None = None

    @property
    def bloque(self) -> bool:
        phases = (self.lecture, self.complement)
        return any(b is not None and b.arret == ARRET_BLOCAGE for b in phases)


def collecter_lot(
    conn,
    requetes: tuple[Requete, ...],
    plafond: int,
    rechercher: Callable[[Requete, int, frozenset[str]], ResultatRecherche],
    titre_bloque: Callable[[], str],
    regles: ReglesScoring,
    jour: str,
    journal: Path = JOURNAL_COLLECTE,
) -> BilanCollecte:
    """Search phase: collect, score on the card title, store, journal.

    titre_bloque is checked after every search and returns the block page's
    title, or "": search_and_extract alone would read a block page as an
    exhausted search (no card). Once blocked, the following queries are not
    run - the search is never called again - and are left out of the result.
    What was collected before the block is stored all the same.
    """
    bilan = BilanCollecte()

    def rechercher_sauf_blocage(
        requete: Requete, quota: int, exclues: frozenset[str]
    ) -> ResultatRecherche:
        if bilan.blocage:
            return ResultatRecherche([], "", 0)
        resultat = rechercher(requete, quota, exclues)
        bilan.blocage = titre_bloque()
        return resultat

    bilans = parcourir_requetes(requetes, rechercher_sauf_blocage, plafond, urls_connues(conn))
    if bilan.blocage:
        # The queries after the blocked one were never run: keep them out.
        bilans = [b for b in bilans if b.resultat.raison_arret]
    bilan.bilans = bilans

    profils = [p for b in bilans for p in b.resultat.profils]
    enregistrement = enregistrer_profils(conn, scorer_profils(profils, regles), jour)
    bilan.nouveaux = enregistrement.nouveaux
    bilan.journalisees = journaliser_collecte(
        lignes_journal(bilans, enregistrement.nouveaux, jour), journal
    )
    return bilan


def _profils_du_lot(db_path: Path | str, urls: set[str]) -> list[dict[str, str]]:
    return [p for p in lire_profils_lecture_seule(db_path) if p["url"] in urls]


def lire_et_completer(
    conn,
    db_path: Path | str,
    urls_du_lot: set[str],
    lire_profil: LireProfil,
    lire_detail: LireProfil,
    pause: Callable[[], None] = lambda: None,
) -> BilanSuite:
    """Reading then complement phases, restricted to the batch's URLs.

    Reading: the batch's profiles never read (profils_a_lire), each written
    as soon as read. Complement, only if the reading did not stop early: the
    batch's profiles whose list is truncated and verdict provisional
    (urls_a_completer), minus the empty readings - read a moment ago, a second
    look would bring nothing - and minus those already completed.
    """
    suite = BilanSuite()
    a_lire = [p for p in profils_a_lire(conn) if p["url"] in urls_du_lot]
    if a_lire:
        pause()
        suite.lecture = lire_lot(
            a_lire,
            lire_profil,
            lambda url, experience, infos: enregistrer_lecture_parcours(
                conn, url, experience, infos
            ),
        )
        if suite.lecture.arret:
            # Block page, or a guard tripped (selectors presumed broken):
            # loading more pages would not help.
            return suite

    lus = _profils_du_lot(db_path, urls_du_lot)
    vides = {
        p["url"]
        for p in lus
        if not (p.get("texte_experience") or "").strip()
        and not (p.get("texte_infos") or "").strip()
    }
    a_completer = profils_a_completer(conn, [u for u in urls_a_completer(lus) if u not in vides])
    if a_completer:
        pause()
        suite.complement = lire_lot(
            a_completer,
            lire_detail,
            lambda url, experience, infos: enregistrer_lecture_complementaire(
                conn, url, experience, infos
            ),
        )
    return suite


def lire_plafond(arguments: list[str], maximum: int) -> int | None:
    """The --profils N value if 1 <= N <= maximum, else None (the run is refused)."""
    if arguments[:1] != ["--profils"] or len(arguments) != 2 or not arguments[1].isdigit():
        return None
    plafond = int(arguments[1])
    return plafond if 1 <= plafond <= maximum else None


def _afficher_suite(suite: BilanSuite) -> None:
    for nom, bilan in (("Lecture", suite.lecture), ("Complement", suite.complement)):
        print(f"\n=== {nom} ===")
        if bilan is None:
            print("Phase non lancee (rien a traiter, ou blocage avant).")
        else:
            _afficher_bilan(bilan)


def _pause_entre_phases() -> None:
    pause_humaine(*PAUSE_ENTRE_PHASES)


def _titre_bloque(page) -> Callable[[], str]:
    def titre_bloque() -> str:
        titre = page.title()
        return (titre or "page de blocage") if page_bloquee(page.url, titre) else ""

    return titre_bloque


def main() -> None:
    # Emoji in LinkedIn names would kill the run on a cp1252 console (see run_poc002).
    sys.stdout.reconfigure(errors="replace")
    arguments = sys.argv[1:]
    reprise = arguments == ["--reprise"]

    # Loaded before opening anything: a malformed file must fail here.
    configuration = charger_requetes()
    regles = charger_regles()
    if not reprise:
        plafond = lire_plafond(arguments, configuration.max_profils_par_run)
        if plafond is None:
            print(
                "Usage : run_poc019 --profils N (1 <= N <= max_profils_par_run = "
                f"{configuration.max_profils_par_run}) ou run_poc019 --reprise"
            )
            return
        requetes = configuration.actives()
        print(f"{len(requetes)} requete(s) active(s), plafond de la passe : {plafond} profils")

    conn = ouvrir_magasin(DEFAULT_DB_PATH)
    try:
        if reprise:
            urls_du_lot = {
                p["url"]
                for p in lire_profils_lecture_seule(DEFAULT_DB_PATH)
                if (p.get("date_collecte") or "") >= LOT_DEBUT
            }
            print(
                f"Reprise sans recherche : {len(urls_du_lot)} profil(s) du lot "
                f"(collectes depuis {LOT_DEBUT})"
            )
            if not urls_du_lot:
                return
        else:
            connus = len(urls_connues(conn))
            print(f"{connus} profils deja connus du magasin — ils seront ignores")

        with open_browser_session(PROFILE_DIR) as (context, page):
            ensure_logged_in(page, context)

            if not reprise:
                premiere = True

                def rechercher(
                    requete: Requete, quota: int, exclues: frozenset[str]
                ) -> ResultatRecherche:
                    nonlocal premiere
                    if not premiere:
                        pause_humaine(8, 15)
                    premiere = False
                    return search_and_extract(
                        page,
                        requete.mots_cles,
                        quota,
                        exclues,
                        requete.max_pages or MAX_PAGES,
                        requete.geo_urns,
                    )

                collecte = collecter_lot(
                    conn,
                    requetes,
                    plafond,
                    rechercher,
                    _titre_bloque(page),
                    regles,
                    date.today().isoformat(),
                )
                print("\n=== Recherche ===")
                # After a block, the queries left out were skipped, not capped.
                lancees = tuple(b.requete for b in collecte.bilans)
                afficher_bilan(collecte.bilans, lancees if collecte.blocage else requetes)
                ajoutes = len(collecte.nouveaux)
                print(f"{ajoutes} profils ajoutes au magasin (score du titre calcule)")
                print(f"{collecte.journalisees} ligne(s) ajoutee(s) au journal {JOURNAL_COLLECTE}")
                if collecte.blocage:
                    print(
                        f"PAGE DE BLOCAGE pendant la recherche ({collecte.blocage}) : passe "
                        "arretee, aucune visite. Ne pas relancer sans en decider."
                    )
                    return
                urls_du_lot = set(collecte.nouveaux)

            suite = lire_et_completer(
                conn,
                DEFAULT_DB_PATH,
                urls_du_lot,
                _lecteur_playwright(page),
                _lecteur_complement(page, set()),
                _pause_entre_phases,
            )
        _afficher_suite(suite)
        if suite.bloque:
            print("\nReprise ulterieure, sans recherche : run_poc019 --reprise")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
