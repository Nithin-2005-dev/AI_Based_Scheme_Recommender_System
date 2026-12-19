"""
Authoritative Eligibility & Normalization Rules.
Single Source of Truth for GovScheme AI:
- Normalizes states, categories, and applicant profiles
- Enforces strict hard-eligibility gates
- Guarantees invariant: Ineligible user -> eligibility_percentage = 0, eligible = False
- Provides language detection for multilingual queries
"""

import re
from typing import Optional, Tuple, List, Dict, Any
from app.models.user import User
from app.models.scheme import Scheme
from app.services.i18n import (
    normalize_lang,
    translate_state,
    translate_social_category,
    translate_gender,
    t_msg,
    format_indian_number,
)


# ===== State Aliases & Normalization Map =====
STATE_ALIASES: Dict[str, str] = {
    # Andhra Pradesh
    "andhra pradesh": "Andhra Pradesh",
    "andhra": "Andhra Pradesh",
    "ap": "Andhra Pradesh",
    # Telangana
    "telangana": "Telangana",
    "ts": "Telangana",
    "tg": "Telangana",
    # Tamil Nadu
    "tamil nadu": "Tamil Nadu",
    "tamilnadu": "Tamil Nadu",
    "tn": "Tamil Nadu",
    # Karnataka
    "karnataka": "Karnataka",
    "ka": "Karnataka",
    # Kerala
    "kerala": "Kerala",
    "kl": "Kerala",
    # Maharashtra
    "maharashtra": "Maharashtra",
    "mh": "Maharashtra",
    # Gujarat
    "gujarat": "Gujarat",
    "gj": "Gujarat",
    # Rajasthan
    "rajasthan": "Rajasthan",
    "rj": "Rajasthan",
    # Uttar Pradesh
    "uttar pradesh": "Uttar Pradesh",
    "up": "Uttar Pradesh",
    # Madhya Pradesh
    "madhya pradesh": "Madhya Pradesh",
    "mp": "Madhya Pradesh",
    # West Bengal
    "west bengal": "West Bengal",
    "wb": "West Bengal",
    # Bihar
    "bihar": "Bihar",
    "br": "Bihar",
    # Odisha
    "odisha": "Odisha",
    "orissa": "Odisha",
    "od": "Odisha",
    "or": "Odisha",
    # Punjab
    "punjab": "Punjab",
    "pb": "Punjab",
    # Haryana
    "haryana": "Haryana",
    "hr": "Haryana",
    # Chhattisgarh
    "chhattisgarh": "Chhattisgarh",
    "chattisgarh": "Chhattisgarh",
    "cg": "Chhattisgarh",
    "ct": "Chhattisgarh",
    # Jharkhand
    "jharkhand": "Jharkhand",
    "jh": "Jharkhand",
    # Assam
    "assam": "Assam",
    "as": "Assam",
    # Goa
    "goa": "Goa",
    "ga": "Goa",
    # Himachal Pradesh
    "himachal pradesh": "Himachal Pradesh",
    "hp": "Himachal Pradesh",
    # Uttarakhand
    "uttarakhand": "Uttarakhand",
    "uttaranchal": "Uttarakhand",
    "uk": "Uttarakhand",
    "ua": "Uttarakhand",
    # Jammu and Kashmir
    "jammu and kashmir": "Jammu and Kashmir",
    "j&k": "Jammu and Kashmir",
    "jk": "Jammu and Kashmir",
    # Delhi
    "delhi": "Delhi",
    "new delhi": "Delhi",
    "dl": "Delhi",
    # Puducherry
    "puducherry": "Puducherry",
    "pondicherry": "Puducherry",
    "py": "Puducherry",
    # Ladakh
    "ladakh": "Ladakh",
    # Chandigarh
    "chandigarh": "Chandigarh",
    # Other states & UTs
    "tripura": "Tripura",
    "manipur": "Manipur",
    "meghalaya": "Meghalaya",
    "mizoram": "Mizoram",
    "nagaland": "Nagaland",
    "sikkim": "Sikkim",
    "arunachal pradesh": "Arunachal Pradesh",
    "andaman and nicobar": "Andaman and Nicobar",
    "dadra and nagar haveli": "Dadra and Nagar Haveli",
    "daman and diu": "Daman and Diu",
    "lakshadweep": "Lakshadweep",
}

# ===== Category Normalization Map =====
CATEGORY_ALIASES: Dict[str, str] = {
    "sc": "SC",
    "scheduled caste": "SC",
    "scheduled castes": "SC",
    "dalit": "SC",
    "st": "ST",
    "scheduled tribe": "ST",
    "scheduled tribes": "ST",
    "tribal": "ST",
    "adivasi": "ST",
    "sc/st": "SC/ST",
    "sc and st": "SC/ST",
    "obc": "OBC",
    "other backward class": "OBC",
    "other backward classes": "OBC",
    "backward class": "OBC",
    "bc": "OBC",
    "ews": "EWS",
    "economically weaker section": "EWS",
    "economically weaker sections": "EWS",
    "general": "General",
    "oc": "General",
    "open": "General",
    "open category": "General",
    "unreserved": "General",
    "ur": "General",
    "general/oc": "General",
    "minority": "Minority",
}


def normalize_state(state: Optional[str]) -> Optional[str]:
    """Normalize any Indian state name or abbreviation into its canonical title."""
    if not state:
        return None
    cleaned = state.strip().lower()
    cleaned = re.sub(r'^(state of|govt of|government of)\s+', '', cleaned)
    cleaned = re.sub(r'\s+(state|pradesh)$', lambda m: ' pradesh' if m.group(1) == 'pradesh' else '', cleaned).strip()
    # Check direct dictionary match
    if cleaned in STATE_ALIASES:
        return STATE_ALIASES[cleaned]
    # Check multi-word state names
    for key, val in sorted(STATE_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if re.search(r'\b' + re.escape(key) + r'\b', cleaned):
            return val
    return state.strip().title()


def normalize_category(category: Optional[str]) -> Optional[str]:
    """Normalize social category to canonical code (SC, ST, SC/ST, OBC, EWS, General, Minority)."""
    if not category:
        return None
    cleaned = category.strip().lower()
    if cleaned in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[cleaned]
    for key, val in sorted(CATEGORY_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if key in cleaned:
            return val
    return category.strip()


def extract_scheme_state(scheme: Scheme) -> Optional[str]:
    """Extract canonical state restriction for a scheme."""
    if scheme.level == "Central":
        return None  # Central schemes are nationwide
    if scheme.target_state:
        norm = normalize_state(scheme.target_state)
        if norm:
            return norm
    text = f"{scheme.scheme_name} {scheme.details or ''} {scheme.eligibility or ''}".lower()
    for key, val in sorted(STATE_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if len(key) > 2 and re.search(r'\b' + re.escape(key) + r'\b', text):
            return val
    return None


def extract_scheme_category_restriction(scheme: Scheme) -> Optional[str]:
    """
    Extract whether a scheme is strictly restricted to a social category.
    Returns: 'SC', 'ST', 'SC/ST', 'OBC', 'Minority', 'General', or None (open).
    """
    if scheme.target_category:
        norm = normalize_category(scheme.target_category)
        if norm in ("SC", "ST", "SC/ST", "OBC", "Minority"):
            return norm

    text = f"{scheme.scheme_name} {scheme.details or ''} {scheme.eligibility or ''}".lower()

    # Check for strict SC/ST restriction
    if re.search(r'\b(sc/st|sc and st|scheduled castes? (and|or) scheduled tribes?)\b', text):
        return "SC/ST"
    # Check for SC-only restriction
    if re.search(r'\b(only sc|sc only|scheduled castes? only|belong to scheduled caste|for sc students?|for sc candidates?)\b', text):
        return "SC"
    # Check for ST-only restriction
    if re.search(r'\b(only st|st only|scheduled tribes? only|belong to scheduled tribe|for st students?|for st candidates?|tribal community only)\b', text):
        return "ST"
    # Check general SC mention if prominent
    if re.search(r'\bscheduled caste\b', text) and not re.search(r'\bscheduled tribe\b', text):
        return "SC"
    if re.search(r'\bscheduled tribe\b', text) and not re.search(r'\bscheduled caste\b', text):
        return "ST"
    if re.search(r'\b(obc only|other backward classes? only)\b', text):
        return "OBC"

    return None


def check_hard_eligibility(user: User, scheme: Scheme, lang: str = "en") -> Tuple[bool, List[Dict[str, str]]]:
    """
    Evaluate strict hard eligibility gates.
    Returns:
        (passes_hard_gates, failed_criteria)
        failed_criteria is a list of {"criterion": str, "reason": str}.
    """
    lang = normalize_lang(lang)
    failed: List[Dict[str, str]] = []

    # ----------------------------------------------------
    # Gate 1: Caste / Category
    # ----------------------------------------------------
    scheme_cat = extract_scheme_category_restriction(scheme)
    if scheme_cat:
        user_cat = normalize_category(user.category)
        disp_scheme_cat = translate_social_category(scheme_cat, lang)
        disp_user_cat = translate_social_category(user_cat, lang)
        if not user_cat:
            # Profile category missing while scheme is strictly restricted
            failed.append({
                "criterion": "category",
                "reason": t_msg("cat_not_set", lang, scheme_cat=disp_scheme_cat),
            })
        elif scheme_cat == "SC":
            if user_cat != "SC":
                failed.append({
                    "criterion": "category",
                    "reason": t_msg("cat_restricted", lang, scheme_cat=disp_scheme_cat, user_cat=disp_user_cat),
                })
        elif scheme_cat == "ST":
            if user_cat != "ST":
                failed.append({
                    "criterion": "category",
                    "reason": t_msg("cat_restricted", lang, scheme_cat=disp_scheme_cat, user_cat=disp_user_cat),
                })
        elif scheme_cat == "SC/ST":
            if user_cat not in ("SC", "ST", "SC/ST"):
                failed.append({
                    "criterion": "category",
                    "reason": t_msg("cat_restricted", lang, scheme_cat=disp_scheme_cat, user_cat=disp_user_cat),
                })
        elif scheme_cat == "OBC":
            if user_cat != "OBC":
                failed.append({
                    "criterion": "category",
                    "reason": t_msg("cat_restricted", lang, scheme_cat=disp_scheme_cat, user_cat=disp_user_cat),
                })
        elif scheme_cat == "Minority":
            if not user.minority_status and user_cat != "Minority":
                failed.append({
                    "criterion": "category",
                    "reason": t_msg("minority_only", lang),
                })

    # ----------------------------------------------------
    # Gate 2: State Restriction
    # ----------------------------------------------------
    if scheme.level == "State":
        scheme_state = extract_scheme_state(scheme)
        if scheme_state:
            user_state = normalize_state(user.state)
            disp_scheme_state = translate_state(scheme_state, lang)
            disp_user_state = translate_state(user_state, lang)
            if not user_state:
                failed.append({
                    "criterion": "state",
                    "reason": t_msg("state_not_set", lang, scheme_state=disp_scheme_state),
                })
            elif user_state != scheme_state:
                failed.append({
                    "criterion": "state",
                    "reason": t_msg("state_restricted", lang, scheme_state=disp_scheme_state, user_state=disp_user_state),
                })

    # ----------------------------------------------------
    # Gate 3: Gender Restrictions
    # ----------------------------------------------------
    user_gender = (user.gender or "").strip().lower()
    combined_text = f"{scheme.scheme_name} {scheme.details or ''} {scheme.eligibility or ''} {scheme.scheme_category or ''}".lower()

    is_female_scheme = (
        scheme.target_gender == "female" or
        re.search(r'\b(women only|girls? only|female only|mahila|pregnant|maternity|widow|widows)\b', combined_text) is not None
    )
    is_male_scheme = (
        scheme.target_gender == "male" or
        re.search(r'\b(men only|boys? only|male only)\b', combined_text) is not None
    )

    if is_female_scheme:
        if user_gender in ("male", "man", "boy"):
            failed.append({
                "criterion": "gender",
                "reason": t_msg("female_only", lang),
            })
    elif is_male_scheme:
        if user_gender in ("female", "woman", "girl"):
            failed.append({
                "criterion": "gender",
                "reason": t_msg("male_only", lang),
            })

    # ----------------------------------------------------
    # Gate 4: Age Bounds
    # ----------------------------------------------------
    if user.age is not None:
        if scheme.min_age and user.age < scheme.min_age:
            failed.append({
                "criterion": "age",
                "reason": t_msg("min_age", lang, min_age=scheme.min_age, user_age=user.age),
            })
        if scheme.max_age and user.age > scheme.max_age:
            failed.append({
                "criterion": "age",
                "reason": t_msg("max_age", lang, max_age=scheme.max_age, user_age=user.age),
            })

    # ----------------------------------------------------
    # Gate 5: Income Limits
    # ----------------------------------------------------
    user_income = user.annual_family_income or ((user.income or 0) * 12)
    if scheme.max_income and user_income and user_income > scheme.max_income:
        failed.append({
            "criterion": "income",
            "reason": t_msg(
                "income_exceeded",
                lang,
                max_income=format_indian_number(scheme.max_income),
                user_income=format_indian_number(user_income),
            ),
        })

    # ----------------------------------------------------
    # Gate 6: Mandatory Occupation / Status
    # ----------------------------------------------------
    if scheme.requires_farmer:
        user_occ = (user.occupation or "").lower()
        if not user.is_farmer and "farmer" not in user_occ and "kisan" not in user_occ and "agriculture" not in user_occ:
            failed.append({
                "criterion": "occupation",
                "reason": t_msg("farmer_required", lang),
            })

    if scheme.requires_student:
        if not user.is_student and (user.employment_status or "").lower() != "student":
            failed.append({
                "criterion": "student_status",
                "reason": t_msg("student_required", lang),
            })

    if scheme.requires_disability:
        if not user.is_disabled:
            failed.append({
                "criterion": "disability",
                "reason": t_msg("disability_required", lang),
            })

    if scheme.requires_widow:
        if not user.is_widow:
            failed.append({
                "criterion": "widow_status",
                "reason": t_msg("widow_required", lang),
            })

    if scheme.requires_senior_citizen:
        if not user.is_senior_citizen and (user.age is not None and user.age < 60):
            failed.append({
                "criterion": "senior_citizen",
                "reason": t_msg("senior_required", lang),
            })

    passes_hard = len(failed) == 0
    return passes_hard, failed


def calculate_eligibility_percentage(
    user: User,
    scheme: Scheme,
    passes_hard: bool,
    failed_criteria: List[Dict[str, str]],
    lang: str = "en",
) -> Tuple[bool, float, float, List[str]]:
    """
    Authoritative single pipeline for calculating eligibility percentage and status.
    INVARIANT:
      If hard eligibility condition fails:
          eligibility_percentage = 0
          eligible = False
          score = 0.0

    Returns:
        (is_eligible, eligibility_percentage, score, matched_criteria)
    """
    lang = normalize_lang(lang)
    if not passes_hard or len(failed_criteria) > 0:
        return False, 0.0, 0.0, []

    matched: List[str] = []

    # State condition
    if scheme.level == "Central":
        matched.append(t_msg("central_nationwide", lang))
    else:
        st = extract_scheme_state(scheme)
        if st and normalize_state(user.state) == st:
            matched.append(t_msg("state_met", lang, state=translate_state(st, lang)))

    # Category condition
    cat = extract_scheme_category_restriction(scheme)
    if cat:
        matched.append(t_msg("category_met", lang, category=translate_social_category(normalize_category(user.category), lang)))

    # Gender condition
    if scheme.target_gender in ("female", "male"):
        matched.append(t_msg("gender_met", lang, gender=translate_gender(user.gender, lang)))

    # Age condition
    if user.age is not None and (scheme.min_age or scheme.max_age):
        matched.append(t_msg("age_met", lang, age=user.age))

    # Status conditions
    if scheme.requires_farmer and user.is_farmer:
        matched.append(t_msg("farmer_verified", lang))
    if scheme.requires_student and user.is_student:
        matched.append(t_msg("student_verified", lang))
    if scheme.requires_disability and user.is_disabled:
        matched.append(t_msg("disability_verified", lang))
    if scheme.requires_senior_citizen and (user.is_senior_citizen or (user.age and user.age >= 60)):
        matched.append(t_msg("senior_verified", lang))

    if not matched:
        matched.append(t_msg("general_met", lang))

    # Profile completeness bonus (up to 15%)
    profile_fields = [
        user.age, user.income, user.state, user.category,
        user.gender, user.occupation, user.education,
    ]
    completeness = sum(1 for f in profile_fields if f is not None) / len(profile_fields)

    base_score = 0.70 + (completeness * 0.15) + (min(len(matched), 3) * 0.05)
    score = min(max(round(base_score, 4), 0.50), 1.0)
    percentage = round(score * 100.0)

    return True, percentage, score, matched


def detect_language(text: str) -> str:
    """
    Detect language of the text:
    - Telugu (script range \u0C00 - \u0C7F) -> 'te'
    - Hindi (Devanagari script range \u0900 - \u097F) -> 'hi'
    - Otherwise -> 'en'
    """
    if not text:
        return "en"

    # Count characters in specific unicode blocks
    te_chars = sum(1 for c in text if '\u0C00' <= c <= '\u0C7F')
    hi_chars = sum(1 for c in text if '\u0900' <= c <= '\u097F')

    if te_chars >= 2 or (te_chars > 0 and te_chars >= hi_chars):
        return "te"
    if hi_chars >= 2 or (hi_chars > 0 and hi_chars > te_chars):
        return "hi"

    # Transliterated Telugu keywords
    te_keywords = ["pathakalu", "arhata", "arhatalu", "prabhutva", "telugu", "naaku", "evaro"]
    if any(k in text.lower() for k in te_keywords):
        return "te"

    # Transliterated Hindi keywords (exclude generic "yojana" when English question words are present)
    hi_keywords = ["patrata", "sarkari", "kripya", "kaise", "batao"]
    if any(k in text.lower() for k in hi_keywords):
        return "hi"
    if "yojana" in text.lower() and not any(w in text.lower() for w in ["what", "how", "am i", "eligible", "tell me", "about", "scheme"]):
        return "hi"

    return "en"
