from pipelines.text import (
    classify_role_family,
    detect_seniority,
    html_to_text,
    normalize_company,
    normalize_location,
    normalize_title,
)


def test_html_to_text_strips_tags_and_keeps_paragraphs() -> None:
    out = html_to_text(
        "<p>First&nbsp;line</p><ul><li>Python</li><li>SQL</li></ul><script>x()</script>"
    )
    assert out.splitlines() == ["First line", "Python", "SQL"]


def test_html_to_text_removes_boilerplate() -> None:
    out = html_to_text("<p>Build APIs</p><p>Please mention the word BANANA when applying</p>")
    assert out == "Build APIs"


def test_html_to_text_handles_empty() -> None:
    assert html_to_text(None) == ""


def test_normalize_title_removes_location_noise() -> None:
    assert normalize_title("Senior Data Engineer (Remote, EU)") == "senior data engineer"
    assert normalize_title("Backend Developer (m/w/d)") == "backend developer"


def test_seniority() -> None:
    assert detect_seniority("Sr. Backend Engineer") == "senior"
    assert detect_seniority("Junior Data Analyst") == "junior"
    assert detect_seniority("Staff ML Engineer") == "lead"
    assert detect_seniority("Software Engineer") == "mid"


def test_role_family_ordering_prefers_specific() -> None:
    assert classify_role_family("Machine Learning Engineer") == "ml_ai"
    assert classify_role_family("Full Stack Developer") == "fullstack"
    assert classify_role_family("Senior Data Engineer") == "data_engineering"
    assert classify_role_family("Account Executive") == "other"
    assert classify_role_family("Sales Engineer") == "software_engineering"


def test_location_and_company() -> None:
    assert normalize_location("Remote - Worldwide") == ("Worldwide", True)
    assert normalize_location(None) == (None, None)
    assert normalize_company("Acme Inc.") == "acme"
