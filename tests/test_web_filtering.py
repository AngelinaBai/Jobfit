from jobfit.services.filtering import matches_opportunity_type, matches_terms
from jobfit.profile import ANGELINA_PROFILE, DEFAULT_JOB_QUERY_TERMS


def test_data_keyword_matches_data_title():
    assert matches_terms("Data Scientist", ["data"])


def test_data_keyword_does_not_match_ai_title_without_data():
    assert not matches_terms("AI Builder Intern", ["data"])


def test_ai_does_not_match_paid_or_training_substrings():
    assert not matches_terms("Paid Media Analyst", ["ai"])
    assert matches_terms("AI Engineer", ["ai"])


def test_quantitative_trader_requires_an_explicit_default_phrase():
    assert not matches_terms("Quantitative Trader - Entry Level", ["quant"])
    assert matches_terms(
        "Quantitative Trader - Entry Level", ["quantitative trader"]
    )


def test_default_query_covers_every_target_role_and_core_data_titles():
    assert set(ANGELINA_PROFILE.target_roles).issubset(DEFAULT_JOB_QUERY_TERMS)
    for title in (
        "Quantitative Analyst",
        "Data Analyst",
        "Data Scientist",
        "Data Engineer",
        "Analytics Engineer",
        "Business Intelligence Analyst",
        "Data Science Intern",
        "Data Engineering Intern",
        "Data Analytics Associate",
    ):
        assert matches_terms(title, DEFAULT_JOB_QUERY_TERMS)


def test_opportunity_type_filter_supports_combined_and_new_grad_only():
    assert matches_opportunity_type("Software Engineer, New Grad", "both")
    assert matches_opportunity_type("Machine Learning Intern", "both")
    assert matches_opportunity_type("Software Engineer, New Grad", "new-grad")
    assert not matches_opportunity_type("Machine Learning Intern", "new-grad")


def test_opportunity_type_filter_handles_intern_only_and_dual_titles():
    assert matches_opportunity_type("Data Science Intern", "intern")
    assert not matches_opportunity_type("Data Scientist, New Graduate", "intern")
    assert matches_opportunity_type("Engineer Intern / New Grad", "new-grad")
    assert matches_opportunity_type("Engineer Intern / New Grad", "intern")


def test_new_grad_filter_recognizes_graduate_job_titles():
    assert matches_opportunity_type("2027 Graduate Software Engineer", "new-grad")
    assert matches_opportunity_type("Graduate Quantitative Researcher", "new-grad")


def test_new_grad_filter_recognizes_junior_and_entry_level_titles():
    assert matches_opportunity_type("Junior Data Engineer", "new-grad")
    assert matches_opportunity_type("Entry-Level Quantitative Analyst", "new-grad")
    assert matches_opportunity_type("Machine Learning Engineer I", "new-grad")


def test_new_grad_filter_uses_at_most_one_year_requirements():
    assert matches_opportunity_type(
        "Data Analyst", "new-grad", "Requires 1 year of relevant experience."
    )
    assert matches_opportunity_type(
        "Quantitative Trader",
        "new-grad",
        "No prior professional experience required.",
    )
    assert not matches_opportunity_type(
        "Data Analyst", "new-grad", "Requires 2 years of relevant experience."
    )
    assert not matches_opportunity_type(
        "Senior Data Analyst", "new-grad", "Requires 1 year of experience."
    )
