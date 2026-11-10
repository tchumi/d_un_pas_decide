"""Centralized CSS/ARIA selectors for LinkedIn people-search scraping.

LinkedIn's DOM changes frequently. Every selector used to drive Playwright
lives here so a broken selector can be fixed in one place instead of being
hunted down across the codebase.
"""


class LinkedInSearchSelectors:
    """Selectors for the LinkedIn "people" search results page.

    LinkedIn's CSS class names are hashed/atomic (e.g. "_3ff84621") and
    regenerated on every deploy - unusable as stable selectors. These
    selectors rely instead on structural ARIA roles and data-testid
    attributes, verified against a live DOM dump on 03/07/2026.
    """

    # One search result card. Scoped under the page's single ARIA list to
    # avoid matching unrelated "listitem" roles elsewhere (right rail,
    # filter pills, etc.).
    RESULT_CARD = '[role="list"] [role="listitem"]'

    # Card-wrapping anchor, relative to a RESULT_CARD - first match gives
    # the profile URL (it wraps the whole card content).
    PROFILE_LINK = 'a[href*="/in/"]'

    # Name link, relative to a RESULT_CARD: the first anchor nested inside
    # a <p> pointing to a profile - distinguishes it from the outer
    # card-wrapping anchor (not inside a <p>) and from "mutual connections"
    # anchors appearing later in the card (pointing to other profiles).
    NAME = 'p a[href*="/in/"]'

    # Headline and location, relative to a RESULT_CARD: each is the sole
    # <p> inside the 1st / 2nd <div> sibling following the name's <p>,
    # within their shared info block. XPath needed for sibling traversal.
    HEADLINE_XPATH = ".//p[.//a[contains(@href,'/in/')]][1]/following-sibling::div[1]//p"
    LOCATION_XPATH = ".//p[.//a[contains(@href,'/in/')]][1]/following-sibling::div[2]//p"

    # Pagination "next page" button. Uses a stable data-testid instead of
    # the old aria-label text, which depended on the account's display
    # language (e.g. "Suivant" in French, "Next" in English).
    NEXT_BUTTON = '[data-testid="pagination-controls-next-button-visible"]'

    # Numbered page buttons of the pagination bar ("pagination-indicator-0"
    # for page 1, and so on), verified against a live DOM dump on 06/10/2026
    # (POC-008). Counting them gives the number of pages LinkedIn offers for
    # a search - the only size indication on the page, which announces no
    # result total.
    PAGINATION_INDICATOR = '[data-testid^="pagination-indicator-"]'


class LinkedInProfileSelectors:
    """Selectors for an individual LinkedIn profile page (contact info).

    Verified against a live DOM dump on 07/07/2026 (see document/Backlog.md
    POC-002): the "Coordonnees" link has no stable id/data-testid, and its
    href is just the profile's own URL with a "#" fragment (LinkedIn opens
    the overlay via JS, not real navigation) - the initial href-based guess
    (.../overlay/contact-info/) never matched. Only its visible text is
    usable, same language-dependency caveat as LinkedInSearchSelectors
    .NEXT_BUTTON before its data-testid fix.
    """

    # XPath needed: no stable attribute on this link, only its visible text
    # ("Coordonnees" / "Contact info" depending on the account's display
    # language).
    CONTACT_INFO_LINK_XPATH = (
        "//a[normalize-space(text())='Coordonnées' "
        "or normalize-space(text())='Contact info']"
    )

    # The contact-info overlay is a real <dialog> element with a stable
    # data-testid, unlike the link that opens it.
    CONTACT_INFO_DIALOG = 'dialog[data-testid="dialog"]'

    # Email link inside the overlay: a mailto: href is a structural HTML
    # semantic rather than a LinkedIn-specific class, so it should stay
    # valid across DOM redesigns as long as LinkedIn keeps exposing email
    # via mailto.
    EMAIL_LINK = 'dialog[data-testid="dialog"] a[href^="mailto:"]'

    # POC-016 - no stable id, same as the contact link: each section is found by
    # its visible heading text, on a whole text node, never with contains():
    # "Expérience" must not match "Expériences de bénévolat".
    # Verified on a live DOM, survey of 30/10/2026 (5 profiles, positions compared
    # by hand with the page): the whole profile sits in a wrapper <section> that
    # also matched and came first, so Experience read Education and Activity too;
    # not(.//section) keeps the section itself. Experience found on all 5, About
    # on the 2 that have one (the 3 others show no such heading).
    EXPERIENCE_SECTION_XPATH = (
        "//section[not(.//section)][.//h2[descendant-or-self::*"
        "[normalize-space(text())='Expérience' or normalize-space(text())='Experience']]]"
    )
    ABOUT_SECTION_XPATH = (
        "//section[not(.//section)][.//h2[descendant-or-self::*"
        "[normalize-space(text())='Infos' or normalize-space(text())='About']]]"
    )

    # Survey diagnostic only: every section heading on the page, printed when
    # a section above is not found.
    SECTION_HEADINGS = "section h2"

    # POC-016 step 7 bis, survey of 10/11/2026 (4 profiles, pages dumped).
    #
    # "… plus" control, relative to a section: matched on its whole visible
    # text, never with contains(), so "Afficher plus de postes" stays out. The
    # header's own "Plus" button is outside the sections this is scoped to.
    # Verified: 5 clicks on 3 profiles, each removed only its own label - the
    # text was all in inner_text already (a display cut). Survey use only.
    SHOW_MORE_XPATH = (
        ".//*[self::button or self::a or @role='button']"
        "[normalize-space(.)='… plus' or normalize-space(.)='…plus'"
        " or normalize-space(.)='... plus' or normalize-space(.)='plus'"
        " or normalize-space(.)='… see more' or normalize-space(.)='see more'"
        " or normalize-space(.)='… more' or normalize-space(.)='more']"
    )
    # "Tout afficher" link of a truncated list of positions, relative to the
    # Experience section, and the detail page it leads to (built from the
    # profile URL when the link is not found).
    # Verified: link found on the 2 truncated profiles, not on the complete one.
    DETAILS_EXPERIENCE_LINK = 'a[href*="/details/experience"]'
    DETAILS_EXPERIENCE_PATH = "details/experience/"
    # The detail page has no "Expérience" <h2> (its section headings are only
    # the notification badge), but its list sits in a block with a stable
    # data-testid, "profile_ExperienceDetailsSection_<slug>". Verified on 3
    # dumps: 6 -> 10 and 5 -> 10 positions on the truncated profiles, 2 -> 2 on
    # the complete one. Never <main>: it also holds "Plus de profils pour
    # vous", other people's titles. Absent on LinkedIn's "Il y a un problème".
    DETAILS_EXPERIENCE_SECTION = 'div[data-testid^="profile_ExperienceDetailsSection"]'

    # Pages that mean "stop visiting", not "this profile has no section". The
    # title is the Cloudflare block page observed on 30/10/2026; the URL
    # fragments are LinkedIn's own security and login redirects.
    BLOCKED_TITLE_MARKER = "Attention Required"
    BLOCKED_URL_MARKERS = ("/checkpoint/", "/authwall", "/login", "/uas/login")


class LinkedInInviteSelectors:
    """Selectors for the "invite with note" flow (POC-005).

    Verified against a live DOM dump on 08/07/2026 (see document/Backlog.md
    POC-005): the overflow "..." button in the profile header has a stable
    aria-label ("Plus"), unlike its icon. The "Se connecter" menu item and
    the "Ajouter une note"/"Envoyer" buttons have no stable id/data-testid
    (same caveat as LinkedInProfileSelectors), so they're matched by visible
    text - except the note textarea, which does have a stable semantic id.
    """

    # Overflow menu button next to "Message" in the profile header. Distinct
    # from unrelated overflow buttons elsewhere on the page (e.g. feed post
    # menus, which use a different, longer aria-label). Matches 3 elements
    # in practice (confirmed live, 08/07/2026) - likely duplicate markup for
    # responsive breakpoints, only one of which is actually visible/
    # actionable at a time. No ":visible" filter here: Playwright's
    # actionability check on a locator pre-filtered with ":visible" still
    # timed out live even though the button was visible on screen (see
    # document/Backlog.md POC-005) - each match is tried individually
    # instead (see internal_invite_test.py).
    OVERFLOW_MENU_BUTTON = 'button[aria-label="Plus"]'

    # "Se connecter" item in the overflow dropdown: a <p>, not the <span>
    # used by unrelated "connect" buttons elsewhere on the page (e.g. the
    # "People you may know" carousel) - this disambiguates it structurally.
    # normalize-space(.) (whole subtree text) rather than normalize-space
    # (text()) (direct text children only), in case of incidental nested
    # markup - see ADD_NOTE_BUTTON_XPATH below for why this matters.
    CONNECT_MENU_ITEM_XPATH = (
        "//p[normalize-space(.)='Se connecter' or normalize-space(.)='Connect']"
    )

    # "Ajouter une note" button, in the "Ajouter une note a votre
    # invitation ?" prompt revealed after clicking "Se connecter". This
    # prompt is visually distinct from the rest of the flow (rounded card,
    # separate close button) and, confirmed live (08/07/2026, see
    # document/Backlog.md POC-005), never appears in page.content() or in
    # any XPath query despite being visibly rendered on screen - consistent
    # with a shadow-DOM-based component: native XPath (document.evaluate)
    # cannot pierce shadow roots, but Playwright's own CSS selector engine
    # does. An exact-text match (:text-is()) still found nothing live
    # though - the button's exact text content likely includes an extra
    # hidden a11y node beyond the visible label - so this uses a substring
    # match (:has-text()) instead, confirmed live to find exactly 1 match.
    ADD_NOTE_BUTTON = 'button:has-text("Ajouter une note"), button:has-text("Add a note")'

    # Invitation note textarea: stable, semantic id (not hashed). Plain CSS
    # (unlike ADD_NOTE_BUTTON above), so not affected by the shadow-DOM
    # caveat either way.
    NOTE_TEXTAREA = "#custom-message"

    # Final send button, once the note has been typed - same component and
    # shadow-DOM/substring-match caveats as ADD_NOTE_BUTTON. Excludes
    # "Envoyer sans note" (the alternate, skip-the-note button on the
    # previous screen of the same prompt, which also contains "Envoyer" as
    # a substring) with :not(), which this flow never clicks.
    SEND_INVITATION_BUTTON = (
        'button:has-text("Envoyer"):not(:has-text("sans note")), '
        'button:has-text("Send"):not(:has-text("without a note"))'
    )


class LinkedInAuthSelectors:
    """Selectors/markers used to detect whether a manual login is needed."""

    # URL fragment seen once logged in and on the main feed. Its absence is
    # treated as "not logged in" - a logged-out session doesn't reliably
    # expose a "login"/"authwall" marker on the plain homepage URL.
    FEED_URL_MARKER = "feed"
