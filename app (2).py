"""
EduTrack 360 — Main Application
Run with:
    streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import bcrypt
import sqlite3
import os
from datetime import datetime

from database import DatabaseManager
from ai_interviewer import EvidenceInterviewer
from portfolio_manager import PortfolioManager

# ═══════════════════════════════════════════════════════════
#  1. PAGE CONFIG & CUSTOM CSS
# ═══════════════════════════════════════════════════════════
st.set_page_config(
    page_title="EduTrack 360",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
/* ── Global ── */
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif !important;
}

/* Dark background */
.stApp { background: #07080d; }

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0e0f18 !important;
    border-right: 1px solid #1e2035;
}
[data-testid="stSidebar"] * { color: #e2e4f0 !important; }

/* Cards */
.et-card {
    background: #13141f;
    border: 1px solid #1e2035;
    border-radius: 14px;
    padding: 22px;
    margin-bottom: 16px;
}

/* Stat card */
.et-stat {
    background: #13141f;
    border: 1px solid #1e2035;
    border-radius: 12px;
    padding: 20px 24px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.et-stat-icon {
    font-size: 28px;
    width: 52px; height: 52px;
    display: flex; align-items: center; justify-content: center;
    border-radius: 12px;
}
.et-stat-val { font-size: 28px; font-weight: 800; }
.et-stat-lbl { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: .07em; color: #5a5d7a; }

/* Badge */
.et-badge {
    display: inline-block;
    border-radius: 20px;
    padding: 3px 12px;
    font-size: 12px;
    font-weight: 600;
}

/* Section headers */
.et-section-title {
    font-size: 24px;
    font-weight: 800;
    color: #e2e4f0;
    margin-bottom: 4px;
}
.et-section-sub {
    font-size: 14px;
    color: #5a5d7a;
    margin-bottom: 28px;
}

/* Pending item row */
.et-pending {
    background: #1a1a25;
    border: 1px solid #f59e0b33;
    border-left: 3px solid #f59e0b;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 8px;
}

/* Approved item */
.et-approved {
    background: #1a1a25;
    border: 1px solid #10b98133;
    border-left: 3px solid #10b981;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 8px;
}

/* Chat bubble */
.et-bubble-ai {
    background: #13141f;
    border: 1px solid #1e2035;
    border-radius: 14px 14px 14px 4px;
    padding: 10px 14px;
    margin: 4px 0;
    font-size: 14px;
    line-height: 1.6;
    max-width: 80%;
    display: inline-block;
}
.et-bubble-user {
    background: #4f8ef7;
    color: white;
    border-radius: 14px 14px 4px 14px;
    padding: 10px 14px;
    margin: 4px 0;
    font-size: 14px;
    line-height: 1.6;
    max-width: 80%;
    display: inline-block;
    float: right;
}

/* Progress bar override */
.stProgress > div > div > div > div {
    background: linear-gradient(90deg, #4f8ef7, #a78bfa) !important;
}

/* Inputs */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div {
    background: #0e0f18 !important;
    border: 1px solid #1e2035 !important;
    border-radius: 8px !important;
    color: #e2e4f0 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background: #0e0f18;
    border-radius: 10px;
    padding: 4px;
    gap: 4px;
    border-bottom: none !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 8px;
    color: #5a5d7a;
    font-weight: 600;
    padding: 8px 16px;
}
.stTabs [aria-selected="true"] {
    background: #1e2035 !important;
    color: #4f8ef7 !important;
}

/* Buttons */
.stButton > button {
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-family: 'Outfit', sans-serif !important;
    transition: all 0.15s !important;
}
.stButton > button[kind="primary"] {
    background: #4f8ef7 !important;
    border: none !important;
}

/* Divider */
hr { border-color: #1e2035 !important; }

/* Hide Streamlit branding */
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
#  2. SYSTEM INIT
# ═══════════════════════════════════════════════════════════
@st.cache_resource
def init_system():
    db = DatabaseManager("school_portal.db")

    # ── Add your Groq API keys here ──
    GROQ_KEYS = [
        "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",
        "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",
    ]
    valid_keys = [k for k in GROQ_KEYS if k.startswith("gsk_")]

    # DB maintenance
    with db._get_connection() as conn:
        cols = [c[1] for c in conn.execute("PRAGMA table_info(activities)").fetchall()]
        for col, typ in [("file_path","TEXT"), ("grade_section","TEXT"), ("status","TEXT DEFAULT 'pending'")]:
            if col not in cols:
                conn.execute(f"ALTER TABLE activities ADD COLUMN {col} {typ}")
        conn.commit()

    ai  = EvidenceInterviewer(valid_keys) if valid_keys else None
    pfm = PortfolioManager()
    return db, ai, pfm


db, ai_core, pf_manager = init_system()


# ═══════════════════════════════════════════════════════════
#  3. SESSION STATE
# ═══════════════════════════════════════════════════════════
DEFAULTS = dict(
    logged_in=False, user=None, role=None, name="",
    chat_history=[], interview_counter=-1,
    interview_complete=False, pending_project=None,
    roadmap_chat=[], hobbies_set=False,
    event_grade_context="Grade 9",
)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ═══════════════════════════════════════════════════════════
#  4. AUTHENTICATION
# ═══════════════════════════════════════════════════════════
def render_login():
    _, col, _ = st.columns([1, 1.4, 1])
    with col:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div style='text-align:center; margin-bottom:32px;'>
            <div style='font-size:52px;'>🎓</div>
            <h1 style='font-size:32px; font-weight:800; color:#e2e4f0; margin:8px 0 4px;'>EduTrack 360</h1>
            <p style='color:#5a5d7a; font-size:15px;'>Intelligent Academic Platform</p>
        </div>
        """, unsafe_allow_html=True)

        with st.container():
            st.markdown('<div class="et-card">', unsafe_allow_html=True)
            sid = st.text_input("User ID", placeholder="Enter your ID")
            pwd = st.text_input("Password", type="password", placeholder="••••••••")
            if st.button("Sign In →", type="primary", use_container_width=True):
                user_data = db.verify_login(sid, pwd)
                if user_data:
                    st.session_state.update(
                        logged_in=True, user=sid,
                        role=user_data["role"], name=user_data["name"],
                    )
                    st.rerun()
                else:
                    st.error("Invalid ID or password.")
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("""
        <div style='text-align:center; margin-top:16px; font-size:12px; color:#3a3d58;'>
            Default admin: <code>admin</code> / <code>admin123</code>
        </div>
        """, unsafe_allow_html=True)


if not st.session_state.logged_in:
    render_login()
    st.stop()


# ═══════════════════════════════════════════════════════════
#  5. SIDEBAR
# ═══════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(f"""
    <div style='padding:8px 0 20px;'>
        <div style='font-size:20px; font-weight:800; color:#e2e4f0;'>EduTrack <span style='color:#4f8ef7;'>360</span></div>
        <div style='font-size:11px; color:#5a5d7a; margin-top:2px;'>INTELLIGENT ACADEMIC PLATFORM</div>
    </div>
    <div style='background:#1e2035; border-radius:10px; padding:14px; margin-bottom:20px;'>
        <div style='font-weight:700; font-size:15px; color:#e2e4f0;'>{st.session_state.name}</div>
        <div style='font-size:12px; color:{"#f59e0b" if st.session_state.role == "Admin" else "#10b981"}; font-weight:600; margin-top:3px;'>
            {"👑 " if st.session_state.role == "Admin" else "🎓 "}{st.session_state.role}
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()
    if st.button("🚪  Sign Out", use_container_width=True):
        st.session_state.clear()
        st.rerun()


# ═══════════════════════════════════════════════════════════
#  6. ADMIN DASHBOARD
# ═══════════════════════════════════════════════════════════
if st.session_state.role == "Admin":

    st.markdown('<div class="et-section-title">👑 Admin Command Center</div>', unsafe_allow_html=True)
    st.markdown('<div class="et-section-sub">Manage students, grades, portfolios, and AI insights</div>', unsafe_allow_html=True)

    # Quick stats
    with db._get_connection() as conn:
        students_df = pd.read_sql("SELECT student_id, name FROM users WHERE role='Student'", conn)
        total_grades = pd.read_sql("SELECT COUNT(*) AS c FROM grades", conn).iloc[0]["c"]
        total_acts   = pd.read_sql("SELECT COUNT(*) AS c FROM activities", conn).iloc[0]["c"]
        pending_cnt  = pd.read_sql("SELECT COUNT(*) AS c FROM activities WHERE status='pending'", conn).iloc[0]["c"]

    c1, c2, c3, c4 = st.columns(4)
    for col, icon, label, val, color, bg in [
        (c1, "👥", "Students",       len(students_df),  "#4f8ef7", "#4f8ef718"),
        (c2, "📚", "Grade Entries",  total_grades,      "#10b981", "#10b98118"),
        (c3, "📂", "Portfolio Items",total_acts,        "#a78bfa", "#a78bfa18"),
        (c4, "⏳", "Pending Review", pending_cnt,       "#f59e0b", "#f59e0b18"),
    ]:
        with col:
            st.markdown(f"""
            <div class="et-stat">
                <div class="et-stat-icon" style="background:{bg}; border:1px solid {color}33;">{icon}</div>
                <div>
                    <div class="et-stat-val" style="color:{color};">{val}</div>
                    <div class="et-stat-lbl">{label}</div>
                </div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Tabs
    t_records, t_users, t_tagging, t_bulk, t_audit, t_gallery, t_insight = st.tabs([
        "📊 Academic Records",
        "👥 User Management",
        "🏷️ Mass Event Tagging",
        "📤 Bulk Import",
        "🛡️ Evidence Audit",
        "🖼️ Gallery",
        "🔭 AI Insights",
    ])

    # ── TAB 1: Academic Records ─────────────────────────────
    with t_records:
        st.subheader("Academic Record Management")

        if students_df.empty:
            st.info("No students registered yet.")
        else:
            target = st.selectbox(
                "Select Student",
                options=students_df["student_id"],
                format_func=lambda x: f"{x}  —  {students_df[students_df['student_id']==x]['name'].values[0]}",
            )

            with st.form("grade_entry", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                year    = c1.number_input("Year", 2020, 2030, datetime.now().year)
                term    = c2.selectbox("Term", ["Term 1", "Term 2", "Term 3", "Term 4"])
                subject = c3.text_input("Subject")
                mark    = st.slider("Mark (%)", 0, 100, 75)
                if st.form_submit_button("💾 Save Grade", type="primary"):
                    if subject:
                        db.update_grade(target, int(year), term, subject, mark)
                        st.success("Grade saved!")
                    else:
                        st.error("Please enter a subject name.")

            g_df, _ = db.get_student_profile(target)
            if not g_df.empty:
                st.divider()
                term_order = ["Term 1","Term 2","Term 3","Term 4"]
                g_df["term"] = pd.Categorical(g_df["term"], categories=term_order, ordered=True)
                g_df = g_df.sort_values(["year","term"])
                g_df["period"] = g_df["year"].astype(str) + " · " + g_df["term"].astype(str)

                fig = px.line(
                    g_df, x="period", y="mark", color="subject", markers=True,
                    title=f"Performance History — {target}",
                    template="plotly_dark",
                    color_discrete_sequence=["#4f8ef7","#10b981","#a78bfa","#f59e0b","#f43f5e"],
                )
                fig.update_layout(
                    paper_bgcolor="#13141f", plot_bgcolor="#0e0f18",
                    font_family="Outfit", font_color="#e2e4f0",
                    xaxis=dict(gridcolor="#1e2035"), yaxis=dict(gridcolor="#1e2035", range=[0,105]),
                )
                fig.add_hline(y=50, line_dash="dash", line_color="#f43f5e88", annotation_text="Pass Mark")
                st.plotly_chart(fig, use_container_width=True)

            st.divider()
            excel_data = db.export_to_excel()
            st.download_button(
                "📥 Export Full Database (Excel)",
                data=excel_data,
                file_name=f"edutrack360_backup_{datetime.now().strftime('%Y%m%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

    # ── TAB 2: User Management ──────────────────────────────
    with t_users:
        st.subheader("User Management Center")
        col_create, col_roster = st.columns([1, 2])

        with col_create:
            st.markdown("#### ➕ Create Account")
            with st.form("new_user_form", clear_on_submit=True):
                new_id   = st.text_input("User ID", placeholder="e.g. S003")
                new_name = st.text_input("Full Name")
                new_pw   = st.text_input("Initial Password", type="password")
                new_role = st.selectbox("Role", ["Student", "Admin"])
                if st.form_submit_button("Register User", type="primary", use_container_width=True):
                    if new_id and new_name and new_pw:
                        ok, msg = db.create_user(new_id, new_name, new_pw, new_role)
                        if ok: st.success(msg); st.rerun()
                        else:  st.error(msg)
                    else:
                        st.warning("All fields are required.")

        with col_roster:
            st.markdown("#### 📋 System Roster")
            users_df, _, _ = db.get_all_data_for_export()
            search = st.text_input("🔍 Search by name or ID", placeholder="Type to filter…")
            if search:
                users_df = users_df[
                    users_df["name"].str.contains(search, case=False) |
                    users_df["student_id"].str.contains(search, case=False)
                ]

            for _, row in users_df.iterrows():
                with st.container():
                    color = "#f59e0b" if row["role"] == "Admin" else "#10b981"
                    st.markdown(f"""
                    <div class="et-card" style="margin-bottom:8px; padding:14px 18px;">
                        <div style="display:flex; align-items:center; justify-content:space-between;">
                            <div>
                                <span style="font-weight:700; font-size:14px;">{row['name']}</span>
                                <span style="color:#5a5d7a; font-size:12px; margin-left:10px;">{row['student_id']}</span>
                            </div>
                            <span class="et-badge" style="background:{color}22; color:{color}; border:1px solid {color}44;">
                                {row['role']}
                            </span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    ca, cb, cc = st.columns([2, 1, 1])
                    new_pw_val = ca.text_input("New password", type="password", key=f"pw_{row['student_id']}", label_visibility="collapsed", placeholder="New password…")
                    if cb.button("Reset PW", key=f"reset_{row['student_id']}"):
                        if new_pw_val:
                            ok, m = db.reset_password(row["student_id"], new_pw_val)
                            st.success(m) if ok else st.error(m)
                    if cc.button("🗑️ Delete", key=f"del_{row['student_id']}"):
                        if row["student_id"] != st.session_state.user:
                            db.delete_user(row["student_id"])
                            st.rerun()
                        else:
                            st.error("Cannot delete your own account.")

    # ── TAB 3: Mass Event Tagging ───────────────────────────
    with t_tagging:
        st.subheader("Mass Event Portfolio Sync")
        st.info("Tag multiple students in one event to auto-populate their portfolios.")

        with st.form("event_sync"):
            e_title    = st.text_input("Event Name", placeholder="e.g. Annual Sports Meet 2025")
            e_desc     = st.text_area("Official Description / Achievement")
            e_skills   = st.text_input("Skills (comma-separated)", placeholder="Leadership, Teamwork")
            e_grade    = st.text_input("Academic Grade / Batch", placeholder="Grade 10")
            selected   = st.multiselect(
                "Students Involved",
                options=students_df["student_id"],
                format_func=lambda x: f"{x} — {students_df[students_df['student_id']==x]['name'].values[0]}" if not students_df.empty else x,
            )
            if st.form_submit_button("🚀 Sync to Portfolios", type="primary", use_container_width=True):
                if e_title and selected:
                    for sid in selected:
                        db.save_activity(sid, e_title, e_desc, e_skills)
                        db.set_activity_grade(sid, e_title, e_grade)
                    st.success(f"Portfolios updated for {len(selected)} student(s)!")
                else:
                    st.error("Provide an event title and select at least one student.")

    # ── TAB 4: Bulk Import ──────────────────────────────────
    with t_bulk:
        st.subheader("Bulk Data Import")
        col_u, col_g = st.columns(2)

        with col_u:
            st.markdown("**👥 Bulk User Import**")
            st.caption("`CSV headers:` student_id, password, role, name")
            u_file = st.file_uploader("Upload Users CSV", type="csv", key="bulk_u")
            if u_file and st.button("Confirm User Import", key="conf_u"):
                df = pd.read_csv(u_file)
                count = 0
                for _, r in df.iterrows():
                    ok, _ = db.create_user(str(r["student_id"]), str(r["name"]), str(r["password"]), str(r["role"]))
                    if ok: count += 1
                st.success(f"Imported {count} user(s)!")

        with col_g:
            st.markdown("**📈 Bulk Grade Import**")
            st.caption("`CSV headers:` student_id, year, term, subject, mark")
            g_file = st.file_uploader("Upload Grades CSV", type="csv", key="bulk_g")
            if g_file and st.button("Confirm Grade Import", key="conf_g"):
                df = pd.read_csv(g_file)
                for _, r in df.iterrows():
                    db.update_grade(str(r["student_id"]), int(r["year"]), str(r["term"]), str(r["subject"]), int(r["mark"]))
                st.success(f"Imported {len(df)} grade record(s)!")

    # ── TAB 5: Evidence Audit ───────────────────────────────
    with t_audit:
        st.subheader("Evidence Verification Queue")
        with db._get_connection() as conn:
            pending = pd.read_sql("SELECT * FROM activities WHERE status='pending' ORDER BY date DESC", conn)

        if pending.empty:
            st.markdown("""
            <div style='text-align:center; padding:60px; color:#10b981;'>
                <div style='font-size:52px;'>✅</div>
                <div style='font-size:18px; font-weight:700; margin-top:12px;'>Queue Clear!</div>
                <div style='color:#5a5d7a; margin-top:6px;'>No pending evidence to review.</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for _, r in pending.iterrows():
                with st.container():
                    st.markdown(f"""
                    <div class="et-pending">
                        <strong>{r['student_id']}</strong> — {r['title']}
                        <span style='float:right; font-size:12px; color:#5a5d7a;'>{r['date']}</span>
                        <br><span style='color:#e2e4f0; font-size:13px;'>{r['summary']}</span>
                        <br><span style='color:#a78bfa; font-size:12px;'>Skills: {r['skills']}</span>
                    </div>
                    """, unsafe_allow_html=True)

                    if r.get("file_path") and os.path.exists(str(r["file_path"])):
                        st.image(r["file_path"], width=200)
                    else:
                        st.caption("No image evidence attached.")

                    ca, cb = st.columns(2)
                    if ca.button("✅ Approve", key=f"app_{r['id']}"):
                        db.update_activity_status(r["id"], "approved")
                        st.rerun()
                    if cb.button("🗑️ Reject", key=f"rej_{r['id']}"):
                        db.delete_activity(r["id"])
                        st.rerun()

    # ── TAB 6: Gallery ──────────────────────────────────────
    with t_gallery:
        st.subheader("Approved Achievement Gallery")
        with db._get_connection() as conn:
            approved = pd.read_sql("SELECT * FROM activities WHERE status='approved' ORDER BY date DESC", conn)

        if approved.empty:
            st.info("No approved entries yet. Approve items in the Evidence Audit tab.")
        else:
            cols = st.columns(2)
            for i, (_, r) in enumerate(approved.iterrows()):
                with cols[i % 2]:
                    st.markdown(f"""
                    <div class="et-approved">
                        <strong>{r['student_id']}</strong>
                        <span style='float:right; font-size:11px; color:#5a5d7a;'>{r['date']}</span>
                        <br><span style='font-size:15px; font-weight:700; color:#e2e4f0;'>{r['title']}</span>
                        <br><span style='font-size:12px; color:#a78bfa;'>{r.get('grade_section','')}</span>
                        <br><span style='font-size:13px; color:#c4c6d6; margin-top:4px; display:block;'>{r['summary']}</span>
                    </div>
                    """, unsafe_allow_html=True)
                    if r.get("file_path") and os.path.exists(str(r["file_path"])):
                        st.image(r["file_path"], use_container_width=True)

    # ── TAB 7: AI Insights ──────────────────────────────────
    with t_insight:
        st.subheader("🔭 AI Student Insights")
        st.info("AI-generated administrative perspective on individual students.")

        if students_df.empty:
            st.warning("No students registered yet.")
        elif ai_core is None:
            st.error("AI engine not configured. Add valid Groq API keys in app.py.")
        else:
            target_ins = st.selectbox(
                "Select Student to Analyse",
                options=students_df["student_id"],
                key="insight_sel",
                format_func=lambda x: f"{x} — {students_df[students_df['student_id']==x]['name'].values[0]}",
            )
            if st.button("🔭 Generate Administrative Insight", type="primary"):
                g_data, a_data = db.get_student_profile(target_ins)
                with st.spinner("AI is analysing student potential…"):
                    analysis = ai_core.get_career_roadmap(g_data, a_data, "ADMIN_MODE")

                st.divider()
                st.markdown(f"""
                <div class="et-card">
                    <div style="color:#e2e4f0; font-size:14px; line-height:1.9; white-space:pre-wrap;">{analysis}</div>
                </div>
                """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════
#  7. STUDENT PORTAL
# ═══════════════════════════════════════════════════════════
else:
    st.markdown(f'<div class="et-section-title">🎓 {st.session_state.name}\'s Portal</div>', unsafe_allow_html=True)
    st.markdown('<div class="et-section-sub">Your academic journey, portfolio, and career path — all in one place</div>', unsafe_allow_html=True)

    t_port, t_ai, t_career = st.tabs([
        "📂 My Portfolio",
        "💬 AI Achievement Journalist",
        "🤖 Career Mentor",
    ])

    uid = st.session_state.user
    g_data, a_data = db.get_student_profile(uid)

    GRADES = ["Grade 1","Grade 2","Grade 3","Grade 4","Grade 5","Grade 6",
              "Grade 7","Grade 8","Grade 9","Grade 10","Grade 11","Grade 12","University"]

    # ── Portfolio ───────────────────────────────────────────
    with t_port:
        col_list, col_form = st.columns([2, 1])

        with col_form:
            st.markdown("#### 📝 Add Achievement")
            with st.form("manual_entry", clear_on_submit=True):
                m_title  = st.text_input("Project Title *", placeholder="e.g. Science Fair Winner")
                m_grade  = st.selectbox("Grade Level", GRADES, index=10)
                m_skills = st.text_input("Skills", placeholder="e.g. Leadership, Coding")
                m_desc   = st.text_area("Summary", placeholder="Describe your achievement…", height=110)
                m_img    = st.file_uploader("Evidence Image (optional)", type=["jpg","jpeg","png"])

                if st.form_submit_button("➕ Save Achievement", type="primary", use_container_width=True):
                    if m_title:
                        path = pf_manager.save_evidence(uid, m_img) if m_img else None
                        db.save_activity(uid, m_title, m_desc, m_skills, path)
                        db.set_activity_grade(uid, m_title, m_grade)
                        st.success("Achievement saved! Pending admin review.")
                        st.rerun()
                    else:
                        st.error("Title is required.")

        with col_list:
            st.markdown("#### 📂 Your Portfolio")

            # Export button
            if not a_data.empty:
                approved_count = len(a_data[a_data["status"] == "approved"])
                st.caption(f"{len(a_data)} total items · {approved_count} approved")

            _, a_fresh = db.get_student_profile(uid)
            if a_fresh.empty:
                st.markdown("""
                <div style='text-align:center; padding:40px; color:#5a5d7a;'>
                    <div style='font-size:40px;'>📂</div>
                    <div style='margin-top:8px;'>No achievements yet. Add your first one!</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                for _, row in a_fresh.iterrows():
                    status_color = "#10b981" if row["status"] == "approved" else "#f59e0b"
                    status_label = "✓ Approved" if row["status"] == "approved" else "⏳ Pending"

                    with st.container():
                        st.markdown(f"""
                        <div class="et-card" style="padding:16px 18px;">
                            <div style="display:flex; align-items:center; justify-content:space-between;">
                                <span style="font-weight:700; font-size:15px; color:#e2e4f0;">{row['title']}</span>
                                <span class="et-badge" style="background:{status_color}22; color:{status_color}; border:1px solid {status_color}44; font-size:11px;">
                                    {status_label}
                                </span>
                            </div>
                            <div style="font-size:12px; color:#5a5d7a; margin:4px 0 8px;">
                                {row.get('grade_section','N/A')} · {row['date']}
                            </div>
                            <div style="font-size:13px; color:#c4c6d6; line-height:1.5;">{row['summary']}</div>
                            <div style="font-size:12px; color:#a78bfa; margin-top:6px;">Skills: {row['skills']}</div>
                        </div>
                        """, unsafe_allow_html=True)

                        if row.get("file_path") and os.path.exists(str(row["file_path"])):
                            st.image(row["file_path"], width=260)

                        if st.button("🗑️ Delete", key=f"del_act_{row['id']}"):
                            db.delete_activity(row["id"])
                            st.rerun()
                        st.markdown("---")

    # ── AI Journalist ───────────────────────────────────────
    with t_ai:
        col_h, col_r = st.columns([3,1])
        col_h.markdown("#### 💬 Achievement Journalist")
        if col_r.button("🔄 New Interview"):
            st.session_state.update(
                interview_complete=False, chat_history=[],
                interview_counter=-1, pending_project=None,
            )
            st.rerun()

        if ai_core is None:
            st.error("AI engine not configured. Add valid Groq API keys in app.py.")
            st.stop()

        # Phase A: grade selection
        if st.session_state.interview_counter == -1:
            st.session_state.event_grade_context = st.selectbox(
                "Which grade does this achievement belong to?", GRADES, index=10
            )
            st.info("💡 Start below by briefly describing your achievement.")

        # Show history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # Phase B: active interview
        if not st.session_state.interview_complete:
            progress_val = min((st.session_state.interview_counter + 2) / 6, 1.0)
            st.progress(progress_val, text=f"Interview depth: {int(progress_val*100)}%")

            if prompt := st.chat_input("Tell me about your achievement…"):
                st.session_state.interview_counter += 1
                st.session_state.chat_history.append({"role":"user","content":prompt})

                with st.spinner("Journalist is typing…"):
                    response = ai_core.get_ai_response(
                        prompt,
                        st.session_state.chat_history,
                        st.session_state.interview_counter,
                    )

                st.session_state.chat_history.append({"role":"assistant","content":response})

                if "SAVE_DATA" in response:
                    try:
                        raw = response.split("SAVE_DATA")[1].strip(": ").split("|")
                        st.session_state.pending_project = {
                            "grade":   st.session_state.event_grade_context,
                            "title":   raw[1].strip(),
                            "skills":  raw[2].strip(),
                            "summary": raw[3].strip(),
                        }
                        st.session_state.interview_complete = True
                    except Exception:
                        st.error("AI format error. Please reply once more.")

                st.rerun()

        # Phase C: confirm + upload
        else:
            proj = st.session_state.pending_project
            st.success("📝 Interview Complete! Review your report below.")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"""
                <div class="et-card">
                    <div style="font-size:12px; color:#5a5d7a; margin-bottom:4px;">PROJECT</div>
                    <div style="font-size:18px; font-weight:800; color:#e2e4f0;">{proj['title']}</div>
                    <div style="font-size:12px; color:#a78bfa; margin:6px 0;">{proj['grade']}</div>
                    <div style="font-size:13px; color:#c4c6d6; line-height:1.6;">{proj['summary']}</div>
                    <div style="font-size:12px; color:#10b981; margin-top:10px;">Skills: {proj['skills']}</div>
                </div>
                """, unsafe_allow_html=True)

            with c2:
                with st.form("finalize_ai"):
                    up_img = st.file_uploader("Upload Evidence Image (mandatory)", type=["jpg","png","jpeg"])
                    if st.form_submit_button("🚀 Finalise & Save to Portfolio", type="primary", use_container_width=True):
                        if up_img:
                            path = pf_manager.save_evidence(uid, up_img)
                            db.save_activity(uid, proj["title"], proj["summary"], proj["skills"], path)
                            db.set_activity_grade(uid, proj["title"], proj["grade"])
                            st.session_state.update(
                                interview_complete=False, chat_history=[],
                                interview_counter=-1, pending_project=None,
                            )
                            st.success("Saved! Check your portfolio.")
                            st.rerun()
                        else:
                            st.error("Please upload an image as evidence.")

    # ── Career Mentor ───────────────────────────────────────
    with t_career:
        st.markdown("#### 🤖 Career Mentor")

        if ai_core is None:
            st.error("AI engine not configured. Add valid Groq API keys in app.py.")
            st.stop()

        if not st.session_state.hobbies_set:
            with st.form("hobbies_form"):
                h = st.text_area(
                    "Tell the AI your hobbies and dream careers",
                    placeholder="e.g. I love coding, robotics, and want to work in AI or game development…",
                    height=110,
                )
                if st.form_submit_button("🚀 Initialise Mentor", type="primary"):
                    if h.strip():
                        intro = ai_core.get_career_roadmap(
                            g_data, a_data,
                            f"Student just introduced themselves. Hobbies/Goals: {h}. "
                            "Give a warm 2-sentence welcome and one specific career suggestion based on their interests and grades."
                        )
                        st.session_state.update(
                            hobbies_set=True,
                            roadmap_chat=[{"role":"assistant","content":intro}],
                        )
                        st.rerun()
                    else:
                        st.warning("Please enter at least a few words about yourself.")
        else:
            for msg in st.session_state.roadmap_chat:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            if q := st.chat_input("Ask about your career path…"):
                st.session_state.roadmap_chat.append({"role":"user","content":q})
                with st.spinner("Mentor is thinking…"):
                    answer = ai_core.get_career_roadmap(g_data, a_data, q)
                st.session_state.roadmap_chat.append({"role":"assistant","content":answer})
                st.rerun()

            if st.button("🔄 Reset Mentor"):
                st.session_state.update(hobbies_set=False, roadmap_chat=[])
                st.rerun()
