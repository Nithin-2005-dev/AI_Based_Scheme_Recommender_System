"""
End-to-End FastAPI API Localization Audit Tests.
Tests live FastAPI routes against govscheme.db in English (en), Telugu (te), and Hindi (hi):
- /api/v1/schemes?lang=...
- /api/v1/schemes/{slug}?lang=...
- /api/v1/eligibility/eligible?lang=...
- /api/v1/eligibility/ineligible?lang=...
- /api/v1/eligibility/check/{scheme_id}?lang=...
- /api/v1/recommendations?top_k=5&lang=...
- /api/v1/search?q=farmer&lang=...
- /api/v1/chatbot (language stability & localized responses)
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import MagicMock

from main import app
from app.api.deps import get_current_user
from app.core.database import get_db, async_session_factory
from app.models.user import User


def _mock_citizen() -> User:
    u = MagicMock(spec=User)
    u.id = 99999
    u.email = "citizen.audit@example.com"
    u.full_name = "Audit Citizen"
    u.role = "citizen"
    u.age = 28
    u.gender = "male"
    u.category = "General"
    u.state = "Andhra Pradesh"
    u.income = 15000.0
    u.annual_family_income = 180000.0
    u.occupation = "Farmer"
    u.education = "Graduate"
    u.employment_status = "self_employed"
    u.is_farmer = True
    u.is_student = False
    u.is_widow = False
    u.is_senior_citizen = False
    u.is_disabled = False
    u.is_pregnant_woman = False
    u.is_business_owner = False
    u.minority_status = False
    u.profile_completed = True
    u.profile_completion_percentage = 92.0
    return u


def has_te(s: str) -> bool:
    return any("\u0C00" <= c <= "\u0C7F" for c in s)


def has_hi(s: str) -> bool:
    return any("\u0900" <= c <= "\u097F" for c in s)


@pytest_asyncio.fixture
async def client():
    async def _readonly_db():
        async with async_session_factory() as session:
            try:
                yield session
            finally:
                await session.rollback()
                await session.close()

    app.dependency_overrides[get_current_user] = _mock_citizen
    app.dependency_overrides[get_db] = _readonly_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_schemes_list_and_detail_localized(client: AsyncClient):
    # English
    r_en = await client.get("/api/v1/schemes?page=1&page_size=3&lang=en")
    assert r_en.status_code == 200
    data_en = r_en.json()
    assert len(data_en["schemes"]) == 3
    slug = data_en["schemes"][0]["slug"]

    # Telugu
    r_te = await client.get("/api/v1/schemes?page=1&page_size=3&lang=te")
    assert r_te.status_code == 200
    data_te = r_te.json()
    assert has_te(data_te["schemes"][0]["scheme_name"])
    assert has_te(data_te["schemes"][0]["details"])

    # Hindi
    r_hi = await client.get("/api/v1/schemes?page=1&page_size=3&lang=hi")
    assert r_hi.status_code == 200
    data_hi = r_hi.json()
    assert has_hi(data_hi["schemes"][0]["scheme_name"])
    assert has_hi(data_hi["schemes"][0]["details"])

    # Scheme detail in Telugu & Hindi
    d_te = await client.get(f"/api/v1/schemes/{slug}?lang=te")
    assert d_te.status_code == 200
    detail_te = d_te.json()
    assert has_te(detail_te["details"])
    assert has_te(detail_te["eligibility"])

    d_hi = await client.get(f"/api/v1/schemes/{slug}?lang=hi")
    assert d_hi.status_code == 200
    detail_hi = d_hi.json()
    assert has_hi(detail_hi["details"])
    assert has_hi(detail_hi["eligibility"])


@pytest.mark.asyncio
async def test_eligibility_endpoints_localized(client: AsyncClient):
    for lang, check in [("te", has_te), ("hi", has_hi)]:
        r_elig = await client.get(f"/api/v1/eligibility/eligible?page=1&page_size=5&lang={lang}")
        assert r_elig.status_code == 200
        j_elig = r_elig.json()
        assert j_elig["eligible_count"] > 0
        first_elig = j_elig["schemes"][0]
        assert first_elig["is_eligible"] is True
        assert check(first_elig["explanation"])
        assert check(" ".join(first_elig["matched_criteria"]))

        r_inelig = await client.get(f"/api/v1/eligibility/ineligible?page=1&page_size=5&lang={lang}")
        assert r_inelig.status_code == 200
        j_inelig = r_inelig.json()
        assert j_inelig["ineligible_count"] > 0
        first_inelig = j_inelig["schemes"][0]
        assert first_inelig["is_eligible"] is False
        assert first_inelig["eligibility_percentage"] == 0.0
        assert check(first_inelig["explanation"])
        reasons = " ".join(
            f["reason"] if isinstance(f, dict) else str(f)
            for f in first_inelig["failed_criteria"]
        )
        assert check(reasons)


@pytest.mark.asyncio
async def test_recommendations_endpoint_localized(client: AsyncClient):
    r_en = await client.get("/api/v1/recommendations?top_k=5&lang=en")
    r_te = await client.get("/api/v1/recommendations?top_k=5&lang=te")
    r_hi = await client.get("/api/v1/recommendations?top_k=5&lang=hi")
    assert r_en.status_code == r_te.status_code == r_hi.status_code == 200

    recs_en = r_en.json()["recommendations"]
    recs_te = r_te.json()["recommendations"]
    recs_hi = r_hi.json()["recommendations"]

    assert len(recs_en) == len(recs_te) == len(recs_hi) == 5
    # Same exact scheme IDs and scores across all languages!
    assert [x["scheme"]["id"] for x in recs_en] == [x["scheme"]["id"] for x in recs_te] == [x["scheme"]["id"] for x in recs_hi]
    assert [x["score"] for x in recs_en] == [x["score"] for x in recs_te] == [x["score"] for x in recs_hi]

    assert has_te(recs_te[0]["scheme"]["scheme_name"])
    assert has_te(" ".join(recs_te[0]["reasons"]))
    assert has_hi(recs_hi[0]["scheme"]["scheme_name"])
    assert has_hi(" ".join(recs_hi[0]["reasons"]))


@pytest.mark.asyncio
async def test_search_endpoint_localized(client: AsyncClient):
    r_te = await client.get("/api/v1/search?q=farmer&page=1&page_size=3&lang=te")
    r_hi = await client.get("/api/v1/search?q=farmer&page=1&page_size=3&lang=hi")
    assert r_te.status_code == r_hi.status_code == 200
    assert has_te(" ".join(r_te.json()["suggestions"]))
    assert has_hi(" ".join(r_hi.json()["suggestions"]))
    if r_te.json()["results"]:
        assert has_te(r_te.json()["results"][0]["scheme_name"])
    if r_hi.json()["results"]:
        assert has_hi(r_hi.json()["results"][0]["scheme_name"])


@pytest.mark.asyncio
async def test_chatbot_endpoint_multilingual_and_stable(client: AsyncClient):
    # 1. Telugu UI + Telugu query -> Telugu answer
    c_te = await client.post("/api/v1/chatbot", json={
        "message": "నాకు ఏ పథకాలకు అర్హత ఉంది?",
        "language": "te",
    })
    assert c_te.status_code == 200
    j_te = c_te.json()
    assert j_te["language"] == "te"
    assert has_te(j_te["answer"])

    # 2. Telugu UI + English-script question -> stays in Telugu!
    c_te_en = await client.post("/api/v1/chatbot", json={
        "message": "What schemes am I eligible for?",
        "language": "te",
    })
    assert c_te_en.status_code == 200
    j_te_en = c_te_en.json()
    assert j_te_en["language"] == "te"
    assert has_te(j_te_en["answer"])

    # 3. Hindi UI + Hindi query -> Hindi answer
    c_hi = await client.post("/api/v1/chatbot", json={
        "message": "मैं किन योजनाओं के लिए पात्र हूँ?",
        "language": "hi",
    })
    assert c_hi.status_code == 200
    j_hi = c_hi.json()
    assert j_hi["language"] == "hi"
    assert has_hi(j_hi["answer"])

    # 4. Hindi UI + English-script question -> stays in Hindi!
    c_hi_en = await client.post("/api/v1/chatbot", json={
        "message": "What schemes am I eligible for?",
        "language": "hi",
    })
    assert c_hi_en.status_code == 200
    j_hi_en = c_hi_en.json()
    assert j_hi_en["language"] == "hi"
    assert has_hi(j_hi_en["answer"])
