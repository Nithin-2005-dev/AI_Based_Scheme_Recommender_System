"use client";

import { useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import { SupportedLanguage } from "@/locales";

export default function LanguageSwitcher() {
  const { language, setLanguage, t, supportedLanguages } = useLanguage();
  const [open, setOpen] = useState(false);

  const current = supportedLanguages.find((l) => l.code === language);

  return (
    <div style={{ position: "relative" }}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="btn btn-ghost btn-sm"
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.35rem",
          padding: "0.4rem 0.75rem",
          borderRadius: "var(--radius-sm)",
          border: "1px solid var(--border)",
          background: "var(--bg-card)",
          cursor: "pointer",
          fontWeight: 600,
          fontSize: "0.875rem",
        }}
        title={t("nav.switchLanguage", "Switch Language")}
        aria-label={t("nav.switchLanguage", "Switch Language")}
      >
        <span>{current?.flag || "🌐"}</span>
        <span>{current?.nativeName || t("nav.language", "Language")}</span>
        <span style={{ fontSize: "0.65rem" }}>▼</span>
      </button>

      {open && (
        <div
          style={{
            position: "absolute",
            right: 0,
            top: "115%",
            background: "var(--bg-card)",
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            boxShadow: "var(--shadow-lg)",
            minWidth: "180px",
            zIndex: 1000,
            overflow: "hidden",
          }}
        >
          {supportedLanguages.map((opt) => (
            <button
              key={opt.code}
              type="button"
              onClick={() => {
                setLanguage(opt.code as SupportedLanguage);
                setOpen(false);
              }}
              style={{
                width: "100%",
                padding: "0.65rem 1rem",
                textAlign: "left",
                background: language === opt.code ? "rgba(27, 85, 155, 0.1)" : "transparent",
                color: language === opt.code ? "var(--primary)" : "var(--text)",
                border: "none",
                borderBottom: "1px solid var(--border)",
                display: "flex",
                alignItems: "center",
                gap: "0.5rem",
                cursor: "pointer",
                fontSize: "0.875rem",
                fontWeight: language === opt.code ? 700 : 500,
              }}
            >
              <span>{opt.flag}</span>
              <span>{opt.nativeName}</span>
              {language === opt.code && <span style={{ marginLeft: "auto" }}>✓</span>}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
