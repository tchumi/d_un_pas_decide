from source.backend.adapters.scraping import profile_email
from source.backend.adapters.scraping.profile_email import (
    SCROLL_POINTER_POSITION,
    clean_email,
    extract_rubriques_from_profile_page,
    extract_section_text,
    scroll_profile_page,
)
from source.backend.adapters.scraping.selectors import LinkedInProfileSelectors


class _FakeLocator:
    def __init__(self, count=0, text="", error=None):
        self._count, self._text, self._error = count, text, error

    def count(self):
        if self._error:
            raise self._error
        return self._count

    @property
    def first(self):
        return self

    def inner_text(self, timeout=None):
        return self._text


class _FakePage:
    """Minimal stand-in for a Playwright Page: no browser in the test suite."""

    def __init__(self, sections):
        self._sections = sections

    def locator(self, selector):
        return self._sections.get(selector.removeprefix("xpath="), _FakeLocator())


def test_section_absente_donne_une_valeur_vide():
    assert extract_section_text(_FakePage({}), "//section") == ""


def test_section_illisible_donne_une_valeur_vide_jamais_une_erreur():
    page = _FakePage({"//section": _FakeLocator(error=TimeoutError("DOM changed"))})

    assert extract_section_text(page, "//section") == ""


def test_rubriques_lues_chacune_par_son_selecteur():
    page = _FakePage(
        {
            LinkedInProfileSelectors.EXPERIENCE_SECTION_XPATH: _FakeLocator(1, " Expérience\nCoach "),
        }
    )

    assert extract_rubriques_from_profile_page(page) == {
        "experience": "Expérience\nCoach",
        "infos": "",
    }


def test_defilement_place_le_pointeur_sur_la_page_avant_la_molette(monkeypatch):
    monkeypatch.setattr(profile_email, "pause_humaine", lambda *_: None)
    appels = []

    class _FakeMouse:
        def move(self, x, y):
            appels.append(("move", x, y))

        def wheel(self, dx, dy):
            appels.append(("wheel", dx, dy))

    class _Page:
        mouse = _FakeMouse()

    scroll_profile_page(_Page(), steps=2)

    assert appels == [("move", *SCROLL_POINTER_POSITION), ("wheel", 0, 600), ("wheel", 0, 600)]


def test_clean_email_accepts_valid_address():
    assert clean_email("marie.dupont@example.com") == "marie.dupont@example.com"


def test_clean_email_strips_whitespace():
    assert clean_email("  marie.dupont@example.com  ") == "marie.dupont@example.com"


def test_clean_email_rejects_missing_value():
    assert clean_email(None) == ""
    assert clean_email("") == ""


def test_clean_email_rejects_malformed_value():
    assert clean_email("pas-un-email") == ""
    assert clean_email("marie.dupont@") == ""
    assert clean_email("@example.com") == ""


def test_url_details_experience_depuis_l_url_du_profil():
    assert profile_email.url_details_experience("https://www.linkedin.com/in/marie-dupont/") == (
        "https://www.linkedin.com/in/marie-dupont/details/experience/"
    )
    assert profile_email.url_details_experience(
        "https://www.linkedin.com/in/marie-dupont?x=1"
    ) == "https://www.linkedin.com/in/marie-dupont/details/experience/"
    assert profile_email.url_details_experience("https://www.linkedin.com/feed/") == ""
    assert profile_email.url_details_experience("") == ""


class _Boutons:
    """Show-more controls that disappear once clicked, or never (stuck=True)."""

    def __init__(self, nombre, stuck=False):
        self.restants = nombre
        self.stuck = stuck
        self.clics = 0

    def count(self):
        return self.restants

    @property
    def first(self):
        return self

    def click(self, timeout=None):
        self.clics += 1
        if not self.stuck:
            self.restants -= 1


class _SectionAvecBoutons:
    def __init__(self, boutons):
        self.boutons = boutons

    def count(self):
        return 1

    @property
    def first(self):
        return self

    def locator(self, selector):
        return self.boutons


class _PageAvecBoutons:
    def __init__(self, boutons):
        self.section = _SectionAvecBoutons(boutons)

    def locator(self, selector):
        return self.section


def test_ouvrir_textes_coupes_clique_chaque_plus(monkeypatch):
    monkeypatch.setattr(profile_email, "pause_humaine", lambda *a: None)
    boutons = _Boutons(3)

    assert profile_email.ouvrir_textes_coupes(_PageAvecBoutons(boutons), "//section") == 3
    assert boutons.restants == 0


def test_ouvrir_textes_coupes_s_arrete_sur_un_bouton_sans_effet(monkeypatch):
    monkeypatch.setattr(profile_email, "pause_humaine", lambda *a: None)
    boutons = _Boutons(1, stuck=True)

    assert profile_email.ouvrir_textes_coupes(_PageAvecBoutons(boutons), "//section") == (
        profile_email.MAX_CLICS_PAR_SECTION
    )


def test_ouvrir_textes_coupes_sans_section_ni_erreur():
    assert profile_email.ouvrir_textes_coupes(_FakePage({}), "//section") == 0


def test_detail_des_postes_lu_par_son_bloc_jamais_main():
    selecteur = LinkedInProfileSelectors.DETAILS_EXPERIENCE_SECTION
    page = _FakePage({selecteur: _FakeLocator(count=1, text=" Coach\n2020 - aujourd’hui ")})

    assert profile_email.extract_details_experience(page) == "Coach\n2020 - aujourd’hui"
    assert profile_email.extract_details_experience(_FakePage({})) == ""
    assert "main" not in selecteur
