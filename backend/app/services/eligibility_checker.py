"""
Eligibility Checker Service.

Checks user eligibility for a specific scheme or ALL schemes.
Returns: Eligible / Not Eligible (binary for dashboard)
with matched/failed criteria, missing documents, confidence, and explanations.
"""

import re
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from loguru import logger

from app.models.user import User, UserDocument
from app.models.scheme import Scheme
from app.services.eligibility_rules import (
    check_hard_eligibility,
    calculate_eligibility_percentage,
    normalize_state,
    normalize_category,
)
from app.services.i18n import (
    normalize_lang,
    get_scheme_field,
    translate_document,
    t_msg,
)


class EligibilityChecker:
    """Checks user eligibility for government schemes using NLP rule extraction."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def check_all_schemes(
        self,
        user: User,
        page: int = 1,
        page_size: int = 50,
        search: Optional[str] = None,
        category: Optional[str] = None,
        state_filter: Optional[str] = None,
        eligibility_filter: Optional[str] = None,  # "eligible" | "ineligible" | None
        lang: str = "en",
    ) -> dict:
        """
        Evaluate the user against ALL active schemes.
        Returns paginated results classified as ELIGIBLE or NOT ELIGIBLE (binary).
        """
        lang = normalize_lang(lang)
        # Build base query
        query = select(Scheme).where(Scheme.is_active == True)
        count_query = select(func.count(Scheme.id)).where(Scheme.is_active == True)

        if search:
            pattern = f"%{search}%"
            search_cond = or_(
                Scheme.scheme_name.ilike(pattern),
                Scheme.details.ilike(pattern),
                Scheme.scheme_category.ilike(pattern),
            )
            query = query.where(search_cond)
            count_query = count_query.where(search_cond)

        if category:
            cat_cond = Scheme.scheme_category.ilike(f"%{category}%")
            query = query.where(cat_cond)
            count_query = count_query.where(cat_cond)

        if state_filter:
            state_cond = or_(
                Scheme.level == "Central",
                Scheme.target_state.ilike(f"%{state_filter}%"),
                Scheme.eligibility.ilike(f"%{state_filter}%"),
                Scheme.details.ilike(f"%{state_filter}%"),
            )
            query = query.where(state_cond)
            count_query = count_query.where(state_cond)

        # Get user documents once
        doc_result = await self.db.execute(
            select(UserDocument).where(UserDocument.user_id == user.id)
        )
        user_docs = [d.document_type.lower() for d in doc_result.scalars().all()]

        # If filtering by eligibility, we need to evaluate all schemes first
        if eligibility_filter:
            # Fetch all matching schemes (no pagination yet)
            all_result = await self.db.execute(query.order_by(Scheme.scheme_name))
            all_schemes = list(all_result.scalars().all())

            eligible_schemes = []
            ineligible_schemes = []

            for scheme in all_schemes:
                result = self._evaluate_scheme(user, scheme, user_docs, lang=lang)
                if result["is_eligible"]:
                    eligible_schemes.append(result)
                else:
                    ineligible_schemes.append(result)

            # Sort eligible by confidence desc, ineligible by name
            eligible_schemes.sort(key=lambda x: x["confidence"], reverse=True)

            if eligibility_filter == "eligible":
                filtered = eligible_schemes
            else:
                filtered = ineligible_schemes

            total = len(filtered)
            paginated = filtered[(page - 1) * page_size : page * page_size]

            return {
                "schemes": paginated,
                "total": total,
                "page": page,
                "page_size": page_size,
                "eligible_count": len(eligible_schemes),
                "ineligible_count": len(ineligible_schemes),
            }

        # No eligibility filter — evaluate paginated schemes
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        query = query.order_by(Scheme.scheme_name).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        schemes = list(result.scalars().all())

        evaluated = []
        eligible_count = 0
        ineligible_count = 0

        for scheme in schemes:
            eval_result = self._evaluate_scheme(user, scheme, user_docs, lang=lang)
            evaluated.append(eval_result)
            if eval_result["is_eligible"]:
                eligible_count += 1
            else:
                ineligible_count += 1

        # Get global counts (all schemes)
        all_result = await self.db.execute(
            select(Scheme).where(Scheme.is_active == True).order_by(Scheme.id)
        )
        all_schemes = list(all_result.scalars().all())
        total_eligible = 0
        total_ineligible = 0
        for s in all_schemes:
            r = self._evaluate_scheme(user, s, user_docs)
            if r["is_eligible"]:
                total_eligible += 1
            else:
                total_ineligible += 1

        return {
            "schemes": evaluated,
            "total": total,
            "page": page,
            "page_size": page_size,
            "eligible_count": total_eligible,
            "ineligible_count": total_ineligible,
        }

    def _evaluate_scheme(self, user: User, scheme: Scheme, user_docs: list[str], lang: str = "en") -> dict:
        """Evaluate a single scheme for a user. Returns binary eligible/not_eligible respecting hard constraints."""
        lang = normalize_lang(lang)
        missing_docs = self._check_documents(scheme, user_docs, lang=lang)
        passes_hard, hard_failed = check_hard_eligibility(user, scheme, lang=lang)

        scheme_name_loc = get_scheme_field(scheme.slug, "scheme_name", scheme.scheme_name, lang) or scheme.scheme_name
        docs_loc = get_scheme_field(scheme.slug, "documents_required", scheme.documents_required, lang) or ""
        benefits_loc = get_scheme_field(scheme.slug, "benefits", scheme.benefits, lang) or ""

        if not passes_hard:
            is_eligible = False
            status = "not_eligible"
            confidence = 0.95
            score = 0.0
            eligibility_percentage = 0.0
            matched_criteria = []
            failed_criteria = hard_failed
            reasons = [f["reason"] if isinstance(f, dict) else str(f) for f in hard_failed]
            explanation = t_msg("not_eligible_scheme", lang, reason=reasons[0])
        else:
            is_eligible, eligibility_percentage, score, matched_criteria = calculate_eligibility_percentage(
                user, scheme, True, [], lang=lang
            )
            status = "eligible"
            confidence = 0.85
            failed_criteria = []
            explanation = t_msg(
                "eligible_named",
                lang,
                name=scheme_name_loc,
                criteria=", ".join(matched_criteria[:2]),
            )

        return {
            "scheme_id": scheme.id,
            "scheme_name": scheme_name_loc,
            "slug": scheme.slug,
            "level": scheme.level,
            "scheme_category": scheme.scheme_category,
            "eligible": is_eligible,
            "is_eligible": is_eligible,
            "eligibility_percentage": eligibility_percentage,
            "status": status,
            "confidence": round(confidence, 4),
            "score": round(score, 4),
            "matched_criteria": matched_criteria,
            "failed_criteria": failed_criteria,
            "missing_info": [],
            "missing_documents": missing_docs,
            "documents_required": docs_loc[:500],
            "benefits": benefits_loc[:500],
            "explanation": explanation,
            "application_link": scheme.application_link or scheme.official_website,
        }

    async def check_eligibility(self, user: User, scheme_id: int, lang: str = "en") -> dict:
        """
        Check if a user is eligible for a specific scheme.
        Guarantees hard eligibility gates and score invariant.
        """
        lang = normalize_lang(lang)
        result = await self.db.execute(select(Scheme).where(Scheme.id == scheme_id))
        scheme = result.scalar_one_or_none()
        if not scheme:
            raise ValueError("Scheme not found")

        doc_result = await self.db.execute(
            select(UserDocument).where(UserDocument.user_id == user.id)
        )
        user_docs = [d.document_type.lower() for d in doc_result.scalars().all()]

        passes_hard, hard_failed = check_hard_eligibility(user, scheme, lang=lang)
        missing_docs = self._check_documents(scheme, user_docs, lang=lang)
        scheme_name_loc = get_scheme_field(scheme.slug, "scheme_name", scheme.scheme_name, lang) or scheme.scheme_name

        if not passes_hard:
            is_eligible = False
            status = "not_eligible"
            score = 0.0
            eligibility_percentage = 0.0
            confidence = 0.95
            matched = []
            failed = hard_failed
            suggestions = [f["reason"] if isinstance(f, dict) else str(f) for f in hard_failed]
            explanation = t_msg("not_eligible_named", lang, name=scheme_name_loc, reason=suggestions[0])
        else:
            is_eligible, eligibility_percentage, score, matched = calculate_eligibility_percentage(
                user, scheme, True, [], lang=lang
            )
            confidence = 0.85
            failed = []
            status = "partially_eligible" if missing_docs else "eligible"
            suggestions = [t_msg("upload_docs_suggestion", lang)] if missing_docs else []
            explanation = self._build_explanation(status, matched, [], missing_docs, lang=lang)

        logger.info(f"Eligibility check: user={user.id}, scheme={scheme_id}, eligible={is_eligible}, status={status}, pct={eligibility_percentage}")

        return {
            "scheme_id": scheme.id,
            "scheme_name": scheme_name_loc,
            "status": status,
            "eligible": is_eligible,
            "is_eligible": is_eligible,
            "eligibility_percentage": eligibility_percentage,
            "score": round(score, 4),
            "confidence": round(confidence, 4),
            "matched_criteria": matched,
            "failed_criteria": failed,
            "missing_documents": missing_docs,
            "suggestions": suggestions,
            "explanation": explanation,
        }

    async def check_scheme_for_chatbot(self, user: User, scheme_name: str, lang: str = "en") -> dict:
        """Check eligibility for a scheme by name (for chatbot use)."""
        lang = normalize_lang(lang)
        pattern = f"%{scheme_name}%"
        result = await self.db.execute(
            select(Scheme).where(
                Scheme.is_active == True,
                Scheme.scheme_name.ilike(pattern),
            ).limit(1)
        )
        scheme = result.scalar_one_or_none()
        if not scheme:
            return {"found": False, "message": t_msg("scheme_not_found_db", lang, name=scheme_name)}

        doc_result = await self.db.execute(
            select(UserDocument).where(UserDocument.user_id == user.id)
        )
        user_docs = [d.document_type.lower() for d in doc_result.scalars().all()]

        eval_result = self._evaluate_scheme(user, scheme, user_docs, lang=lang)
        eval_result["found"] = True
        return eval_result

    async def get_eligible_schemes_for_chatbot(self, user: User, limit: int = 10, lang: str = "en") -> list[dict]:
        """Get eligible schemes for a user (for chatbot use)."""
        lang = normalize_lang(lang)
        doc_result = await self.db.execute(
            select(UserDocument).where(UserDocument.user_id == user.id)
        )
        user_docs = [d.document_type.lower() for d in doc_result.scalars().all()]

        result = await self.db.execute(
            select(Scheme).where(Scheme.is_active == True).order_by(Scheme.view_count.desc()).limit(200)
        )
        schemes = list(result.scalars().all())

        eligible = []
        for scheme in schemes:
            eval_result = self._evaluate_scheme(user, scheme, user_docs, lang=lang)
            if eval_result["is_eligible"]:
                eligible.append(eval_result)
            if len(eligible) >= limit:
                break

        eligible.sort(key=lambda x: x["confidence"], reverse=True)
        return eligible

    def _extract_conditions(self, text: str) -> list[dict]:
        """Extract individual eligibility conditions from free text."""
        conditions = []

        # Split by common separators
        separators = [
            r'\.\s+(?=[A-Z])',  # Period followed by capital letter
            r'\n',
            r'(?:;)',
            r'(?:\d+[\.\)]\s)',  # Numbered lists
        ]

        parts = re.split('|'.join(separators), text)
        parts = [p.strip() for p in parts if p.strip() and len(p.strip()) > 10]

        for part in parts:
            condition = {"raw": part, "type": "unknown"}

            # Classify condition type
            part_lower = part.lower()

            if any(kw in part_lower for kw in ["age", "years old", "year of age"]):
                condition["type"] = "age"
                age_match = re.search(r'(\d+)\s*(?:to|-)\s*(\d+)\s*(?:years|yrs)', part_lower)
                if age_match:
                    condition["min_age"] = int(age_match.group(1))
                    condition["max_age"] = int(age_match.group(2))
                else:
                    age_match = re.search(r'(?:at least|minimum|above|more than)\s*(\d+)', part_lower)
                    if age_match:
                        condition["min_age"] = int(age_match.group(1))
                    age_match = re.search(r'(?:not exceed|maximum|below|less than|under)\s*(\d+)', part_lower)
                    if age_match:
                        condition["max_age"] = int(age_match.group(1))

            elif any(kw in part_lower for kw in ["income", "earning", "bpl", "poverty"]):
                condition["type"] = "income"
                income_match = re.search(r'(?:₹|rs\.?|inr)\s*([\d,]+)', part_lower)
                if income_match:
                    condition["income_limit"] = float(income_match.group(1).replace(",", ""))

            elif any(kw in part_lower for kw in ["resident", "domicile", "living in", "residing"]):
                condition["type"] = "location"

            elif any(kw in part_lower for kw in ["scheduled caste", "scheduled tribe", "obc", "sc/st", "backward"]):
                condition["type"] = "category"

            elif any(kw in part_lower for kw in ["female", "woman", "women", "girl", "male", "boy"]):
                condition["type"] = "gender"

            elif any(kw in part_lower for kw in ["farmer", "agriculture", "kisan"]):
                condition["type"] = "occupation_farmer"

            elif any(kw in part_lower for kw in ["student", "studying", "enrolled"]):
                condition["type"] = "occupation_student"

            elif any(kw in part_lower for kw in ["disability", "disabled", "handicap", "pwd"]):
                condition["type"] = "disability"

            elif any(kw in part_lower for kw in ["widow"]):
                condition["type"] = "widow"

            elif any(kw in part_lower for kw in ["senior citizen", "old age", "elderly"]):
                condition["type"] = "senior_citizen"

            elif any(kw in part_lower for kw in ["registered", "member", "enrolled"]):
                condition["type"] = "registration"

            conditions.append(condition)

        return conditions

    def _check_condition(self, user: User, condition: dict) -> dict:
        """Check a single condition against user profile."""
        cond_type = condition["type"]
        raw = condition["raw"]

        if cond_type == "age":
            if user.age is None:
                return {"status": "unknown", "description": raw}
            min_age = condition.get("min_age")
            max_age = condition.get("max_age")
            if min_age and user.age < min_age:
                return {
                    "status": "failed",
                    "description": f"Age requirement: {raw} (Your age: {user.age})",
                    "suggestion": f"Minimum age requirement is {min_age} years",
                }
            if max_age and user.age > max_age:
                return {
                    "status": "failed",
                    "description": f"Age requirement: {raw} (Your age: {user.age})",
                    "suggestion": f"Maximum age requirement is {max_age} years",
                }
            return {"status": "matched", "description": f"Age requirement met: {raw}"}

        elif cond_type == "income":
            income = user.annual_family_income or (user.income or 0) * 12
            if income == 0:
                return {"status": "unknown", "description": raw}
            limit = condition.get("income_limit")
            if limit and income > limit:
                return {
                    "status": "failed",
                    "description": f"Income limit: {raw} (Your income: ₹{income:,.0f})",
                    "suggestion": f"Annual income should not exceed ₹{limit:,.0f}",
                }
            return {"status": "matched", "description": f"Income requirement met: {raw}"}

        elif cond_type == "location":
            if not user.state:
                return {"status": "unknown", "description": raw}
            raw_lower = raw.lower()
            state_lower = user.state.lower()
            if state_lower in raw_lower or any(
                variant in raw_lower for variant in [state_lower, state_lower.replace(" ", "")]
            ):
                return {"status": "matched", "description": f"Location requirement met: {raw}"}
            # Don't fail for location — scheme text might mention state differently
            return {"status": "unknown", "description": raw}

        elif cond_type == "gender":
            if not user.gender:
                return {"status": "unknown", "description": raw}
            raw_lower = raw.lower()
            if "female" in raw_lower or "women" in raw_lower or "woman" in raw_lower:
                if user.gender.lower() in ("female", "woman"):
                    return {"status": "matched", "description": f"Gender requirement met: {raw}"}
                else:
                    return {
                        "status": "failed",
                        "description": f"Gender: {raw}",
                        "suggestion": "This scheme is for women only",
                    }
            return {"status": "unknown", "description": raw}

        elif cond_type == "category":
            if not user.category:
                return {"status": "unknown", "description": raw}
            raw_lower = raw.lower()
            cat_lower = user.category.lower()
            if cat_lower in raw_lower or any(
                kw in raw_lower for kw in [cat_lower, cat_lower.replace("/", "")]
            ):
                return {"status": "matched", "description": f"Category requirement met: {raw}"}
            return {
                "status": "failed",
                "description": f"Category: {raw} (Your category: {user.category})",
                "suggestion": f"This scheme requires specific social category",
            }

        elif cond_type == "occupation_farmer":
            if user.is_farmer:
                return {"status": "matched", "description": f"Farmer status verified: {raw}"}
            return {
                "status": "failed",
                "description": f"Farmer requirement: {raw}",
                "suggestion": "This scheme is for farmers",
            }

        elif cond_type == "occupation_student":
            if user.is_student:
                return {"status": "matched", "description": f"Student status verified: {raw}"}
            return {
                "status": "failed",
                "description": f"Student requirement: {raw}",
                "suggestion": "This scheme is for students",
            }

        elif cond_type == "disability":
            if user.is_disabled:
                return {"status": "matched", "description": f"Disability status verified: {raw}"}
            return {
                "status": "failed",
                "description": f"Disability requirement: {raw}",
                "suggestion": "This scheme requires disability certification",
            }

        elif cond_type == "widow":
            if user.is_widow:
                return {"status": "matched", "description": f"Widow status verified: {raw}"}
            return {
                "status": "failed",
                "description": f"Widow requirement: {raw}",
                "suggestion": "This scheme is for widows",
            }

        elif cond_type == "senior_citizen":
            if user.is_senior_citizen or (user.age and user.age >= 60):
                return {"status": "matched", "description": f"Senior citizen status verified: {raw}"}
            return {
                "status": "failed",
                "description": f"Senior citizen requirement: {raw}",
                "suggestion": "This scheme is for senior citizens (60+ years)",
            }

        # Default: unknown condition
        return {"status": "unknown", "description": raw}

    def _check_documents(self, scheme: Scheme, user_docs: list[str], lang: str = "en") -> list[str]:
        """Check which required documents the user is missing."""
        missing = []
        docs_text = (scheme.documents_required or "").lower()
        if not docs_text:
            return missing

        # Common document types to check
        doc_checks = {
            "aadhaar": ["aadhaar", "aadhar", "aadhaar card"],
            "pan": ["pan card", "pan"],
            "income_certificate": ["income certificate", "income proof"],
            "caste_certificate": ["caste certificate", "category certificate"],
            "residence_certificate": ["residence certificate", "residential certificate", "domicile"],
            "bank_passbook": ["bank passbook", "bank account", "bank details"],
            "passport_photo": ["passport-size photograph", "passport size photo", "photograph"],
            "ration_card": ["ration card"],
            "birth_certificate": ["birth certificate", "date of birth"],
            "disability_certificate": ["disability certificate"],
            "voter_id": ["voter id", "electoral identity card"],
        }

        for doc_type, keywords in doc_checks.items():
            if any(kw in docs_text for kw in keywords):
                if doc_type not in user_docs:
                    missing.append(translate_document(doc_type, lang))

        return missing

    def _build_explanation(
        self,
        status: str,
        matched: list[str],
        failed: list[str],
        missing_docs: list[str],
        lang: str = "en",
    ) -> str:
        """Build a human-readable explanation of the eligibility check."""
        parts = []

        if status == "eligible":
            parts.append(t_msg("explain_eligible", lang))
        elif status == "partially_eligible":
            parts.append(t_msg("explain_partial", lang))
        else:
            parts.append(t_msg("explain_not_eligible", lang))

        if matched:
            parts.append(t_msg("explain_matched_hdr", lang, count=len(matched)))
            for m in matched[:5]:
                parts.append(f"  • {m}")

        if failed:
            parts.append(t_msg("explain_failed_hdr", lang, count=len(failed)))
            for f in failed[:5]:
                reason = f.get("reason", str(f)) if isinstance(f, dict) else str(f)
                parts.append(f"  • {reason}")

        if missing_docs:
            parts.append(t_msg("explain_docs_hdr", lang, count=len(missing_docs)))
            for d in missing_docs:
                parts.append(f"  • {d}")

        return "\n".join(parts)

    def _build_result(
        self,
        scheme: Scheme,
        status: str,
        score: float,
        confidence: float,
        matched: list[str],
        failed: list[any],
        missing_docs: list[str],
        suggestions: list[str],
        explanation: str,
    ) -> dict:
        is_e = status in ("eligible", "partially_eligible") and len(failed) == 0
        pct = round(score * 100.0) if is_e else 0.0
        return {
            "scheme_id": scheme.id,
            "scheme_name": scheme.scheme_name,
            "status": status,
            "eligible": is_e,
            "is_eligible": is_e,
            "eligibility_percentage": pct,
            "score": round(score if is_e else 0.0, 4),
            "confidence": round(confidence, 4),
            "matched_criteria": matched,
            "failed_criteria": failed,
            "missing_documents": missing_docs,
            "suggestions": suggestions,
            "explanation": explanation,
        }
