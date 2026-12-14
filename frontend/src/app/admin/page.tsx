"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import api from "@/lib/api";
import { useLanguage } from "@/context/LanguageContext";
import LanguageSwitcher from "@/components/LanguageSwitcher";
import { formatDate, formatNumber, translateCategory, translateState } from "@/lib/i18nHelpers";

interface DashboardData {
  stats: {
    total_users: number;
    total_schemes: number;
    total_central: number;
    total_state: number;
    total_categories: number;
    total_notifications_sent: number;
    total_applications: number;
    active_users_today: number;
  };
  popular_schemes: { scheme_name: string; slug: string; view_count: number; application_count: number; category: string }[];
  category_distribution: { category: string; count: number; percentage: number }[];
  notification_stats: { total: number; read: number; unread: number; read_rate: number };
  monthly_signups: { month: string; count: number }[];
}

export default function AdminPage() {
  const router = useRouter();
  const { language, t } = useLanguage();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");
  const [users, setUsers] = useState<Record<string, unknown>[]>([]);
  const [userSearch, setUserSearch] = useState("");

  // Notification form
  const [notifTitle, setNotifTitle] = useState("");
  const [notifMessage, setNotifMessage] = useState("");
  const [notifSending, setNotifSending] = useState(false);
  const [notifResult, setNotifResult] = useState<{ ok: boolean; text: string } | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      const dashData = await api.getAnalyticsDashboard() as DashboardData;
      setData(dashData);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const stored = localStorage.getItem("user");
    if (!stored) { router.push("/auth/login"); return; }
    const user = JSON.parse(stored);
    if (user.role !== "admin") { router.push("/dashboard"); return; }
    loadDashboard();
  }, [router, loadDashboard]);

  const loadUsers = useCallback(async () => {
    try {
      const result = await api.getAdminUsers(1, userSearch) as { users: Record<string, unknown>[] };
      setUsers(result.users || []);
    } catch (err) {
      console.error(err);
    }
  }, [userSearch]);

  const sendNotification = async () => {
    if (!notifTitle || !notifMessage) return;
    setNotifSending(true);
    try {
      const result = await api.sendAdminNotification({
        title: notifTitle,
        message: notifMessage,
        notification_type: "system",
        priority: "normal",
      }) as { message: string };
      setNotifResult({ ok: true, text: result.message });
      setNotifTitle("");
      setNotifMessage("");
    } catch {
      setNotifResult({ ok: false, text: t("admin.sendFailed", "Failed to send notification") });
    } finally {
      setNotifSending(false);
    }
  };

  useEffect(() => {
    if (activeTab === "users") loadUsers();
  }, [activeTab, loadUsers]);

  if (loading) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center" }}>
        <p>{t("admin.loading", "Loading admin dashboard...")}</p>
      </div>
    );
  }

  const stats = data?.stats;

  return (
    <div>
      <nav className="nav">
        <div className="nav-inner" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <Link href="/" className="nav-logo">
            <span style={{ fontSize: "1.5rem" }}>🏛️</span>
            <span>{t("admin.panelTitle", "Admin Panel")}</span>
          </Link>
          <div className="nav-links" style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
            <Link href="/admin" className="nav-link active">{t("nav.dashboard", "Dashboard")}</Link>
            <Link href="/schemes" className="nav-link">{t("nav.schemes", "Schemes")}</Link>
            <Link href="/dashboard" className="nav-link">{t("nav.userView", "User View")}</Link>
            <LanguageSwitcher />
          </div>
        </div>
      </nav>

      <div className="container page">
        <h1 style={{ marginBottom: "2rem" }}>📊 {t("admin.title", "Admin Dashboard")}</h1>

        {/* Tabs */}
        <div style={{ display: "flex", gap: "0.25rem", marginBottom: "2rem", borderBottom: "2px solid var(--border)" }}>
          {[
            { id: "overview", label: `📊 ${t("admin.tabOverview", "Overview")}` },
            { id: "users", label: `👥 ${t("admin.tabUsers", "Users")}` },
            { id: "notifications", label: `📢 ${t("admin.tabNotifications", "Send Notification")}` },
          ].map((tab) => (
            <button key={tab.id} onClick={() => setActiveTab(tab.id)} className="btn btn-ghost"
              style={{
                borderBottom: activeTab === tab.id ? "2px solid var(--primary)" : "2px solid transparent",
                borderRadius: 0, color: activeTab === tab.id ? "var(--primary)" : "var(--text-muted)",
                fontWeight: activeTab === tab.id ? 700 : 500,
              }}>
              {tab.label}
            </button>
          ))}
        </div>

        {/* Overview Tab */}
        {activeTab === "overview" && stats && (
          <div className="animate-fade-in">
            <div className="grid-stats" style={{ marginBottom: "2rem" }}>
              {[
                { value: stats.total_users, label: t("admin.totalUsers", "Total Users"), icon: "👥" },
                { value: stats.total_schemes, label: t("admin.totalSchemes", "Total Schemes"), icon: "📋" },
                { value: stats.total_central, label: t("admin.centralSchemes", "Central Schemes"), icon: "🏛️" },
                { value: stats.total_state, label: t("admin.stateSchemes", "State Schemes"), icon: "🗺️" },
                { value: stats.total_categories, label: t("admin.categories", "Categories"), icon: "📂" },
                { value: stats.active_users_today, label: t("admin.activeToday", "Active Today"), icon: "🟢" },
                { value: stats.total_applications, label: t("admin.applications", "Applications"), icon: "📝" },
                { value: stats.total_notifications_sent, label: t("admin.notifications", "Notifications"), icon: "🔔" },
              ].map((s, i) => (
                <div key={i} className="stat-card">
                  <div style={{ fontSize: "1.25rem" }}>{s.icon}</div>
                  <div className="stat-value">{formatNumber(s.value, language)}</div>
                  <div className="stat-label">{s.label}</div>
                </div>
              ))}
            </div>

            {/* Popular Schemes */}
            <div className="card" style={{ marginBottom: "2rem" }}>
              <h3 style={{ marginBottom: "1rem" }}>🔥 {t("admin.popularSchemes", "Most Popular Schemes")}</h3>
              <div style={{ overflowX: "auto" }}>
                <table style={{ width: "100%", borderCollapse: "collapse" }}>
                  <thead>
                    <tr style={{ borderBottom: "2px solid var(--border)" }}>
                      <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colRank", "#")}</th>
                      <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colScheme", "Scheme")}</th>
                      <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colCategory", "Category")}</th>
                      <th style={{ textAlign: "right", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colViews", "Views")}</th>
                      <th style={{ textAlign: "right", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colApplications", "Applications")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data?.popular_schemes.slice(0, 10).map((s, i) => (
                      <tr key={i} style={{ borderBottom: "1px solid var(--border)" }}>
                        <td style={{ padding: "0.5rem", fontSize: "0.875rem" }}>{formatNumber(i + 1, language)}</td>
                        <td style={{ padding: "0.5rem", fontSize: "0.875rem" }}>
                          <Link href={`/schemes/${s.slug}`} style={{ color: "var(--primary-light)", textDecoration: "none" }}>
                            {s.scheme_name.substring(0, 60)}
                          </Link>
                        </td>
                        <td style={{ padding: "0.5rem" }}>
                          <span className="badge badge-warning" style={{ fontSize: "0.75rem" }}>
                            {translateCategory((s.category || "").split(",")[0].trim(), t)}
                          </span>
                        </td>
                        <td style={{ padding: "0.5rem", textAlign: "right", fontWeight: 600 }}>{formatNumber(s.view_count, language)}</td>
                        <td style={{ padding: "0.5rem", textAlign: "right", fontWeight: 600 }}>{formatNumber(s.application_count, language)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Category Distribution */}
            <div className="card">
              <h3 style={{ marginBottom: "1rem" }}>📂 {t("admin.categoryDistribution", "Category Distribution")}</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                {data?.category_distribution.slice(0, 10).map((cat, i) => (
                  <div key={i}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.875rem", marginBottom: "0.25rem" }}>
                      <span>{translateCategory(cat.category, t)}</span>
                      <span style={{ color: "var(--text-muted)" }}>
                        {formatNumber(cat.count, language)} ({formatNumber(cat.percentage, language)}%)
                      </span>
                    </div>
                    <div className="progress-bar">
                      <div className="progress-bar-fill eligible" style={{ width: `${Math.min(cat.percentage * 2, 100)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Users Tab */}
        {activeTab === "users" && (
          <div className="animate-fade-in">
            <div style={{ marginBottom: "1.5rem" }}>
              <input className="input" style={{ maxWidth: "400px" }} placeholder={t("admin.searchUsersPlaceholder", "Search users by email...")} value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)} />
            </div>
            <div className="card">
              <table style={{ width: "100%", borderCollapse: "collapse" }}>
                <thead>
                  <tr style={{ borderBottom: "2px solid var(--border)" }}>
                    <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colUser", "User")}</th>
                    <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colRole", "Role")}</th>
                    <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colState", "State")}</th>
                    <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colVerified", "Verified")}</th>
                    <th style={{ textAlign: "left", padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>{t("admin.colJoined", "Joined")}</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid var(--border)" }}>
                      <td style={{ padding: "0.5rem" }}>
                        <div style={{ fontWeight: 600, fontSize: "0.875rem" }}>{u.full_name as string || "—"}</div>
                        <div style={{ fontSize: "0.8125rem", color: "var(--text-muted)" }}>{u.email as string}</div>
                      </td>
                      <td style={{ padding: "0.5rem" }}>
                        <span className={`badge ${u.role === "admin" ? "badge-error" : "badge-primary"}`}>{u.role as string}</span>
                      </td>
                      <td style={{ padding: "0.5rem", fontSize: "0.875rem" }}>
                        {u.state ? translateState(u.state as string, t) : "—"}
                      </td>
                      <td style={{ padding: "0.5rem" }}>{u.is_email_verified ? "✅" : "❌"}</td>
                      <td style={{ padding: "0.5rem", fontSize: "0.8125rem", color: "var(--text-muted)" }}>
                        {u.created_at ? formatDate(u.created_at as string, language) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Send Notification Tab */}
        {activeTab === "notifications" && (
          <div className="animate-fade-in" style={{ maxWidth: "600px" }}>
            <div className="card">
              <h3 style={{ marginBottom: "1.5rem" }}>📢 {t("admin.sendNotifTitle", "Send Notification to All Users")}</h3>
              <div style={{ marginBottom: "1.25rem" }}>
                <label className="label">{t("admin.notifTitleLabel", "Title")}</label>
                <input className="input" placeholder={t("admin.notifTitlePlaceholder", "Notification title")} value={notifTitle} onChange={(e) => setNotifTitle(e.target.value)} />
              </div>
              <div style={{ marginBottom: "1.25rem" }}>
                <label className="label">{t("admin.notifMessageLabel", "Message")}</label>
                <textarea className="input" rows={4} placeholder={t("admin.notifMessagePlaceholder", "Write your notification message...")} value={notifMessage}
                  onChange={(e) => setNotifMessage(e.target.value)}
                  style={{ resize: "vertical" }} />
              </div>
              <button onClick={sendNotification} className="btn btn-primary" disabled={notifSending || !notifTitle || !notifMessage}>
                {notifSending ? t("admin.sending", "Sending...") : t("admin.sendToAllBtn", "Send to All Users")}
              </button>
              {notifResult && (
                <div style={{
                  marginTop: "1rem", padding: "0.75rem", borderRadius: "var(--radius-sm)",
                  background: !notifResult.ok ? "#fef2f2" : "#ecfdf5",
                  color: !notifResult.ok ? "var(--error)" : "var(--success)",
                  fontSize: "0.875rem",
                }}>
                  {notifResult.text}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
