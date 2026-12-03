from app.matching.experience import assess_experience
from app.text import clean_html
from app.sources.rss_feeds import _location


def test_html_parser_discards_scripts_and_styles():
    content = "<script>3 years experience required</script><style>hidden</style><p>Python &amp; Django</p>"
    assert clean_html(content) == "Python & Django"


def test_html_paragraphs_do_not_blend_preferred_and_required_experience():
    content = "<p>3 years of experience required</p><p>5 years of experience preferred</p>"
    evidence = assess_experience(content)
    assert evidence.maximum_required_years == 3
    assert evidence.maximum_preferred_years == 5


def test_long_remote_separators_are_handled_without_ambiguous_patterns():
    content = "Remote" + " " * 50_000 + "worldwide"
    assert _location(content, False) == ("Remote worldwide", "Remote worldwide", True)


def test_long_remote_separators_do_not_create_false_eligibility():
    content = "Remote" + " " * 50_000 + "for a US employer"
    assert _location(content, False)[1] == ""
