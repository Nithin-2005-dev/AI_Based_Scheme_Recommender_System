"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import api from "@/lib/api";
import Navbar from "@/components/Navbar";
import { useLanguage } from "@/context/LanguageContext";
import { formatNumber, translateState } from "@/lib/i18nHelpers";

const STATES = [
  "Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat",
  "Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh",
  "Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Punjab",
  "Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh",
  "Uttarakhand","West Bengal","Delhi","Puducherry","Chandigarh","Jammu and Kashmir","Ladakh",
];

export default function ProfilePage() {
  const router = useRouter();
  const { language, t } = useLanguage();
  const [profile, setProfile] = useState<Record<string, unknown>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      router.push("/auth/login");
      return;
    }
    loadProfile();
  }, [router]);

  const loadProfile = async () => {
    try {
      const data = (await api.getProfile()) as Record<string, unknown>;
      setProfile(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (field: string, value: unknown) => {
    setProfile({ ...profile, [field]: value });
  };

  const handleSave = async () => {
    const ageVal = profile.age as number | null | undefined;
    if (ageVal !== null && ageVal !== undefined && (ageVal < 0 || ageVal > 120)) {
      setMessage({ type: "error", text: t("profile.validationAge", "Please enter a valid age between 0 and 120.") });
      return;
    }
    const incVal = profile.income as number | null | undefined;
    const annVal = profile.annual_family_income as number | null | undefined;
    if ((incVal !== null && incVal !== undefined && incVal < 0) || (annVal !== null && annVal !== undefined && annVal < 0)) {
      setMessage({ type: "error", text: t("profile.validationIncome", "Income cannot be negative.") });
      return;
    }
    const pinVal = (profile.pincode as string | null | undefined)?.trim();
    if (pinVal && !/^\d{6}$/.test(pinVal)) {
      setMessage({ type: "error", text: t("profile.validationPincode", "Pincode must be a 6-digit number.") });
      return;
    }

    setSaving(true);
    setMessage(null);
    try {
      const updateData = { ...profile };
      delete updateData.id;
      delete updateData.email;
      delete updateData.role;
      delete updateData.has_aadhaar;
      delete updateData.has_pan;
      delete updateData.profile_completed;
      delete updateData.profile_completion_percentage;
      delete updateData.is_email_verified;
      delete updateData.created_at;
      delete updateData.notification_preferences;
      delete updateData.preferred_languages;

      const updated = (await api.updateProfile(updateData)) as Record<string, unknown>;
      setProfile(updated);
      setMessage({ type: "success", text: t("profile.savedSuccess", "Profile saved successfully! ✅") });
      setTimeout(() => setMessage(null), 3000);
    } catch {
      setMessage({ type: "error", text: t("profile.saveFailed", "Failed to save profile") });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center" }}>
        <p>{t("common.loading", "Loading profile...")}</p>
      </div>
    );
  }

  const completion = (profile.profile_completion_percentage as number) || 0;

  return (
    <div>
      <Navbar />

      <div className="container page" style={{ maxWidth: "900px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "2rem", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h1>👤 {t("profile.title", "Your Profile")}</h1>
            <p style={{ color: "var(--text-secondary)" }}>
              {t("profile.subtitle", "Complete your profile for better scheme recommendations")}
            </p>
          </div>
          <button onClick={handleSave} className="btn btn-primary" disabled={saving}>
            {saving ? t("profile.saving", "Saving...") : `💾 ${t("profile.saveBtn", "Save Profile")}`}
          </button>
        </div>

        {message && (
          <div
            className="card"
            style={{
              marginBottom: "1.5rem",
              padding: "0.75rem 1rem",
              background: message.type === "success" ? "#ecfdf5" : "#fef2f2",
              color: message.type === "success" ? "var(--success)" : "var(--error)",
              border: `1px solid ${message.type === "success" ? "#a7f3d0" : "#fecaca"}`,
            }}
          >
            {message.text}
          </div>
        )}

        {/* Profile Completion */}
        <div className="card" style={{ marginBottom: "2rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.150rem" }}>
            <h4>{t("dashboard.statsProfileComplete", "Profile Completion")}</h4>
            <span style={{ fontWeight: 700, color: completion >= 70 ? "var(--success)" : "var(--warning)" }}>
              {formatNumber(Math.round(completion), language)}%
            </span>
          </div>
          <div className="progress-bar">
            <div
              className={`progress-bar-fill ${completion >= 70 ? "eligible" : "partial"}`}
              style={{ width: `${completion}%` }}
            />
          </div>
        </div>

        {/* Personal Information */}
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h3 style={{ marginBottom: "1.25rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
            👤 {t("profile.personalInfo", "Personal Information")}
          </h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div>
              <label className="label">{t("profile.fullName", "Full Name")}</label>
              <input
                className="input"
                value={(profile.full_name as string) || ""}
                onChange={(e) => handleChange("full_name", e.target.value)}
              />
            </div>
            <div>
              <label className="label">{t("profile.email", "Email")} {t("profile.readOnly", "(read-only)")}</label>
              <input className="input" value={(profile.email as string) || ""} disabled />
            </div>
            <div>
              <label className="label">{t("profile.age", "Age")}</label>
              <input
                className="input"
                type="number"
                value={(profile.age as number) || ""}
                onChange={(e) => handleChange("age", parseInt(e.target.value) || null)}
              />
            </div>
            <div>
              <label className="label">{t("profile.gender", "Gender")}</label>
              <select
                className="select"
                value={(profile.gender as string) || ""}
                onChange={(e) => handleChange("gender", e.target.value)}
              >
                <option value="">{t("profile.selectOption", "Select")}</option>
                <option value="male">{t("profile.genderMale", "Male")}</option>
                <option value="female">{t("profile.genderFemale", "Female")}</option>
                <option value="other">{t("profile.genderOther", "Other")}</option>
              </select>
            </div>
            <div>
              <label className="label">{t("profile.mobileNumber", "Mobile Number")}</label>
              <input
                className="input"
                value={(profile.mobile_number as string) || ""}
                onChange={(e) => handleChange("mobile_number", e.target.value)}
                placeholder={t("profile.mobilePlaceholder", "+91...")}
              />
            </div>
            <div>
              <label className="label">{t("profile.religion", "Religion")}</label>
              <input
                className="input"
                value={(profile.religion as string) || ""}
                onChange={(e) => handleChange("religion", e.target.value)}
                placeholder={t("profile.religionPlaceholder", "e.g., Hindu, Muslim, Christian")}
              />
            </div>
          </div>
        </div>

        {/* Employment & Income */}
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h3 style={{ marginBottom: "1.25rem" }}>💼 {t("profile.employment", "Employment & Income")}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div>
              <label className="label">{t("profile.occupation", "Occupation")}</label>
              <input
                className="input"
                value={(profile.occupation as string) || ""}
                onChange={(e) => handleChange("occupation", e.target.value)}
                placeholder={t("profile.occupationPlaceholder", "e.g., Farmer, Teacher, Student")}
              />
            </div>
            <div>
              <label className="label">{t("profile.employmentStatus", "Employment Status")}</label>
              <select
                className="select"
                value={(profile.employment_status as string) || ""}
                onChange={(e) => handleChange("employment_status", e.target.value)}
              >
                <option value="">{t("profile.selectOption", "Select")}</option>
                <option value="employed">{t("profile.empEmployed", "Employed")}</option>
                <option value="unemployed">{t("profile.empUnemployed", "Unemployed")}</option>
                <option value="self_employed">{t("profile.empSelfEmployed", "Self Employed")}</option>
                <option value="retired">{t("profile.empRetired", "Retired")}</option>
                <option value="student">{t("profile.empStudent", "Student")}</option>
                <option value="homemaker">{t("profile.empHomemaker", "Homemaker")}</option>
              </select>
            </div>
            <div>
              <label className="label">{t("profile.monthlyIncome", "Monthly Income (₹)")}</label>
              <input
                className="input"
                type="number"
                value={(profile.income as number) || ""}
                onChange={(e) => handleChange("income", parseFloat(e.target.value) || null)}
              />
            </div>
            <div>
              <label className="label">{t("profile.annualIncome", "Annual Family Income (₹)")}</label>
              <input
                className="input"
                type="number"
                value={(profile.annual_family_income as number) || ""}
                onChange={(e) => handleChange("annual_family_income", parseFloat(e.target.value) || null)}
              />
            </div>
          </div>
        </div>

        {/* Education & Category */}
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h3 style={{ marginBottom: "1.25rem" }}>🎓 {t("profile.educationCategory", "Education & Category")}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div>
              <label className="label">{t("profile.educationLevel", "Education Level")}</label>
              <select
                className="select"
                value={(profile.education as string) || ""}
                onChange={(e) => handleChange("education", e.target.value)}
              >
                <option value="">{t("profile.selectOption", "Select")}</option>
                <option value="Below 10th">{t("profile.eduBelow10", "Below 10th")}</option>
                <option value="10th">{t("profile.edu10th", "10th")}</option>
                <option value="12th">{t("profile.edu12th", "12th")}</option>
                <option value="Graduate">{t("profile.eduGraduate", "Graduate")}</option>
                <option value="Post-Graduate">{t("profile.eduPostGraduate", "Post-Graduate")}</option>
                <option value="PhD">{t("profile.eduPhd", "PhD")}</option>
                <option value="Diploma">{t("profile.eduDiploma", "Diploma")}</option>
                <option value="ITI">{t("profile.eduIti", "ITI")}</option>
              </select>
            </div>
            <div>
              <label className="label">{t("profile.category", "Social Category")}</label>
              <select
                className="select"
                value={(profile.category as string) || ""}
                onChange={(e) => handleChange("category", e.target.value)}
              >
                <option value="">{t("profile.selectOption", "Select")}</option>
                <option value="General">{t("profile.catGeneral", "General / OC")}</option>
                <option value="OBC">{t("profile.catObc", "OBC")}</option>
                <option value="SC">{t("profile.catSc", "SC")}</option>
                <option value="ST">{t("profile.catSt", "ST")}</option>
                <option value="EWS">{t("profile.catEws", "EWS")}</option>
              </select>
            </div>
            <div>
              <label className="label">{t("profile.caste", "Caste")}</label>
              <input
                className="input"
                value={(profile.caste as string) || ""}
                onChange={(e) => handleChange("caste", e.target.value)}
              />
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", paddingTop: "1.5rem" }}>
              <label className="toggle">
                <input
                  type="checkbox"
                  checked={!!profile.minority_status}
                  onChange={(e) => handleChange("minority_status", e.target.checked)}
                />
                <span className="toggle-slider" />
              </label>
              <span style={{ fontSize: "0.875rem" }}>{t("profile.minorityStatus", "Minority Status")}</span>
            </div>
          </div>
        </div>

        {/* Location */}
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h3 style={{ marginBottom: "1.25rem" }}>📍 {t("profile.location", "Location")}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div>
              <label className="label">{t("profile.state", "State")}</label>
              <select
                className="select"
                value={(profile.state as string) || ""}
                onChange={(e) => handleChange("state", e.target.value)}
              >
                <option value="">{t("profile.selectState", "Select State")}</option>
                {STATES.map((s) => (
                  <option key={s} value={s}>
                    {translateState(s, t)}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">{t("profile.district", "District")}</label>
              <input
                className="input"
                value={(profile.district as string) || ""}
                onChange={(e) => handleChange("district", e.target.value)}
              />
            </div>
            <div>
              <label className="label">{t("profile.pincode", "Pincode")}</label>
              <input
                className="input"
                value={(profile.pincode as string) || ""}
                onChange={(e) => handleChange("pincode", e.target.value)}
                maxLength={6}
              />
            </div>
          </div>
        </div>

        {/* Special Status */}
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <h3 style={{ marginBottom: "1.25rem" }}>⭐ {t("profile.specialStatus", "Special Status")}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "1rem" }}>
            {[
              { field: "is_farmer", icon: "🌾", key: "profile.farmer", fallback: "Farmer" },
              { field: "is_student", icon: "🎓", key: "profile.student", fallback: "Student" },
              { field: "is_disabled", icon: "♿", key: "profile.disability", fallback: "Person with Disability" },
              { field: "is_widow", icon: "👩", key: "profile.widow", fallback: "Widow" },
              { field: "is_senior_citizen", icon: "👴", key: "profile.seniorCitizen", fallback: "Senior Citizen (60+)" },
              { field: "is_pregnant_woman", icon: "🤰", key: "profile.pregnantWoman", fallback: "Pregnant Woman" },
              { field: "is_business_owner", icon: "💼", key: "profile.businessOwner", fallback: "Business Owner" },
            ].map(({ field, icon, key, fallback }) => (
              <div key={field} style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
                <label className="toggle">
                  <input
                    type="checkbox"
                    checked={!!profile[field]}
                    onChange={(e) => handleChange(field, e.target.checked)}
                  />
                  <span className="toggle-slider" />
                </label>
                <span style={{ fontSize: "0.875rem" }}>{icon} {t(key, fallback)}</span>
              </div>
            ))}
          </div>

          {!!profile.is_disabled && (
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginTop: "1rem" }}>
              <div>
                <label className="label">{t("profile.disabilityType", "Disability Type")}</label>
                <input
                  className="input"
                  value={(profile.disability_type as string) || ""}
                  onChange={(e) => handleChange("disability_type", e.target.value)}
                />
              </div>
            </div>
          )}

          <div style={{ marginTop: "1rem" }}>
            <label className="label">{t("profile.landOwnership", "Land Ownership")}</label>
            <select
              className="select"
              style={{ maxWidth: "300px" }}
              value={(profile.land_ownership as string) || ""}
              onChange={(e) => handleChange("land_ownership", e.target.value)}
            >
              <option value="">{t("profile.selectOption", "Select")}</option>
              <option value="No Land">{t("profile.landNone", "No Land")}</option>
              <option value="< 2 Acres">{t("profile.landLess2", "Less than 2 Acres")}</option>
              <option value="2-5 Acres">{t("profile.land2to5", "2-5 Acres")}</option>
              <option value="> 5 Acres">{t("profile.landMore5", "More than 5 Acres")}</option>
            </select>
          </div>
        </div>

        {/* Save Button */}
        <div style={{ display: "flex", justifyContent: "flex-end", gap: "1rem", marginTop: "1rem" }}>
          <Link href="/dashboard" className="btn btn-outline">
            {t("common.cancel", "Cancel")}
          </Link>
          <button onClick={handleSave} className="btn btn-primary btn-lg" disabled={saving}>
            {saving ? t("profile.saving", "Saving...") : `💾 ${t("profile.saveBtn", "Save Profile")}`}
          </button>
        </div>
      </div>
    </div>
  );
}
