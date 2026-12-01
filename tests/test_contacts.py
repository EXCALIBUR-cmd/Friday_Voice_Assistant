from friday.contacts import find_contact

CONTACTS = {"mom": "+911111111111", "mani": "+912222222222", "nilesh": "+913333333333"}
ALIASES = {"money": "mani", "many": "mani", "neil": "nilesh", "knee leash": "nilesh", "ghost": "nobody"}


def test_exact_name():
    m = find_contact("Mom", CONTACTS, ALIASES)
    assert (m.name, m.number, m.exact) == ("mom", "+911111111111", True)


def test_alias_for_a_misheard_name():
    m = find_contact("money", CONTACTS, ALIASES)
    assert (m.name, m.exact) == ("mani", True)


def test_fuzzy_match_on_a_close_spelling():
    m = find_contact("nilesh.", CONTACTS, ALIASES)
    assert m.name == "nilesh"


def test_fuzzy_match_through_an_alias():
    m = find_contact("knee lesh", CONTACTS, ALIASES)
    assert (m.name, m.exact) == ("nilesh", False)


def test_unknown_name_returns_none():
    assert find_contact("bartholomew", CONTACTS, ALIASES) is None


def test_alias_pointing_to_a_missing_contact_is_ignored():
    # v1 crashed with KeyError when a nickname mapped to a name with no number.
    assert find_contact("ghost", CONTACTS, ALIASES) is None


def test_no_contacts():
    assert find_contact("mom", {}, {}) is None
