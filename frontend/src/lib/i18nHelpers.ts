import { SupportedLanguage } from "@/locales";

const LOCALE_MAP: Record<SupportedLanguage, string> = {
  en: "en-IN",
  te: "te-IN",
  hi: "hi-IN",
};

export function getLocaleCode(language: SupportedLanguage): string {
  return LOCALE_MAP[language] || "en-IN";
}

export function formatNumber(value: number, language: SupportedLanguage): string {
  try {
    return new Intl.NumberFormat(getLocaleCode(language)).format(value);
  } catch {
    return value.toLocaleString();
  }
}

export function formatCurrency(value: number, language: SupportedLanguage): string {
  try {
    return new Intl.NumberFormat(getLocaleCode(language), {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(value);
  } catch {
    return `₹${value.toLocaleString()}`;
  }
}

export function formatDate(dateInput: string | Date, language: SupportedLanguage): string {
  try {
    const d = typeof dateInput === "string" ? new Date(dateInput) : dateInput;
    if (Number.isNaN(d.getTime())) return String(dateInput);
    return new Intl.DateTimeFormat(getLocaleCode(language), {
      year: "numeric",
      month: "short",
      day: "numeric",
    }).format(d);
  } catch {
    return String(dateInput);
  }
}

export function formatDateTime(dateInput: string | Date, language: SupportedLanguage): string {
  try {
    const d = typeof dateInput === "string" ? new Date(dateInput) : dateInput;
    if (Number.isNaN(d.getTime())) return String(dateInput);
    return new Intl.DateTimeFormat(getLocaleCode(language), {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(d);
  } catch {
    return String(dateInput);
  }
}

const STATE_KEY_MAP: Record<string, string> = {
  "Andhra Pradesh": "states.andhraPradesh",
  "Arunachal Pradesh": "states.arunachalPradesh",
  "Assam": "states.assam",
  "Bihar": "states.bihar",
  "Chhattisgarh": "states.chhattisgarh",
  "Goa": "states.goa",
  "Gujarat": "states.gujarat",
  "Haryana": "states.haryana",
  "Himachal Pradesh": "states.himachalPradesh",
  "Jharkhand": "states.jharkhand",
  "Karnataka": "states.karnataka",
  "Kerala": "states.kerala",
  "Madhya Pradesh": "states.madhyaPradesh",
  "Maharashtra": "states.maharashtra",
  "Manipur": "states.manipur",
  "Meghalaya": "states.meghalaya",
  "Mizoram": "states.mizoram",
  "Nagaland": "states.nagaland",
  "Odisha": "states.odisha",
  "Punjab": "states.punjab",
  "Rajasthan": "states.rajasthan",
  "Sikkim": "states.sikkim",
  "Tamil Nadu": "states.tamilNadu",
  "Telangana": "states.telangana",
  "Tripura": "states.tripura",
  "Uttar Pradesh": "states.uttarPradesh",
  "Uttarakhand": "states.uttarakhand",
  "West Bengal": "states.westBengal",
  "Delhi": "states.delhi",
  "Puducherry": "states.puducherry",
  "Chandigarh": "states.chandigarh",
  "Jammu and Kashmir": "states.jammuKashmir",
  "Ladakh": "states.ladakh",
  "Andaman and Nicobar": "states.andamanNicobar",
  "Dadra and Nagar Haveli": "states.dadraNagarHaveli",
  "Daman and Diu": "states.damanDiu",
  "Lakshadweep": "states.lakshadweep",
};

export function translateState(
  stateName: string,
  t: (key: string, fallback?: string) => string,
): string {
  const key = STATE_KEY_MAP[stateName];
  return key ? t(key, stateName) : stateName;
}

const CATEGORY_KEY_MAP: Record<string, string> = {
  "Agriculture": "categories.agriculture",
  "Rural & Environment": "categories.ruralEnvironment",
  "Education & Learning": "categories.education",
  "Education": "categories.education",
  "Health & Wellness": "categories.health",
  "Health": "categories.health",
  "Business & Entrepreneurship": "categories.business",
  "Business": "categories.business",
  "Social welfare & Empowerment": "categories.socialWelfare",
  "Social Welfare & Empowerment": "categories.socialWelfare",
  "Social welfare": "categories.socialWelfare",
  "Women and Child": "categories.womenChild",
  "Women": "categories.womenChild",
  "Housing & Shelter": "categories.housing",
  "Housing": "categories.housing",
  "Skills & Employment": "categories.skillsEmployment",
  "Skills": "categories.skillsEmployment",
  "Banking": "categories.banking",
  "Financial Services and Insurance": "categories.financialInsurance",
  "Science": "categories.science",
  "IT & Communications": "categories.itCommunications",
  "Sports & Culture": "categories.sportsCulture",
  "Transport & Infrastructure": "categories.transportInfrastructure",
  "Travel & Tourism": "categories.travelTourism",
  "Utility & Sanitation": "categories.utilitySanitation",
};

export function translateCategory(
  categoryStr: string,
  t: (key: string, fallback?: string) => string,
): string {
  if (!categoryStr) return "";
  return categoryStr
    .split(",")
    .map((part) => {
      const trimmed = part.trim();
      const key = CATEGORY_KEY_MAP[trimmed];
      return key ? t(key, trimmed) : trimmed;
    })
    .join(", ");
}

export function translateGender(
  gender: string,
  t: (key: string, fallback?: string) => string,
): string {
  const g = gender.toLowerCase();
  if (g === "male") return t("profile.genderMale", gender);
  if (g === "female") return t("profile.genderFemale", gender);
  if (g === "other") return t("profile.genderOther", gender);
  return gender;
}

export function translateSocialCategory(
  cat: string,
  t: (key: string, fallback?: string) => string,
): string {
  const map: Record<string, string> = {
    General: "profile.catGeneral",
    OBC: "profile.catObc",
    SC: "profile.catSc",
    ST: "profile.catSt",
    EWS: "profile.catEws",
  };
  return map[cat] ? t(map[cat], cat) : cat;
}

export function translateEducation(
  edu: string,
  t: (key: string, fallback?: string) => string,
): string {
  const map: Record<string, string> = {
    "Below 10th": "profile.eduBelow10",
    "10th": "profile.edu10th",
    "12th": "profile.edu12th",
    "Graduate": "profile.eduGraduate",
    "Post-Graduate": "profile.eduPostGraduate",
    "PhD": "profile.eduPhd",
    "Diploma": "profile.eduDiploma",
    "ITI": "profile.eduIti",
  };
  return map[edu] ? t(map[edu], edu) : edu;
}

export function translateProfileSummaryValue(
  key: string,
  value: unknown,
  t: (key: string, fallback?: string) => string,
  language: SupportedLanguage,
): string {
  if (typeof value === "boolean") {
    return value ? t("common.yes", "Yes") : t("common.no", "No");
  }
  const strVal = String(value);
  if (key === "state") return translateState(strVal, t);
  if (key === "gender") return translateGender(strVal, t);
  if (key === "category") return translateSocialCategory(strVal, t);
  if (key === "education") return translateEducation(strVal, t);
  if (key === "income" && typeof value === "number") {
    return formatCurrency(value, language);
  }
  if (key === "age" && typeof value === "number") {
    return formatNumber(value, language);
  }
  return strVal;
}
