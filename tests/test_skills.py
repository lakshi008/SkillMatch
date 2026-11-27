from pipelines.skills.extract import DictionaryExtractor, LinkedExtractor, Linker, candidate_phrases
from pipelines.skills.taxonomy import get_taxonomy

D = DictionaryExtractor()


def names(text: str, tags: list[str] | None = None) -> dict[str, bool]:
    return {e.skill: e.required for e in D.extract(text, tags)}


def test_alias_normalisation() -> None:
    tax = get_taxonomy()
    assert (
        tax.canonical("pytorch") == tax.canonical("PyTorch") == tax.canonical("torch") == "PyTorch"
    )
    assert tax.canonical("k8s") == "Kubernetes"
    assert tax.canonical("not a skill") is None


def test_dictionary_matches_aliases_case_insensitively() -> None:
    got = names("We use PYTORCH, postgres and k8s daily.")
    assert {"PyTorch", "PostgreSQL", "Kubernetes"} <= set(got)


def test_ambiguous_words_need_exact_case_and_context() -> None:
    assert "Go" not in names("Go ahead and apply.")
    assert "Go" not in names("we go to conferences")
    assert "Go" in names("Services are written in Go and Python.")


def test_required_vs_preferred_sections() -> None:
    got = names("Requirements\nPython and SQL\nNice to have\nKafka experience")
    assert got["Python"] is True and got["Kafka" if "Kafka" in got else "Apache Kafka"] is False


def test_inline_preferred() -> None:
    assert names("Terraform is a plus")["Terraform"] is False


def test_tags_count_as_skills() -> None:
    assert "React" in names("", ["react"])


def test_fuzzy_linker_catches_typos() -> None:
    ext = LinkedExtractor(D, Linker(use_embeddings=False))
    got = {e.skill for e in ext.extract("Stack: Kubernetess, Terrafrom, Postgres")}
    assert {"Kubernetes", "Terraform", "PostgreSQL"} <= got


def test_candidate_phrases_from_lists() -> None:
    c = candidate_phrases("Tools: Foo, Bar, Baz and Qux")
    assert "Bar" in c and "Baz" in c
