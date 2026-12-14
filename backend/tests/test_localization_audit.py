"""
Comprehensive Localization Audit Test Suite for GovScheme AI.
Verifies English (en), Telugu (te), and Hindi (hi) across:
- Dynamic eligibility failure reasons, matched criteria, missing docs, explanations
- Recommendation engine reasons & conditions
- Search engine multilingual queries & localized suggestions
- RAG Chatbot multilingual understanding & response language stability
- Scheme details localization lookup
- Locale key parity across frontend/backend test locales
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import MagicMock, AsyncMock

from app.models.user import User
from app.models.scheme import Scheme
from app.services.eligibility_rules import (
    check_hard_eligibility,
    calculate_eligibility_percentage,
)
from app.services.eligibility_checker import EligibilityChecker
from app.services.recommendation_engine import RecommendationEngine
from app.services.search_engine import SearchEngine
from app.services.rag_chatbot import RAGChatbot
from app.services.i18n import (
    normalize_lang,
    translate_state,
    translate_scheme_category,
    translate_document,
    get_scheme_field,
)


def make_user(**kwargs) -> User:
    u = MagicMock(spec=User)
    defaults = dict(
        id=1,
        email="audit@example.com",
        full_name="Test Citizen",
        age=25,
        gender="male",
        category="General",
        state="Andhra Pradesh",
        income=15000.0,
        annual_family_income=180000.0,
        occupation="Farmer",
        education="Graduate",
        employment_status="self_employed",
        is_farmer=True,
        is_student=False,
        is_widow=False,
        is_senior_citizen=False,
        is_disabled=False,
        is_pregnant_woman=False,
        is_business_owner=False,
        minority_status=False,
        profile_completed=True,
        profile_completion_percentage=90.0,
    )
    defaults.update(kwargs)
    for k, v in defaults.items():
        setattr(u, k, v)
    return u


def make_scheme(**kwargs) -> Scheme:
    s = MagicMock(spec=Scheme)
    defaults = dict(
        id=1,
        scheme_name="Pre-Matric Scholarship for ST Students",
        slug="test-st-puducherry-scheme",
        level="State",
        scheme_category="Education & Learning, Social welfare & Empowerment",
        eligibility="Restricted to ST students residing in Puducherry.",
        details="Financial scholarship for ST students.",
        benefits="₹10,000 per annum",
        application_process="Apply online at state portal.",
        documents_required="Aadhaar Card, Caste Certificate, Income Certificate, Bank Passbook",
        target_category="ST",
        target_state="Puducherry",
        target_gender=None,
        min_age=None,
        max_age=None,
        max_income=250000.0,
        requires_farmer=False,
        requires_student=True,
        requires_disability=False,
        requires_widow=False,
        requires_senior_citizen=False,
        is_active=True,
        view_count=10,
        application_link="https://example.gov.in",
        official_website="https://example.gov.in",
    )
    defaults.update(kwargs)
    for k, v in defaults.items():
        setattr(s, k, v)
    return s


def contains_telugu(text: str) -> bool:
    return any("\u0C00" <= c <= "\u0C7F" for c in text)


def contains_hindi(text: str) -> bool:
    return any("\u0900" <= c <= "\u097F" for c in text)


class TestDynamicEligibilityLocalization:
    """Verify dynamically generated eligibility reasons & criteria are translated in en, te, hi."""

    def test_failed_reasons_st_and_puducherry_in_telugu(self):
        user = make_user(category="General", state="Andhra Pradesh", is_student=False)
        scheme = make_scheme()
        passes, failed = check_hard_eligibility(user, scheme, lang="te")
        assert passes is False
        assert len(failed) >= 2
        reasons_text = " ".join(f["reason"] for f in failed)
        assert contains_telugu(reasons_text), f"Expected Telugu failure reasons, got: {reasons_text}"
        assert "This scheme is restricted" not in reasons_text
        assert "పుదుచ్చేరి" in reasons_text
        assert "ఎస్టీ" in reasons_text

    def test_failed_reasons_st_and_puducherry_in_hindi(self):
        user = make_user(category="General", state="Andhra Pradesh", is_student=False)
        scheme = make_scheme()
        passes, failed = check_hard_eligibility(user, scheme, lang="hi")
        assert passes is False
        assert len(failed) >= 2
        reasons_text = " ".join(f["reason"] for f in failed)
        assert contains_hindi(reasons_text), f"Expected Hindi failure reasons, got: {reasons_text}"
        assert "This scheme is restricted" not in reasons_text
        assert "पुदुच्चेरी" in reasons_text
        assert "अनुसूचित जनजाति" in reasons_text

    def test_zero_false_positives_preserved_across_languages(self):
        user = make_user(category="General", state="Andhra Pradesh")
        scheme = make_scheme()
        for lang in ("en", "te", "hi"):
            passes, failed = check_hard_eligibility(user, scheme, lang=lang)
            eligible, pct, score, matched = calculate_eligibility_percentage(user, scheme, passes, failed, lang=lang)
            assert eligible is False
            assert pct == 0.0
            assert score == 0.0
            assert matched == []

    def test_matched_criteria_localized(self):
        user = make_user(category="ST", state="Puducherry", is_student=True, gender="female", age=20)
        scheme = make_scheme(target_gender="female", min_age=18, max_age=25)
        for lang, check_fn in [("te", contains_telugu), ("hi", contains_hindi)]:
            passes, failed = check_hard_eligibility(user, scheme, lang=lang)
            assert passes is True
            eligible, pct, score, matched = calculate_eligibility_percentage(user, scheme, passes, failed, lang=lang)
            assert eligible is True
            assert pct > 0
            joined = " ".join(matched)
            assert check_fn(joined), f"Expected localized matched criteria for {lang}, got: {joined}"

    def test_checker_evaluate_scheme_localized(self):
        db = MagicMock()
        checker = EligibilityChecker(db)
        user = make_user(category="General", state="Andhra Pradesh")
        scheme = make_scheme()

        res_te = checker._evaluate_scheme(user, scheme, [], lang="te")
        assert res_te["is_eligible"] is False
        assert res_te["eligibility_percentage"] == 0.0
        assert contains_telugu(res_te["explanation"])
        assert all(contains_telugu(d) for d in res_te["missing_documents"])

        res_hi = checker._evaluate_scheme(user, scheme, [], lang="hi")
        assert res_hi["is_eligible"] is False
        assert res_hi["eligibility_percentage"] == 0.0
        assert contains_hindi(res_hi["explanation"])
        assert all(contains_hindi(d) for d in res_hi["missing_documents"])


class TestRecommendationLocalization:
    """Verify recommendation engine reasons & conditions are localized without altering scores."""

    def test_score_identical_reasons_localized(self):
        db = MagicMock()
        engine = RecommendationEngine(db)
        user = make_user(category="SC", state="Telangana", occupation="Farmer", is_farmer=True)
        scheme = make_scheme(
            level="Central",
            target_category=None,
            target_state=None,
            requires_student=False,
            requires_farmer=True,
            eligibility="For SC farmers nationwide. Annual income below ₹2,50,000.",
            details="Agriculture support for farmers.",
            scheme_category="Agriculture",
        )

        en_res = engine._score_scheme(user, scheme, lang="en")
        te_res = engine._score_scheme(user, scheme, lang="te")
        hi_res = engine._score_scheme(user, scheme, lang="hi")

        # Scores must remain identical regardless of language!
        assert en_res["total_score"] == te_res["total_score"] == hi_res["total_score"]
        assert en_res["confidence"] == te_res["confidence"] == hi_res["confidence"]

        assert len(te_res["reasons"]) > 0
        assert contains_telugu(" ".join(te_res["reasons"]))
        assert contains_telugu(" ".join(te_res["matched"]))

        assert len(hi_res["reasons"]) > 0
        assert contains_hindi(" ".join(hi_res["reasons"]))
        assert contains_hindi(" ".join(hi_res["matched"]))


class TestChatbotLanguageStability:
    """Verify chatbot respects selected UI language and handles EN/TE/HI queries."""

    def test_extract_scheme_name_multilingual(self):
        db = MagicMock()
        bot = RAGChatbot(db)
        assert "Kisan" in bot._extract_scheme_name("PM కిసాన్ కు నాకు అర్హత ఉందా?")
        assert "Kisan" in bot._extract_scheme_name("क्या मैं PM किसान के लिए पात्र हूँ?")
        assert "PMAY" in bot._extract_scheme_name("PMAY కి ఎలా దరఖాస్తు చేయాలి?")

    def test_generate_answer_localized_headers(self):
        db = MagicMock()
        bot = RAGChatbot(db)
        scheme = make_scheme(slug="non-existent-slug-for-unit-test")
        ans_te, _, _ = bot._generate_answer("benefits?", "benefits", [scheme], language="te")
        ans_hi, _, _ = bot._generate_answer("benefits?", "benefits", [scheme], language="hi")
        assert contains_telugu(ans_te)
        assert contains_hindi(ans_hi)


class TestSearchAndI18nHelpers:
    """Verify i18n helpers, state/category/doc translations, and search suggestions."""

    def test_normalize_lang(self):
        assert normalize_lang("te-IN,te;q=0.9") == "te"
        assert normalize_lang("hi") == "hi"
        assert normalize_lang("fr") == "en"
        assert normalize_lang(None) == "en"

    def test_state_and_category_translations(self):
        assert contains_telugu(translate_state("Puducherry", "te"))
        assert contains_hindi(translate_state("Puducherry", "hi"))
        assert contains_telugu(translate_scheme_category("Agriculture, Women and Child", "te"))
        assert contains_hindi(translate_scheme_category("Agriculture, Women and Child", "hi"))
        assert contains_telugu(translate_document("income_certificate", "te"))
        assert contains_hindi(translate_document("income_certificate", "hi"))

    @pytest.mark.asyncio
    async def test_search_suggestions_localized(self):
        db = MagicMock()
        engine = SearchEngine(db)
        sugg_te = await engine._generate_suggestions("farmer", lang="te")
        sugg_hi = await engine._generate_suggestions("farmer", lang="hi")
        assert len(sugg_te) > 0 and all(contains_telugu(s) for s in sugg_te)
        assert len(sugg_hi) > 0 and all(contains_hindi(s) for s in sugg_hi)


class TestLocaleParity:
    """Verify all keys in tests/locales/en.py exist in te.py and hi.py."""

    def test_deep_key_parity_and_non_empty(self):
        from locales.en import en
        from locales.te import te
        from locales.hi import hi

        def flatten(d, prefix=""):
            out = {}
            for k, v in d.items():
                p = f"{prefix}.{k}" if prefix else k
                if isinstance(v, dict):
                    out.update(flatten(v, p))
                else:
                    out[p] = v
            return out

        en_flat = flatten(en)
        te_flat = flatten(te)
        hi_flat = flatten(hi)

        assert set(en_flat.keys()) == set(te_flat.keys())
        assert set(en_flat.keys()) == set(hi_flat.keys())
        for k, v in te_flat.items():
            assert isinstance(v, str) and len(v.strip()) > 0, f"Empty te key: {k}"
        for k, v in hi_flat.items():
            assert isinstance(v, str) and len(v.strip()) > 0, f"Empty hi key: {k}"
