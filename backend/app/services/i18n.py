"""
Centralized Backend Localization (i18n) Module for GovScheme AI.
Supports English ('en'), Telugu ('te'), and Hindi ('hi').

Handles:
- Language normalization
- Localized state names, social categories, genders, documents
- Dynamic eligibility failure reasons, matched criteria, explanations, suggestions
- Recommendation engine reasons and condition messages
- Search suggestions and notification templates
- Pre-generated scheme field translations loaded from backend/data/scheme_translations_{lang}.json
"""

import json
from pathlib import Path
from typing import Optional, Any

SUPPORTED_LANGUAGES = ("en", "te", "hi")

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_SCHEME_TRANSLATIONS_CACHE: dict[str, dict[str, dict[str, str]]] = {}


def normalize_lang(lang: Optional[str]) -> str:
    """Normalize a language code or Accept-Language header to 'en', 'te', or 'hi'."""
    if not lang:
        return "en"
    primary = lang.strip().lower().split(",")[0].split("-")[0].split("_")[0]
    if primary in SUPPORTED_LANGUAGES:
        return primary
    return "en"


def load_scheme_translations(lang: str) -> dict[str, dict[str, str]]:
    """Load pre-generated scheme translations for the given language (cached in memory)."""
    lang = normalize_lang(lang)
    if lang == "en":
        return {}
    if lang not in _SCHEME_TRANSLATIONS_CACHE:
        path = DATA_DIR / f"scheme_translations_{lang}.json"
        if path.exists():
            try:
                _SCHEME_TRANSLATIONS_CACHE[lang] = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                _SCHEME_TRANSLATIONS_CACHE[lang] = {}
        else:
            _SCHEME_TRANSLATIONS_CACHE[lang] = {}
    return _SCHEME_TRANSLATIONS_CACHE[lang]


def get_scheme_field(slug: str, field: str, default_value: Optional[str], lang: str) -> Optional[str]:
    """Return localized scheme field if available, falling back to default_value."""
    lang = normalize_lang(lang)
    if lang == "en" or not default_value:
        return default_value
    store = load_scheme_translations(lang)
    entry = store.get(slug)
    if entry:
        translated = entry.get(field)
        if translated and translated.strip():
            return translated
    return default_value


# ===== State Names =====
STATE_TRANSLATIONS: dict[str, dict[str, str]] = {
    "Andhra Pradesh": {"en": "Andhra Pradesh", "te": "ఆంధ్ర ప్రదేశ్", "hi": "आंध्र प्रदेश"},
    "Arunachal Pradesh": {"en": "Arunachal Pradesh", "te": "అరుణాచల్ ప్రదేశ్", "hi": "अरुणाचल प्रदेश"},
    "Assam": {"en": "Assam", "te": "అస్సాం", "hi": "असम"},
    "Bihar": {"en": "Bihar", "te": "బీహార్", "hi": "बिहार"},
    "Chhattisgarh": {"en": "Chhattisgarh", "te": "ఛత్తీస్‌గఢ్", "hi": "छत्तीसगढ़"},
    "Goa": {"en": "Goa", "te": "గోవా", "hi": "गोवा"},
    "Gujarat": {"en": "Gujarat", "te": "గుజరాత్", "hi": "गुजरात"},
    "Haryana": {"en": "Haryana", "te": "హర్యానా", "hi": "हरियाणा"},
    "Himachal Pradesh": {"en": "Himachal Pradesh", "te": "హిమాచల్ ప్రదేశ్", "hi": "हिमाचल प्रदेश"},
    "Jharkhand": {"en": "Jharkhand", "te": "జార్ఖండ్", "hi": "झारखंड"},
    "Karnataka": {"en": "Karnataka", "te": "కర్ణాటక", "hi": "कर्नाटक"},
    "Kerala": {"en": "Kerala", "te": "కేరళ", "hi": "केरल"},
    "Madhya Pradesh": {"en": "Madhya Pradesh", "te": "మధ్యప్రదేశ్", "hi": "मध्य प्रदेश"},
    "Maharashtra": {"en": "Maharashtra", "te": "మహారాష్ట్ర", "hi": "महाराष्ट्र"},
    "Manipur": {"en": "Manipur", "te": "మణిపూర్", "hi": "मणिपुर"},
    "Meghalaya": {"en": "Meghalaya", "te": "మేఘాలయ", "hi": "मेघालय"},
    "Mizoram": {"en": "Mizoram", "te": "మిజోరం", "hi": "मिज़ोरम"},
    "Nagaland": {"en": "Nagaland", "te": "నాగాలాండ్", "hi": "नागालैंड"},
    "Odisha": {"en": "Odisha", "te": "ఒడిశా", "hi": "ओडिशा"},
    "Punjab": {"en": "Punjab", "te": "పంజాబ్", "hi": "पंजाब"},
    "Rajasthan": {"en": "Rajasthan", "te": "రాజస్థాన్", "hi": "राजस्थान"},
    "Sikkim": {"en": "Sikkim", "te": "సిక్కిం", "hi": "सिक्किम"},
    "Tamil Nadu": {"en": "Tamil Nadu", "te": "తమిళనాడు", "hi": "तमिलनाडु"},
    "Telangana": {"en": "Telangana", "te": "తెలంగాణ", "hi": "तेलंगाना"},
    "Tripura": {"en": "Tripura", "te": "త్రిపుర", "hi": "त्रिपुरा"},
    "Uttar Pradesh": {"en": "Uttar Pradesh", "te": "उत्तर ప్రదేశ్" if False else "ఉత్తర ప్రదేశ్", "hi": "उत्तर प्रदेश"},
    "Uttarakhand": {"en": "Uttarakhand", "te": "ఉత్తరాఖండ్", "hi": "उत्तराखंड"},
    "West Bengal": {"en": "West Bengal", "te": "పశ్చిమ బెంగాల్", "hi": "पश्चिम बंगाल"},
    "Delhi": {"en": "Delhi", "te": "ఢిల్లీ", "hi": "दिल्ली"},
    "Puducherry": {"en": "Puducherry", "te": "పుదుచ్చేరి", "hi": "पुदुच्चेरी"},
    "Chandigarh": {"en": "Chandigarh", "te": "చండీగఢ్", "hi": "चंडीगढ़"},
    "Jammu and Kashmir": {"en": "Jammu and Kashmir", "te": "జమ్మూ కాశ్మీర్", "hi": "जम्मू और कश्मीर"},
    "Ladakh": {"en": "Ladakh", "te": "లడఖ్", "hi": "लद्दाख"},
    "Andaman and Nicobar": {"en": "Andaman and Nicobar", "te": "అండమాన్ నికోబార్", "hi": "अंडमान और निकोबार"},
    "Dadra and Nagar Haveli": {"en": "Dadra and Nagar Haveli", "te": "దాద్రా నాగర్ హవేలీ", "hi": "दादरा और नगर हवेली"},
    "Daman and Diu": {"en": "Daman and Diu", "te": "దమన్ మరియు దియు", "hi": "दमन और दीव"},
    "Lakshadweep": {"en": "Lakshadweep", "te": "లక్షద్వీప్", "hi": "लक्षद्वीप"},
}


def translate_state(state: Optional[str], lang: str) -> str:
    if not state:
        return ""
    lang = normalize_lang(lang)
    entry = STATE_TRANSLATIONS.get(state)
    if entry:
        return entry.get(lang, state)
    return state


# ===== Social Category =====
CATEGORY_TRANSLATIONS: dict[str, dict[str, str]] = {
    "SC": {"en": "SC", "te": "ఎస్సీ (SC)", "hi": "अनुसूचित जाति (SC)"},
    "ST": {"en": "ST", "te": "ఎస్టీ (ST)", "hi": "अनुसूचित जनजाति (ST)"},
    "SC/ST": {"en": "SC/ST", "te": "ఎస్సీ/ఎస్టీ (SC/ST)", "hi": "SC/ST"},
    "OBC": {"en": "OBC", "te": "ఓబీసీ (OBC)", "hi": "अन्य पिछड़ा वर्ग (OBC)"},
    "EWS": {"en": "EWS", "te": "ఈడబ్ల్యూఎస్ (EWS)", "hi": "आर्थिक रूप से कमजोर वर्ग (EWS)"},
    "General": {"en": "General", "te": "జనరల్ / ఓసీ", "hi": "सामान्य (General)"},
    "Minority": {"en": "Minority", "te": "మైనారిటీ", "hi": "अल्पसंख्यक"},
}


def translate_social_category(cat: Optional[str], lang: str) -> str:
    if not cat:
        return ""
    lang = normalize_lang(lang)
    entry = CATEGORY_TRANSLATIONS.get(cat)
    if entry:
        return entry.get(lang, cat)
    return cat


# ===== Gender =====
GENDER_TRANSLATIONS: dict[str, dict[str, str]] = {
    "male": {"en": "male", "te": "పురుషుడు", "hi": "पुरुष"},
    "female": {"en": "female", "te": "మహిళ", "hi": "महिला"},
    "other": {"en": "other", "te": "ఇతరులు", "hi": "अन्य"},
}


def translate_gender(gender: Optional[str], lang: str) -> str:
    if not gender:
        return ""
    lang = normalize_lang(lang)
    entry = GENDER_TRANSLATIONS.get(gender.strip().lower())
    if entry:
        return entry.get(lang, gender)
    return gender


# ===== Scheme Categories =====
SCHEME_CATEGORY_TRANSLATIONS: dict[str, dict[str, str]] = {
    "Agriculture": {"en": "Agriculture", "te": "వ్యవసాయం", "hi": "कृषि"},
    "Rural & Environment": {"en": "Rural & Environment", "te": "గ్రామీణ & పర్యావరణం", "hi": "ग्रामीण और पर्यावरण"},
    "Education & Learning": {"en": "Education & Learning", "te": "విద్య & అభ్యాసం", "hi": "शिक्षा और अध्ययन"},
    "Health & Wellness": {"en": "Health & Wellness", "te": "ఆరోగ్యం & సంక్షేమం", "hi": "स्वास्थ्य और कल्याण"},
    "Business & Entrepreneurship": {"en": "Business & Entrepreneurship", "te": "వ్యాపారం & వ్యవస్థాపకత", "hi": "व्यापार और उद्यमिता"},
    "Social welfare & Empowerment": {"en": "Social welfare & Empowerment", "te": "సామాజిక సంక్షేమం & సాధికారత", "hi": "सामाजिक कल्याण और सशक्तिकरण"},
    "Women and Child": {"en": "Women and Child", "te": "మహిళా & శిశు సంక్షేమం", "hi": "महिला एवं बाल विकास"},
    "Housing & Shelter": {"en": "Housing & Shelter", "te": "గృహ నిర్మాణం & ఆశ్రయం", "hi": "आवास और आश्रय"},
    "Skills & Employment": {"en": "Skills & Employment", "te": "నైపుణ్యాలు & ఉపాధి", "hi": "कौशल और रोजगार"},
    "Banking": {"en": "Banking", "te": "బ్యాంకింగ్", "hi": "बैंकिंग"},
    "Financial Services and Insurance": {"en": "Financial Services and Insurance", "te": "ఆర్థిక సేవలు & బీమా", "hi": "वित्तीय सेवाएं और बीमा"},
    "Science": {"en": "Science", "te": "విజ్ఞాన శాస్త్రం", "hi": "विज्ञान"},
    "IT & Communications": {"en": "IT & Communications", "te": "ఐటీ & కమ్యూనికేషన్స్", "hi": "आईटी और संचार"},
    "Sports & Culture": {"en": "Sports & Culture", "te": "క్రీడలు & సంస్కృతి", "hi": "खेल और संस्कृति"},
    "Transport & Infrastructure": {"en": "Transport & Infrastructure", "te": "రవాణా & మౌలిక సదుపాయాలు", "hi": "परिवहन और बुनियादी ढांचा"},
    "Travel & Tourism": {"en": "Travel & Tourism", "te": "ప్రయాణం & పర్యాటకం", "hi": "यात्रा और पर्यटन"},
    "Utility & Sanitation": {"en": "Utility & Sanitation", "te": "వినియోగం & పారిశుధ్యం", "hi": "उपयोगिता और स्वच्छता"},
}


def translate_scheme_category(cat_str: Optional[str], lang: str) -> str:
    if not cat_str:
        return ""
    lang = normalize_lang(lang)
    if lang == "en":
        return cat_str
    parts = [p.strip() for p in cat_str.split(",") if p.strip()]
    translated = [SCHEME_CATEGORY_TRANSLATIONS.get(p, {}).get(lang, p) for p in parts]
    return ", ".join(translated)


# ===== Documents =====
DOCUMENT_TRANSLATIONS: dict[str, dict[str, str]] = {
    "aadhaar": {"en": "Aadhaar", "te": "ఆధార్ కార్డు", "hi": "आधार कार्ड"},
    "pan": {"en": "Pan", "te": "పాన్ కార్డు", "hi": "पैन कार्ड"},
    "income_certificate": {"en": "Income Certificate", "te": "ఆదాయ ధృవీకరణ పత్రం", "hi": "आय प्रमाण पत्र"},
    "caste_certificate": {"en": "Caste Certificate", "te": "కుల ధృవీకరణ పత్రం", "hi": "जाति प्रमाण पत्र"},
    "residence_certificate": {"en": "Residence Certificate", "te": "నివాస ధృవీకరణ పత్రం", "hi": "निवास प्रमाण पत्र"},
    "bank_passbook": {"en": "Bank Passbook", "te": "బ్యాంక్ పాస్‌బుక్", "hi": "बैंक पासबुक"},
    "passport_photo": {"en": "Passport Photo", "te": "పాస్‌పోర్ట్ సైజు ఫోటో", "hi": "पासपोर्ट आकार की फोटो"},
    "ration_card": {"en": "Ration Card", "te": "రేషన్ కార్డు", "hi": "राशन कार्ड"},
    "birth_certificate": {"en": "Birth Certificate", "te": "జనన ధృవీకరణ పత్రం", "hi": "जन्म प्रमाण पत्र"},
    "disability_certificate": {"en": "Disability Certificate", "te": "దివ్యాంగ ధృవీకరణ పత్రం", "hi": "दिव्यांग प्रमाण पत्र"},
    "voter_id": {"en": "Voter Id", "te": "ఓటరు గుర్తింపు కార్డు", "hi": "मतदाता पहचान पत्र"},
}


def translate_document(doc_key: str, lang: str) -> str:
    lang = normalize_lang(lang)
    entry = DOCUMENT_TRANSLATIONS.get(doc_key)
    if entry:
        return entry.get(lang, doc_key.replace("_", " ").title())
    return doc_key.replace("_", " ").title()


# ===== Special Status Labels =====
STATUS_LABEL_TRANSLATIONS: dict[str, dict[str, str]] = {
    "farmer": {"en": "farmer", "te": "రైతు", "hi": "किसान"},
    "student": {"en": "student", "te": "విద్యార్థి", "hi": "छात्र"},
    "widow": {"en": "widow", "te": "వితంతువు", "hi": "विधवा"},
    "senior citizen": {"en": "senior citizen", "te": "సీనియర్ సిటిజన్", "hi": "वरिष्ठ नागरिक"},
    "pregnant woman": {"en": "pregnant woman", "te": "గర్భిణీ స్త్రీ", "hi": "गर्भवती महिला"},
    "person with disability": {"en": "person with disability", "te": "దివ్యాంగ వ్యక్తి", "hi": "दिव्यांग व्यक्ति"},
    "business owner": {"en": "business owner", "te": "వ్యాపార యజమాని", "hi": "व्यवसाय स्वामी"},
}


def translate_status_label(label: str, lang: str) -> str:
    lang = normalize_lang(lang)
    return STATUS_LABEL_TRANSLATIONS.get(label, {}).get(lang, label)


# ===== Dynamic Messages =====
MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        # Hard failure reasons
        "cat_not_set": "This scheme is restricted to {scheme_cat} applicants. Your profile category is not set.",
        "cat_restricted": "This scheme is restricted to {scheme_cat} applicants. (Your category: {user_cat})",
        "minority_only": "This scheme is restricted to minority community applicants.",
        "state_not_set": "This scheme is restricted to residents of {scheme_state}. Your state is not specified.",
        "state_restricted": "This scheme is restricted to residents of {scheme_state}. (Your state: {user_state})",
        "female_only": "This scheme is restricted to female applicants.",
        "male_only": "This scheme is restricted to male applicants.",
        "min_age": "Minimum age required is {min_age} years. (Your age: {user_age})",
        "max_age": "Maximum age allowed is {max_age} years. (Your age: {user_age})",
        "income_exceeded": "Annual family income exceeds maximum limit of ₹{max_income}. (Your income: ₹{user_income})",
        "farmer_required": "This scheme requires the applicant to be a farmer.",
        "student_required": "This scheme requires the applicant to be an enrolled student.",
        "disability_required": "This scheme requires a valid disability certificate.",
        "widow_required": "This scheme is restricted to widows.",
        "senior_required": "This scheme is restricted to senior citizens (60+ years).",

        # Matched criteria
        "central_nationwide": "Central Government scheme — open nationwide",
        "state_met": "Resident of {state} requirement met",
        "category_met": "Social category ({category}) matches scheme requirement",
        "gender_met": "Gender requirement met ({gender})",
        "age_met": "Age {age} falls within eligible bounds",
        "farmer_verified": "Farmer status verified",
        "student_verified": "Student enrollment verified",
        "disability_verified": "Disability status verified",
        "senior_verified": "Senior citizen status verified",
        "general_met": "General eligibility criteria met",

        # Checker explanations & suggestions
        "not_eligible_scheme": "You are not eligible for this scheme: {reason}",
        "not_eligible_named": "You are not eligible for {name}. {reason}",
        "eligible_named": "You are eligible for {name}. Criteria met: {criteria}",
        "upload_docs_suggestion": "Upload required documents to complete your application",
        "scheme_not_found_db": "Scheme '{name}' not found in database.",
        "explain_eligible": "✅ You appear to be eligible for this scheme.",
        "explain_partial": "⚠️ You may be partially eligible for this scheme.",
        "explain_not_eligible": "❌ You do not appear to be eligible for this scheme.",
        "explain_matched_hdr": "\n✓ {count} condition(s) matched:",
        "explain_failed_hdr": "\n✗ {count} condition(s) not met:",
        "explain_docs_hdr": "\n📄 {count} document(s) needed:",

        # Recommendation engine
        "rec_income_within": "Income ₹{user_income} is within limit ₹{limit}",
        "rec_income_qualifies": "Your income qualifies (under ₹{limit} limit)",
        "rec_income_exceeds": "Income ₹{user_income} exceeds limit ₹{limit}",
        "rec_bpl_matched": "Income qualifies for {kw} criteria",
        "rec_bpl_reason": "Your income level matches {kw} requirements",
        "rec_bpl_failed": "May not qualify for {kw} criteria",
        "rec_cat_matched": "Category '{category}' matches scheme requirement",
        "rec_cat_reason": "This scheme is specifically for {category} category",
        "rec_cat_failed": "Scheme targets {target} category, you are {user_cat}",
        "rec_minority_matched": "Minority status matches scheme requirement",
        "rec_minority_reason": "This scheme supports minority communities",
        "rec_occ_matched": "Occupation '{occupation}' matches scheme target",
        "rec_occ_reason": "This scheme is relevant to your occupation as {occupation}",
        "rec_occ_mentioned": "Occupation '{occupation}' mentioned in scheme",
        "rec_occ_mentioned_reason": "Your occupation '{occupation}' is mentioned in scheme details",
        "rec_edu_student_matched": "Student status matches education scheme",
        "rec_edu_student_reason": "This education scheme matches your student profile",
        "rec_edu_matched": "Education level '{education}' meets requirement",
        "rec_edu_reason": "Your education ({education}) qualifies",
        "rec_central_matched": "Central government scheme — available nationwide",
        "rec_central_reason": "This is a central government scheme available in all states",
        "rec_state_matched": "State '{state}' matches scheme location",
        "rec_state_reason": "This scheme is available in {state}",
        "rec_state_failed": "State scheme may not cover {state}",
        "rec_women_matched": "Gender matches women-specific scheme",
        "rec_women_reason": "This scheme is specifically designed for women",
        "rec_women_failed": "This scheme is for women only",
        "rec_men_matched": "Gender matches male-specific scheme",
        "rec_men_failed": "This scheme is for men only",
        "rec_status_matched": "Your status as {label} matches scheme requirement",
        "rec_status_reason": "This scheme specifically supports {label}",
        "rec_status_failed": "Scheme requires {label} status",

        # Search suggestions
        "search_browse_cat": "Browse all {category} schemes",
        "search_filter_central": "Filter by Central Government schemes",
        "search_filter_state": "Filter by State Government schemes",

        # Notifications
        "notif_deadline_today_title": "⚠️ Today is the deadline for: {scheme_name}",
        "notif_deadline_today_msg": "The deadline for {scheme_name} is TODAY. Apply now!",
        "notif_reminder_title": "📅 {reminder_type} Reminder: {scheme_name}",
        "notif_reminder_msg": "{days} day(s) remaining until the {reminder_type} for {scheme_name}.",
        "notif_type_deadline": "Deadline",
        "notif_type_renewal": "Renewal",
    },
    "te": {
        # Hard failure reasons
        "cat_not_set": "ఈ పథకం {scheme_cat} దరఖాస్తుదారులకు మాత్రమే పరిమితం. మీ ప్రొఫైల్‌లో సామాజిక వర్గం నమోదు చేయబడలేదు.",
        "cat_restricted": "ఈ పథకం {scheme_cat} దరఖాస్తుదారులకు మాత్రమే పరిమితం. (మీ వర్గం: {user_cat})",
        "minority_only": "ఈ పథకం మైనారిటీ వర్గ దరఖాస్తుదారులకు మాత్రమే పరిమితం.",
        "state_not_set": "ఈ పథకం {scheme_state} నివాసితులకు మాత్రమే పరిమితం. మీ రాష్ట్రం పేర్కొనబడలేదు.",
        "state_restricted": "ఈ పథకం {scheme_state} నివాసితులకు మాత్రమే పరిమితం. (మీ రాష్ట్రం: {user_state})",
        "female_only": "ఈ పథకం మహిళా దరఖాస్తుదారులకు మాత్రమే పరిమితం.",
        "male_only": "ఈ పథకం పురుష దరఖాస్తుదారులకు మాత్రమే పరిమితం.",
        "min_age": "కనీస వయస్సు {min_age} సంవత్సరాలు అవసరం. (మీ వయస్సు: {user_age})",
        "max_age": "గరిష్ట వయస్సు పరిమితి {max_age} సంవత్సరాలు. (మీ వయస్సు: {user_age})",
        "income_exceeded": "వార్షిక కుటుంబ ఆదాయం గరిష్ట పరిమితి ₹{max_income} ను మించింది. (మీ ఆదాయం: ₹{user_income})",
        "farmer_required": "ఈ పథకానికి దరఖాస్తుదారు రైతు అయి ఉండాలి.",
        "student_required": "ఈ పథకానికి దరఖాస్తుదారు నమోదైన విద్యార్థి అయి ఉండాలి.",
        "disability_required": "ఈ పథకానికి చెల్లుబాటు అయ్యే దివ్యాంగ ధృవీకరణ పత్రం అవసరం.",
        "widow_required": "ఈ పథకం వితంతువులకు మాత్రమే పరిమితం.",
        "senior_required": "ఈ పథకం సీనియర్ సిటిజన్లకు (60+ సంవత్సరాలు) మాత్రమే పరిమితం.",

        # Matched criteria
        "central_nationwide": "కేంద్ర ప్రభుత్వ పథకం — దేశవ్యాప్తంగా వర్తిస్తుంది",
        "state_met": "{state} నివాసి నిబంధన సరిపోలింది",
        "category_met": "సామాజిక వర్గం ({category}) పథకం నిబంధనకు సరిపోలుతుంది",
        "gender_met": "లింగ నిబంధన సరిపోలింది ({gender})",
        "age_met": "వయస్సు {age} అర్హత పరిధిలో ఉంది",
        "farmer_verified": "రైతు స్థితి ధృవీకరించబడింది",
        "student_verified": "విద్యార్థి నమోదు ధృవీకరించబడింది",
        "disability_verified": "దివ్యాంగ స్థితి ధృవీకరించబడింది",
        "senior_verified": "సీనియర్ సిటిజన్ స్థితి ధృవీకరించబడింది",
        "general_met": "సాధారణ అర్హత ప్రమాణాలు సరిపోలాయి",

        # Checker explanations & suggestions
        "not_eligible_scheme": "మీరు ఈ పథకానికి అర్హులు కారు: {reason}",
        "not_eligible_named": "మీరు {name} పథకానికి అర్హులు కారు. {reason}",
        "eligible_named": "మీరు {name} పథకానికి అర్హులు. సరిపోలిన నిబంధనలు: {criteria}",
        "upload_docs_suggestion": "మీ దరఖాస్తును పూర్తి చేయడానికి అవసరమైన పత్రాలను అప్‌లోడ్ చేయండి",
        "scheme_not_found_db": "'{name}' పథకం డేటాబేస్‌లో కనుగొనబడలేదు.",
        "explain_eligible": "✅ మీరు ఈ పథకానికి అర్హులని కనిపిస్తోంది.",
        "explain_partial": "⚠️ మీరు ఈ పథకానికి పాక్షికంగా అర్హులు కావచ్చు.",
        "explain_not_eligible": "❌ మీరు ఈ పథకానికి అర్హులు కారని కనిపిస్తోంది.",
        "explain_matched_hdr": "\n✓ {count} నిబంధన(లు) సరిపోలాయి:",
        "explain_failed_hdr": "\n✗ {count} నిబంధన(లు) సరిపోలలేదు:",
        "explain_docs_hdr": "\n📄 {count} పత్రం(లు) అవసరం:",

        # Recommendation engine
        "rec_income_within": "మీ ఆదాయం ₹{user_income} పరిమితి ₹{limit} లోపు ఉంది",
        "rec_income_qualifies": "మీ ఆదాయం అర్హత పరిధిలో ఉంది (₹{limit} లోపు)",
        "rec_income_exceeds": "మీ ఆదాయం ₹{user_income} పరిమితి ₹{limit} ను మించింది",
        "rec_bpl_matched": "మీ ఆదాయం {kw} ప్రమాణాలకు సరిపోలుతుంది",
        "rec_bpl_reason": "మీ ఆదాయ స్థాయి {kw} అవసరాలకు సరిపోలుతుంది",
        "rec_bpl_failed": "{kw} ప్రమాణాలకు అర్హత లేకపోవచ్చు",
        "rec_cat_matched": "సామాజిక వర్గం '{category}' పథకం నిబంధనకు సరిపోలుతుంది",
        "rec_cat_reason": "ఈ పథకం ప్రత్యేకంగా {category} వర్గం కోసం రూపొందించబడింది",
        "rec_cat_failed": "ఈ పథకం {target} వర్గానికి సంబంధించినది, మీ వర్గం {user_cat}",
        "rec_minority_matched": "మైనారిటీ స్థితి పథకం నిబంధనకు సరిపోలుతుంది",
        "rec_minority_reason": "ఈ పథకం మైనారిటీ వర్గాలకు మద్దతు ఇస్తుంది",
        "rec_occ_matched": "వృత్తి '{occupation}' పథకం లక్ష్యానికి సరిపోలుతుంది",
        "rec_occ_reason": "ఈ పథకం మీ '{occupation}' వృత్తికి సంబంధితమైనది",
        "rec_occ_mentioned": "పథకంలో '{occupation}' వృత్తి ప్రస్తావించబడింది",
        "rec_occ_mentioned_reason": "పథకం వివరాలలో మీ '{occupation}' వృత్తి ఉంది",
        "rec_edu_student_matched": "విద్యార్థి స్థితి విద్యా పథకానికి సరిపోలుతుంది",
        "rec_edu_student_reason": "ఈ విద్యా పథకం మీ విద్యార్థి ప్రొఫైల్‌కు సరిపోలుతుంది",
        "rec_edu_matched": "విద్యా అర్హత '{education}' అవసరానికి సరిపోలుతుంది",
        "rec_edu_reason": "మీ విద్య ({education}) అర్హత పొందుతుంది",
        "rec_central_matched": "కేంద్ర ప్రభుత్వ పథకం — దేశవ్యాప్తంగా అందుబాటులో ఉంది",
        "rec_central_reason": "ఇది అన్ని రాష్ట్రాలలో అందుబాటులో ఉన్న కేంద్ర ప్రభుత్వ పథకం",
        "rec_state_matched": "'{state}' రాష్ట్రం పథకం ప్రాంతానికి సరిపోలుతుంది",
        "rec_state_reason": "ఈ పథకం {state} లో అందుబాటులో ఉంది",
        "rec_state_failed": "రాష్ట్ర పథకం {state} కు వర్తించకపోవచ్చు",
        "rec_women_matched": "మహిళా ప్రత్యేక పథకానికి లింగం సరిపోలుతుంది",
        "rec_women_reason": "ఈ పథకం ప్రత్యేకంగా మహిళల కోసం రూపొందించబడింది",
        "rec_women_failed": "ఈ పథకం మహిళలకు మాత్రమే",
        "rec_men_matched": "పురుషుల ప్రత్యేక పథకానికి లింగం సరిపోలుతుంది",
        "rec_men_failed": "ఈ పథకం పురుషులకు మాత్రమే",
        "rec_status_matched": "మీ {label} స్థితి పథకం నిబంధనకు సరిపోలుతుంది",
        "rec_status_reason": "ఈ పథకం ప్రత్యేకంగా {label} వర్గానికి మద్దతు ఇస్తుంది",
        "rec_status_failed": "ఈ పథకానికి {label} స్థితి అవసరం",

        # Search suggestions
        "search_browse_cat": "అన్ని {category} పథకాలను చూడండి",
        "search_filter_central": "కేంద్ర ప్రభుత్వ పథకాల ద్వారా ఫిల్టర్ చేయండి",
        "search_filter_state": "రాష్ట్ర ప్రభుత్వ పథకాల ద్వారా ఫిల్టర్ చేయండి",

        # Notifications
        "notif_deadline_today_title": "⚠️ ఈ రోజు గడువు ముగుస్తుంది: {scheme_name}",
        "notif_deadline_today_msg": "{scheme_name} కు దరఖాస్తు చేయడానికి ఈ రోజే చివరి తేదీ. ఇప్పుడే దరఖాస్తు చేయండి!",
        "notif_reminder_title": "📅 {reminder_type} రిమైండర్: {scheme_name}",
        "notif_reminder_msg": "{scheme_name} {reminder_type} కు ఇంకా {days} రోజు(లు) మిగిలి ఉన్నాయి.",
        "notif_type_deadline": "గడువు",
        "notif_type_renewal": "పునరుద్ధరణ",
    },
    "hi": {
        # Hard failure reasons
        "cat_not_set": "यह योजना केवल {scheme_cat} आवेदकों के लिए सीमित है। आपकी प्रोफ़ाइल में श्रेणी निर्धारित नहीं है।",
        "cat_restricted": "यह योजना केवल {scheme_cat} आवेदकों के लिए सीमित है। (आपकी श्रेणी: {user_cat})",
        "minority_only": "यह योजना केवल अल्पसंख्यक समुदाय के आवेदकों के लिए सीमित है।",
        "state_not_set": "यह योजना केवल {scheme_state} के निवासियों के लिए सीमित है। आपका राज्य निर्दिष्ट नहीं है।",
        "state_restricted": "यह योजना केवल {scheme_state} के निवासियों के लिए सीमित है। (आपका राज्य: {user_state})",
        "female_only": "यह योजना केवल महिला आवेदकों के लिए सीमित है।",
        "male_only": "यह योजना केवल पुरुष आवेदकों के लिए सीमित है।",
        "min_age": "न्यूनतम आवश्यक आयु {min_age} वर्ष है। (आपकी आयु: {user_age})",
        "max_age": "अधिकतम अनुमत आयु {max_age} वर्ष है। (आपकी आयु: {user_age})",
        "income_exceeded": "वार्षिक पारिवारिक आय ₹{max_income} की अधिकतम सीमा से अधिक है। (आपकी आय: ₹{user_income})",
        "farmer_required": "इस योजना के लिए आवेदक का किसान होना आवश्यक है।",
        "student_required": "इस योजना के लिए आवेदक का नामांकित छात्र होना आवश्यक है।",
        "disability_required": "इस योजना के लिए वैध दिव्यांग प्रमाण पत्र आवश्यक है।",
        "widow_required": "यह योजना केवल विधवा महिलाओं के लिए सीमित है।",
        "senior_required": "यह योजना केवल वरिष्ठ नागरिकों (60+ वर्ष) के लिए सीमित है।",

        # Matched criteria
        "central_nationwide": "केंद्र सरकार की योजना — पूरे देश में लागू",
        "state_met": "{state} के निवासी होने की शर्त पूरी हुई",
        "category_met": "सामाजिक श्रेणी ({category}) योजना की आवश्यकता से मेल खाती है",
        "gender_met": "लिंग की शर्त पूरी हुई ({gender})",
        "age_met": "आयु {age} पात्र सीमा के अंतर्गत है",
        "farmer_verified": "किसान स्थिति सत्यापित हुई",
        "student_verified": "छात्र नामांकन सत्यापित हुआ",
        "disability_verified": "दिव्यांग स्थिति सत्यापित हुई",
        "senior_verified": "वरिष्ठ नागरिक स्थिति सत्यापित हुई",
        "general_met": "सामान्य पात्रता मापदंड पूरे हुए",

        # Checker explanations & suggestions
        "not_eligible_scheme": "आप इस योजना के लिए पात्र नहीं हैं: {reason}",
        "not_eligible_named": "आप {name} के लिए पात्र नहीं हैं। {reason}",
        "eligible_named": "आप {name} के लिए पात्र हैं। पूर्ण मापदंड: {criteria}",
        "upload_docs_suggestion": "अपना आवेदन पूरा करने के लिए आवश्यक दस्तावेज़ अपलोड करें",
        "scheme_not_found_db": "योजना '{name}' डेटाबेस में नहीं मिली।",
        "explain_eligible": "✅ आप इस योजना के लिए पात्र प्रतीत होते हैं।",
        "explain_partial": "⚠️ आप इस योजना के लिए आंशिक रूप से पात्र हो सकते हैं।",
        "explain_not_eligible": "❌ आप इस योजना के लिए पात्र नहीं प्रतीत होते हैं।",
        "explain_matched_hdr": "\n✓ {count} शर्त(शर्तें) पूरी हुईं:",
        "explain_failed_hdr": "\n✗ {count} शर्त(शर्तें) पूरी नहीं हुईं:",
        "explain_docs_hdr": "\n📄 {count} दस्तावेज़ आवश्यक:",

        # Recommendation engine
        "rec_income_within": "आय ₹{user_income}, सीमा ₹{limit} के भीतर है",
        "rec_income_qualifies": "आपकी आय पात्र है (₹{limit} की सीमा से कम)",
        "rec_income_exceeds": "आय ₹{user_income}, सीमा ₹{limit} से अधिक है",
        "rec_bpl_matched": "आय {kw} मापदंडों के लिए पात्र है",
        "rec_bpl_reason": "आपका आय स्तर {kw} आवश्यकताओं से मेल खाता है",
        "rec_bpl_failed": "{kw} मापदंडों के लिए पात्र नहीं हो सकते",
        "rec_cat_matched": "श्रेणी '{category}' योजना की आवश्यकता से मेल खाती है",
        "rec_cat_reason": "यह योजना विशेष रूप से {category} श्रेणी के लिए है",
        "rec_cat_failed": "योजना {target} श्रेणी के लिए है, आपकी श्रेणी {user_cat} है",
        "rec_minority_matched": "अल्पसंख्यक स्थिति योजना की आवश्यकता से मेल खाती है",
        "rec_minority_reason": "यह योजना अल्पसंख्यक समुदायों का समर्थन करती है",
        "rec_occ_matched": "व्यवसाय '{occupation}' योजना के लक्ष्य से मेल खाता है",
        "rec_occ_reason": "यह योजना आपके व्यवसाय '{occupation}' के लिए प्रासंगिक है",
        "rec_occ_mentioned": "योजना में व्यवसाय '{occupation}' का उल्लेख है",
        "rec_occ_mentioned_reason": "योजना के विवरण में आपका व्यवसाय '{occupation}' उल्लिखित है",
        "rec_edu_student_matched": "छात्र स्थिति शिक्षा योजना से मेल खाती है",
        "rec_edu_student_reason": "यह शिक्षा योजना आपकी छात्र प्रोफ़ाइल से मेल खाती है",
        "rec_edu_matched": "शिक्षा स्तर '{education}' आवश्यकता को पूरा करता है",
        "rec_edu_reason": "आपकी शिक्षा ({education}) पात्र है",
        "rec_central_matched": "केंद्र सरकार की योजना — पूरे देश में उपलब्ध",
        "rec_central_reason": "यह केंद्र सरकार की योजना है जो सभी राज्यों में उपलब्ध है",
        "rec_state_matched": "राज्य '{state}' योजना के स्थान से मेल खाता है",
        "rec_state_reason": "यह योजना {state} में उपलब्ध है",
        "rec_state_failed": "राज्य योजना {state} को कवर नहीं कर सकती",
        "rec_women_matched": "लिंग महिला-विशिष्ट योजना से मेल खाता है",
        "rec_women_reason": "यह योजना विशेष रूप से महिलाओं के लिए बनाई गई है",
        "rec_women_failed": "यह योजना केवल महिलाओं के लिए है",
        "rec_men_matched": "लिंग पुरुष-विशिष्ट योजना से मेल खाता है",
        "rec_men_failed": "यह योजना केवल पुरुषों के लिए है",
        "rec_status_matched": "{label} के रूप में आपकी स्थिति योजना की आवश्यकता से मेल खाती है",
        "rec_status_reason": "यह योजना विशेष रूप से {label} का समर्थन करती है",
        "rec_status_failed": "योजना के लिए {label} स्थिति आवश्यक है",

        # Search suggestions
        "search_browse_cat": "सभी {category} योजनाएं देखें",
        "search_filter_central": "केंद्र सरकार की योजनाओं के अनुसार फ़िल्टर करें",
        "search_filter_state": "राज्य सरकार की योजनाओं के अनुसार फ़िल्टर करें",

        # Notifications
        "notif_deadline_today_title": "⚠️ आज अंतिम तिथि है: {scheme_name}",
        "notif_deadline_today_msg": "{scheme_name} के लिए आवेदन करने की अंतिम तिथि आज है। अभी आवेदन करें!",
        "notif_reminder_title": "📅 {reminder_type} अनुस्मारक: {scheme_name}",
        "notif_reminder_msg": "{scheme_name} की {reminder_type} में {days} दिन शेष हैं।",
        "notif_type_deadline": "अंतिम तिथि",
        "notif_type_renewal": "नवीनीकरण",
    },
}


def t_msg(key: str, lang: str = "en", **kwargs: Any) -> str:
    """Format a localized backend message."""
    lang = normalize_lang(lang)
    template = MESSAGES.get(lang, MESSAGES["en"]).get(key) or MESSAGES["en"].get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


def format_indian_number(value: float) -> str:
    """Format number in Indian numbering grouping (e.g. 2,50,000)."""
    n = int(round(value))
    s = str(abs(n))
    if len(s) <= 3:
        res = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        res = ",".join(reversed(parts)) + "," + last3
    return f"-{res}" if n < 0 else res
