import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

print("=" * 65)
print("🚀 Starting KSRCT AI Question Paper & Evaluation System...")
print("⏳ Initializing dependencies (takes ~15-20s on first load)...")
print("=" * 65)

import os
import gradio as gr
import traceback
from datetime import datetime

from src.config import Config
from src.database import init_db, authenticate_user, register_user, save_paper, get_user_papers, get_paper_by_id
from src.document_processor import DocumentProcessor
from src.graph import WorkflowManager
from src.exports.exporter import ExporterAgent
from src.analytics import OBEAnalytics

# Initialize DB and setup directories
print("📦 Setting up databases and directories...")
Config.setup_dirs()
init_db()

print("🤖 Initializing AI workflows and document processors...")
doc_processor = DocumentProcessor()
workflow = WorkflowManager()
print("✅ Core systems ready. Building Gradio UI...")

# Reference Format Template for Standard University autonomous OBE pattern
STANDARD_REFERENCE_FORMAT = """
K.S. Rangasamy College of Technology Autonomous Outcome-Based Education (OBE) Format:
- Registration Number block at top right.
- College Header: K.S. RANGASAMY COLLEGE OF TECHNOLOGY, TIRUCHENGODE-637215 (An Autonomous Institution, Affiliated to Anna University, Chennai) with Department Header (e.g. CSE).
- Assessment Title: Continuous Assessment Test I (or specified test).
- Metadata Grid: Programme & Branch, Semester, Course Code & Name, Date, Maximum Marks (60), Duration (2:00 Hrs).
- PART A (Answer ALL questions) (10x2=20 Marks): 10 compulsory questions (Q1 to Q10) with Blooms Level (Re/Un/Ap), CO, PO (1, 1,2, 2), Marks (2).
- PART B (Answer ALL questions) (4x10=40 Marks): 4 questions with internal choice 'OR' (Q11 a/b OR Q11 b, Q12 a/b, Q13 a/b, Q14 a/b [10 Marks each]) with Blooms Level, CO, PO, Marks. Subdivisions like i) 5M, ii) 5M supported.
- Revised Bloom's Taxonomy Summary Table (Remember, Understand, Apply, Total 100).
- Course Outcomes (CO) Summary Table (strictly for the selected COs, e.g., CO1: Description, CO2: Description).
- Signatures: Course Instructor | Course Coordinator | Module Coordinator | HoD / CSE.
"""

custom_css = """
/* ========================================================
   MODERN CYBER SLATE & EMERALD / TEAL FACULTY PORTAL STYLING
   ======================================================== */
:root {
    --primary-gradient: linear-gradient(135deg, #10b981 0%, #059669 50%, #047857 100%);
    --accent-cyan: #2dd4bf;
    --accent-emerald: #10b981;
    --accent-mint: #6ee7b7;
    --card-bg-3d: linear-gradient(145deg, rgba(16, 26, 23, 0.88) 0%, rgba(9, 16, 14, 0.96) 100%);
    --card-border-3d: 1px solid rgba(16, 185, 129, 0.25);
    --shadow-3d-deep: 0 16px 36px -6px rgba(0, 0, 0, 0.75), 0 0 0 1px rgba(255, 255, 255, 0.05), inset 0 1px 1px rgba(255, 255, 255, 0.1);
    --shadow-3d-lift: 0 20px 40px -8px rgba(16, 185, 129, 0.35), 0 0 0 1px rgba(45, 212, 191, 0.4), inset 0 1px 2px rgba(255, 255, 255, 0.2);
}

html, body {
    width: 100% !important;
    min-width: 100% !important;
    margin: 0 !important;
    padding: 0 !important;
}

body, .gradio-container {
    font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
    background: radial-gradient(circle at 50% 0%, #0d211d 0%, #071310 55%, #030807 100%) !important;
    color: #f0fdf4 !important;
}

.gradio-container {
    width: 96% !important;
    max-width: 1440px !important;
    min-width: 1200px !important;
    margin: 0 auto !important;
    padding: 20px !important;
    box-sizing: border-box !important;
}

/* Ensure all tabs and dashboard containers take full 100% width and consistent height */
.tabs, .tabitem, div[data-testid="block"], .gr-panel, #dashboard_container, .gr-row, .gr-column {
    width: 100% !important;
    box-sizing: border-box !important;
}

.tabitem {
    min-height: 720px !important;
    width: 100% !important;
}

.tab-nav, div[role="tablist"] {
    display: flex !important;
    flex-wrap: nowrap !important;
    width: 100% !important;
    justify-content: flex-start !important;
    gap: 8px !important;
    border-bottom: 2px solid rgba(16, 185, 129, 0.4) !important;
    margin-bottom: 24px !important;
    padding-bottom: 4px !important;
    background: transparent !important;
}

/* --- 3D INSTITUTIONAL HEADER BANNER --- */
.college-header-card {
    text-align: center;
    padding: 26px 24px;
    background: linear-gradient(145deg, #05261f 0%, #064e3b 45%, #047857 100%) !important;
    color: #ffffff !important;
    border-radius: 18px;
    box-shadow: 0 20px 40px -10px rgba(0, 0, 0, 0.85), 0 0 30px rgba(16, 185, 129, 0.3), inset 0 1px 2px rgba(255, 255, 255, 0.3) !important;
    border: 1px solid rgba(52, 211, 153, 0.45) !important;
    margin-bottom: 22px;
    position: relative;
    overflow: hidden;
    transition: transform 0.4s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.4s ease;
    width: 100% !important;
    box-sizing: border-box !important;
}

.college-header-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 24px 48px -8px rgba(0, 0, 0, 0.9), 0 0 35px rgba(16, 185, 129, 0.45), inset 0 1px 2px rgba(255, 255, 255, 0.4) !important;
}

.college-title {
    font-size: 27px !important;
    font-weight: 900 !important;
    letter-spacing: 1px;
    color: #ffffff !important;
    text-transform: uppercase;
    margin-bottom: 5px;
    text-shadow: 0 3px 10px rgba(0, 0, 0, 0.9), 0 0 20px rgba(16, 185, 129, 0.45);
}

.college-sub {
    font-size: 15px !important;
    font-weight: 700 !important;
    color: #6ee7b7 !important;
    letter-spacing: 0.8px;
    margin-bottom: 5px;
    text-shadow: 0 2px 4px rgba(0, 0, 0, 0.6);
}

.college-affil {
    font-size: 13.5px !important;
    font-weight: 500 !important;
    color: #d1fae5 !important;
    margin-bottom: 14px;
    font-style: italic;
    opacity: 0.95;
}

.system-badge {
    display: inline-block;
    background: linear-gradient(135deg, rgba(45, 212, 191, 0.25) 0%, rgba(16, 185, 129, 0.35) 100%) !important;
    backdrop-filter: blur(12px);
    padding: 7px 24px;
    border-radius: 9999px;
    font-size: 14px !important;
    font-weight: 700 !important;
    color: #ffffff !important;
    border: 1px solid rgba(110, 231, 183, 0.6) !important;
    box-shadow: 0 4px 15px rgba(16, 185, 129, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.4);
    letter-spacing: 0.3px;
}

/* --- 3D CARDS & CONTAINERS --- */
.auth-card, .section-card, .gr-panel, div[data-testid="block"] {
    background: var(--card-bg-3d) !important;
    border-radius: 16px !important;
    border: 1px solid rgba(16, 185, 129, 0.15) !important;
    box-shadow: var(--shadow-3d-deep) !important;
    transition: transform 0.25s ease, box-shadow 0.25s ease !important;
}

.auth-card {
    max-width: 520px;
    margin: 24px auto;
    padding: 32px;
    border: 1px solid rgba(16, 185, 129, 0.35) !important;
}

.auth-card h3 {
    color: #34d399 !important;
    font-size: 22px !important;
    font-weight: 800 !important;
    margin-bottom: 8px !important;
    text-shadow: 0 2px 6px rgba(0, 0, 0, 0.6);
}

.auth-card p, .auth-card span {
    color: #cbd5e1 !important;
    font-size: 14px !important;
}

/* --- 3D DEMO HINT BOX --- */
.demo-hint-box {
    background: linear-gradient(135deg, rgba(6, 78, 59, 0.6) 0%, rgba(4, 120, 87, 0.35) 100%) !important;
    border: 1px solid #10b981 !important;
    color: #a7f3d0 !important;
    padding: 12px 16px;
    border-radius: 10px;
    font-size: 13.5px;
    font-weight: 500;
    margin-bottom: 18px;
    box-shadow: 0 4px 12px rgba(6, 78, 59, 0.3), inset 0 1px 1px rgba(255, 255, 255, 0.15);
}

.demo-hint-box b {
    color: #34d399 !important;
}

.demo-hint-box code {
    background: #022c22 !important;
    color: #6ee7b7 !important;
    padding: 3px 7px;
    border-radius: 5px;
    font-weight: 700;
    border: 1px solid rgba(16, 185, 129, 0.4);
}

/* --- CLEAN SYMMETRICAL FACULTY STATUS BADGE --- */
.no-card-style, 
.no-card-style div, 
.no-card-style[data-testid="block"],
#faculty_badge_col, 
#faculty_badge_col div[data-testid="block"] {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}

#faculty_badge_col {
    display: flex !important;
    justify-content: flex-end !important;
    align-items: center !important;
}

.faculty-badge, #faculty_status_badge, #faculty_status_badge > div {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    background: linear-gradient(135deg, #11231e 0%, #081410 100%) !important;
    color: #34d399 !important;
    padding: 6px 18px !important;
    border-radius: 9999px !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    border: 1px solid rgba(52, 211, 153, 0.5) !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.2) !important;
    width: fit-content !important;
    max-width: fit-content !important;
    margin: 0 0 0 auto !important;
    box-sizing: border-box !important;
}

.faculty-badge p, .faculty-badge span, #faculty_status_badge p, #faculty_status_badge span {
    color: #34d399 !important;
    margin: 0 !important;
    padding: 0 !important;
    font-size: 13px !important;
    white-space: nowrap !important;
}

/* --- 3D TACTILE BUTTONS --- */
button.primary, button.gr-button-primary {
    background: linear-gradient(135deg, #10b981 0%, #059669 60%, #047857 100%) !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    letter-spacing: 0.4px;
    border-radius: 12px !important;
    border: 1px solid rgba(167, 243, 208, 0.4) !important;
    box-shadow: 0 6px 20px -2px rgba(16, 185, 129, 0.6), 0 2px 4px rgba(0, 0, 0, 0.3), inset 0 1px 1px rgba(255, 255, 255, 0.4) !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
    cursor: pointer !important;
}

button.primary:hover, button.gr-button-primary:hover {
    background: linear-gradient(135deg, #34d399 0%, #10b981 60%, #059669 100%) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 10px 26px -2px rgba(16, 185, 129, 0.8), 0 0 15px rgba(45, 212, 191, 0.4), inset 0 1px 2px rgba(255, 255, 255, 0.5) !important;
}

button.primary:active, button.gr-button-primary:active {
    transform: translateY(2px) !important;
    box-shadow: 0 2px 8px rgba(16, 185, 129, 0.5), inset 0 2px 4px rgba(0, 0, 0, 0.3) !important;
}

button.secondary, button.gr-button-secondary {
    background: linear-gradient(135deg, #12211c 0%, #081310 100%) !important;
    color: #a7f3d0 !important;
    font-weight: 600 !important;
    border-radius: 12px !important;
    border: 1px solid rgba(52, 211, 153, 0.3) !important;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.1) !important;
    transition: all 0.2s ease !important;
}

button.secondary:hover, button.gr-button-secondary:hover {
    color: #ffffff !important;
    border-color: rgba(52, 211, 153, 0.6) !important;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.5), inset 0 1px 1px rgba(255, 255, 255, 0.2) !important;
    transform: translateY(-1px) !important;
}

/* --- 3D RECESSED INPUTS & TEXTAREAS --- */
input[type="text"], input[type="password"], input[type="number"], textarea, select {
    background: #081310 !important;
    color: #f0fdf4 !important;
    border-radius: 10px !important;
    border: 1px solid rgba(16, 185, 129, 0.3) !important;
    box-shadow: inset 0 2px 5px rgba(0, 0, 0, 0.7), 0 1px 0 rgba(255, 255, 255, 0.05) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}

input[type="text"]:focus, input[type="password"]:focus, input[type="number"]:focus, textarea:focus, select:focus {
    border-color: #10b981 !important;
    box-shadow: 0 0 16px rgba(16, 185, 129, 0.4), inset 0 2px 4px rgba(0, 0, 0, 0.6) !important;
    outline: none !important;
}

/* --- UNIQUE CYBER GLOWING TABS --- */
.tab-nav button, div[role="tablist"] button {
    flex-shrink: 0 !important;
    white-space: nowrap !important;
    font-size: 14px !important;
    font-weight: 700 !important;
    padding: 10px 20px !important;
    border-radius: 12px 12px 0 0 !important;
    background: linear-gradient(180deg, rgba(16, 26, 23, 0.8) 0%, rgba(9, 16, 14, 0.9) 100%) !important;
    border: 1px solid rgba(16, 185, 129, 0.25) !important;
    border-bottom: 2px solid transparent !important;
    color: #94a3b8 !important;
    cursor: pointer !important;
    position: relative !important;
    box-shadow: 0 4px 10px rgba(0, 0, 0, 0.4), inset 0 1px 1px rgba(255, 255, 255, 0.05) !important;
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
}

.tab-nav button:hover, div[role="tablist"] button:hover {
    color: #34d399 !important;
    background: linear-gradient(180deg, rgba(16, 185, 129, 0.2) 0%, rgba(9, 22, 18, 0.95) 100%) !important;
    border-color: rgba(45, 212, 191, 0.5) !important;
    box-shadow: 0 0 16px rgba(45, 212, 191, 0.35), 0 4px 12px rgba(0, 0, 0, 0.5), inset 0 1px 1px rgba(255, 255, 255, 0.15) !important;
    transform: translateY(-2px) !important;
}

/* ACTIVE / SELECTED TAB - PROMINENT NEON EMERALD CYBER GLOW */
.tab-nav button.selected, 
.tab-nav button[aria-selected="true"],
div[role="tablist"] button.selected,
div[role="tablist"] button[aria-selected="true"] {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.3) 0%, rgba(5, 150, 105, 0.55) 60%, rgba(4, 120, 87, 0.7) 100%) !important;
    color: #ffffff !important;
    font-weight: 800 !important;
    border: 1px solid #10b981 !important;
    border-bottom: 3px solid #34d399 !important;
    box-shadow: 0 0 25px rgba(16, 185, 129, 0.65), 0 0 10px rgba(45, 212, 191, 0.45), 0 8px 20px rgba(0, 0, 0, 0.6), inset 0 1px 2px rgba(255, 255, 255, 0.4) !important;
    text-shadow: 0 0 10px rgba(52, 211, 153, 0.9), 0 1px 2px rgba(0, 0, 0, 0.9) !important;
    transform: translateY(-2px) !important;
}

.tab-nav button.selected::after, 
.tab-nav button[aria-selected="true"]::after,
div[role="tablist"] button.selected::after,
div[role="tablist"] button[aria-selected="true"]::after {
    content: "" !important;
    position: absolute !important;
    bottom: -3px !important;
    left: 10% !important;
    right: 10% !important;
    height: 3px !important;
    background: #34d399 !important;
    box-shadow: 0 0 12px #10b981, 0 0 20px #34d399 !important;
    border-radius: 9999px !important;
}

/* --- ACCORDIONS WITH 3D DEPTH --- */
.gr-accordion {
    border: 1px solid rgba(16, 185, 129, 0.25) !important;
    border-radius: 12px !important;
    background: rgba(11, 20, 17, 0.6) !important;
    box-shadow: 0 8px 20px -4px rgba(0, 0, 0, 0.4) !important;
    overflow: hidden;
}

.gr-accordion .label-wrap {
    font-weight: 700 !important;
    color: #e2e8f0 !important;
}
"""

def handle_login(identifier, password):
    if not identifier or not password:
        return (
            gr.update(value="⚠️ Please enter both Username / Official Email and password.", visible=True),
            None,
            gr.update(visible=True),
            gr.update(visible=False),
            "🔒 *Please login to access the faculty dashboard*",
            "",
            []
        )
    import importlib
    import src.database
    importlib.reload(src.database)
    src.database.init_db()
    user = src.database.authenticate_user(identifier, password)
    if user:
        official_email = user.get("email") or f"{user['username']}@ksrct.ac.in"
        welcome_text = f"👤 **Faculty:** {user['full_name']} | **Dept:** {user['department']}"
        profile_card_html = f"""
        <div style="background: linear-gradient(145deg, rgba(16, 26, 23, 0.92) 0%, rgba(9, 16, 14, 0.98) 100%); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 16px; padding: 22px; box-shadow: 0 12px 28px rgba(0,0,0,0.6);">
            <div style="display: flex; align-items: center; gap: 16px; margin-bottom: 20px; border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 16px;">
                <div style="font-size: 36px; background: rgba(16, 185, 129, 0.2); border: 1px solid #10b981; border-radius: 50%; width: 60px; height: 60px; display: flex; align-items: center; justify-content: center;">👨‍🏫</div>
                <div>
                    <div style="font-size: 22px; font-weight: 800; color: #ffffff;">{user['full_name']}</div>
                    <div style="font-size: 14.5px; color: #34d399; font-weight: 600;">Department of {user['department']}</div>
                    <div style="font-size: 12.5px; color: #a7f3d0;">K.S. Rangasamy College of Technology (Autonomous)</div>
                </div>
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">
                <div style="background: rgba(8, 19, 16, 0.85); border: 1px solid rgba(16, 185, 129, 0.2); padding: 12px 14px; border-radius: 10px;">
                    <div style="font-size: 11.5px; color: #6ee7b7; text-transform: uppercase;">Faculty Username</div>
                    <div style="font-size: 15px; font-weight: 700; color: #f0fdf4;"><code>{user['username']}</code></div>
                </div>
                <div style="background: rgba(8, 19, 16, 0.85); border: 1px solid rgba(16, 185, 129, 0.2); padding: 12px 14px; border-radius: 10px;">
                    <div style="font-size: 11.5px; color: #6ee7b7; text-transform: uppercase;">Official Institutional Email</div>
                    <div style="font-size: 14px; font-weight: 700; color: #34d399;"><code>{official_email}</code></div>
                </div>
                <div style="background: rgba(8, 19, 16, 0.85); border: 1px solid rgba(16, 185, 129, 0.2); padding: 12px 14px; border-radius: 10px;">
                    <div style="font-size: 11.5px; color: #6ee7b7; text-transform: uppercase;">OBE Paper Setter</div>
                    <div style="font-size: 15px; font-weight: 700; color: #34d399;">✅ Authorized & Active</div>
                </div>
                <div style="background: rgba(8, 19, 16, 0.85); border: 1px solid rgba(16, 185, 129, 0.2); padding: 12px 14px; border-radius: 10px;">
                    <div style="font-size: 11.5px; color: #6ee7b7; text-transform: uppercase;">Domain Validation</div>
                    <div style="font-size: 14.5px; font-weight: 700; color: #6ee7b7;">🔒 @ksrct.ac.in Verified</div>
                </div>
                <div style="background: rgba(8, 19, 16, 0.85); border: 1px solid rgba(16, 185, 129, 0.2); padding: 12px 14px; border-radius: 10px;">
                    <div style="font-size: 11.5px; color: #6ee7b7; text-transform: uppercase;">DB Authentication</div>
                    <div style="font-size: 15px; font-weight: 700; color: #2dd4bf;">SQLite SHA-256</div>
                </div>
                <div style="background: rgba(8, 19, 16, 0.85); border: 1px solid rgba(16, 185, 129, 0.2); padding: 12px 14px; border-radius: 10px;">
                    <div style="font-size: 11.5px; color: #6ee7b7; text-transform: uppercase;">Member Since</div>
                    <div style="font-size: 15px; font-weight: 700; color: #f0fdf4;">{user['created_at'][:10]}</div>
                </div>
            </div>
        </div>
        """
        initial_history = load_history(user)
        return (
            gr.update(value="✅ Login successful!", visible=False),
            user,
            gr.update(visible=False),
            gr.update(visible=True),
            welcome_text,
            profile_card_html,
            initial_history
        )
    return (
        gr.update(value="❌ **Access Denied / Invalid Credentials:** The identifier or password does not match any authorized faculty profile in the institution directory. Examination paper generation is restricted to designated faculty members authorized by the Controller of Examinations (CoE).", visible=True),
        None,
        gr.update(visible=True),
        gr.update(visible=False),
        "🔒 *Please login to access the faculty dashboard*",
        "",
        []
    )

def handle_register(username, email, password, full_name, department):
    if not username or not email or not password or not full_name or not department:
        return "⚠️ All fields marked with * are required. Please fill in Full Name, Department, Institutional Email (@ksrct.ac.in), Username, and Password."
    success, msg = register_user(username, email, password, full_name, department)
    if success:
        return f"✅ **Registration Successful!** Official institutional account created for **{full_name}** ({email}). You can now log in under the **'🔐 Faculty Login'** tab using your username (`{username}`) or institutional email (`{email}`)."
    else:
        return f"❌ **Registration Failed:** {msg}"


def handle_logout():
    return (
        None,
        gr.update(visible=True),
        gr.update(visible=False),
        "🔒 *Please login to access the faculty dashboard*",
        "",
        None, None, None, None, None, None, None, None, None, None,
        "🔒 *Logged out*",
        []
    )

def process_generate(
    user_state,
    programme_branch,
    semester,
    course_code,
    course_name,
    max_marks,
    assessment_type,
    exam_date,
    duration_time,
    difficulty,
    selected_cos,
    num_parts_choice,
    multi_set_choice,
    part_a_q_count,
    part_a_marks_per_q,
    part_b_q_count,
    part_b_marks_per_q,
    part_c_q_count,
    part_c_marks_per_q,
    co1_files,
    co2_files,
    co3_files,
    co4_files,
    co5_files,
    general_files,
    reference_choice,
    custom_ref_file,
    progress=gr.Progress(track_tqdm=True)
):
    try:
        if not user_state:
            return "⚠️ Please log in to generate question papers.", "", "", "", "", None, None, None, None, None, None, None, None, "### 📊 No Analytics Available"
            
        if not course_name and not course_code:
            return "⚠️ Please provide at least the Course Name or Course Code.", "", "", "", "", None, None, None, None, None, None, None, None, "### 📊 No Analytics Available"

        if not selected_cos:
            selected_cos = ["CO1", "CO2"]

        progress(0.05, desc="📋 Validating exam configuration, COs, and Parts structure...")

        # Calculate Parts configuration
        num_parts = 3 if "3" in str(num_parts_choice) else 2
        pa_count = int(part_a_q_count) if part_a_q_count else 10
        pa_marks = int(part_a_marks_per_q) if part_a_marks_per_q else 2
        pa_total = pa_count * pa_marks

        pb_count = int(part_b_q_count) if part_b_q_count else (4 if num_parts == 2 else 2)
        pb_marks = int(part_b_marks_per_q) if part_b_marks_per_q else (10 if num_parts == 2 else 16)
        pb_total = pb_count * pb_marks

        pc_count = int(part_c_q_count) if part_c_q_count else 1
        pc_marks = int(part_c_marks_per_q) if part_c_marks_per_q else 8
        pc_total = pc_count * pc_marks

        calculated_max_marks = pa_total + pb_total + (pc_total if num_parts == 3 else 0)

        parts_config = {
            "num_parts": num_parts,
            "part_a_q_count": pa_count,
            "part_a_marks_per_q": pa_marks,
            "part_a_total": pa_total,
            "part_b_q_count": pb_count,
            "part_b_marks_per_q": pb_marks,
            "part_b_total": pb_total,
            "part_c_q_count": pc_count,
            "part_c_marks_per_q": pc_marks,
            "part_c_total": pc_total
        }

        # Build Exam Details dictionary
        exam_details = {
            "programme_branch": programme_branch.strip() if programme_branch else "B.E & Computer Science and Engineering",
            "semester": semester.strip() if semester else "VI",
            "course_code": course_code.strip() if course_code else "60 CS E21",
            "course_name": course_name.strip() if course_name else "Generative AI",
            "max_marks": int(max_marks) if max_marks else calculated_max_marks,
            "assessment_type": assessment_type.strip() if assessment_type else "Continuous Assessment Test I",
            "exam_date": exam_date.strip() if exam_date else datetime.now().strftime("%d.%m.%Y"),
            "duration_time": duration_time.strip() if duration_time else "2:00 Hrs (10:00 AM to 12:00 Noon)",
            "difficulty": difficulty or "Medium"
        }

        # Process uploaded study material partitioned by CO
        progress(0.15, desc="📖 Parsing CO-specific reference materials...")
        doc_processor.reset()
        
        if co1_files:
            for f in co1_files:
                doc_processor.process_document(f.name, co_tag="CO1")
        if co2_files:
            for f in co2_files:
                doc_processor.process_document(f.name, co_tag="CO2")
        if co3_files:
            for f in co3_files:
                doc_processor.process_document(f.name, co_tag="CO3")
        if co4_files:
            for f in co4_files:
                doc_processor.process_document(f.name, co_tag="CO4")
        if co5_files:
            for f in co5_files:
                doc_processor.process_document(f.name, co_tag="CO5")
        if general_files:
            for f in general_files:
                doc_processor.process_document(f.name, co_tag="General")

        all_context = doc_processor.get_all_context()

        # Handle Reference Paper
        ref_text = STANDARD_REFERENCE_FORMAT
        if reference_choice == "Custom Uploaded Reference Paper" and custom_ref_file:
            ref_text = doc_processor.extract_text_from_file(custom_ref_file.name)

        is_multi_set = "Multi-Set" in str(multi_set_choice)

        inputs = {
            "exam_details": exam_details,
            "difficulty": difficulty,
            "context": all_context,
            "reference_format": ref_text,
            "selected_cos": selected_cos,
            "parts_config": parts_config
        }

        user_id = user_state.get("id", 1)

        if is_multi_set:
            progress(0.25, desc="⚡ Generating Multi-Set: SET - A and SET - B simultaneously...")
            multi_res = workflow.run_multi_set(inputs, progress_callback=lambda p, d: progress(p, desc=d))

            paper_a = multi_res["set_a_paper"]
            ans_a = multi_res["set_a_answers"]
            paper_b = multi_res["set_b_paper"]
            ans_b = multi_res["set_b_answers"]

            # Export Set A
            progress(0.85, desc="📄 Exporting Set A & Set B PDF/DOCX documents...")
            details_a = dict(exam_details)
            details_a["assessment_type"] = f"{exam_details['assessment_type']} (SET - A)"
            files_a = ExporterAgent.export_all(paper_a, ans_a, details_a)

            # Export Set B
            details_b = dict(exam_details)
            details_b["assessment_type"] = f"{exam_details['assessment_type']} (SET - B)"
            files_b = ExporterAgent.export_all(paper_b, ans_b, details_b)

            save_paper(user_id, details_a, paper_a, ans_a, files_a)
            save_paper(user_id, details_b, paper_b, ans_b, files_b)

            analytics_data = OBEAnalytics.parse_paper_metrics(paper_a)
            analytics_md = analytics_data["summary_md"]

            progress(1.0, desc="✅ Multi-Set Generation complete!")
            return (
                "✅ Multi-Set Generation Complete! Preview Set A and Set B below or download official files.",
                paper_a,
                ans_a,
                paper_b,
                ans_b,
                files_a["paper_pdf"],
                files_a["paper_docx"],
                files_a["answer_pdf"],
                files_a["answer_docx"],
                files_b["paper_pdf"],
                files_b["paper_docx"],
                files_b["answer_pdf"],
                files_b["answer_docx"],
                analytics_md
            )
        else:
            progress(0.3, desc="⚡ Generating Question Paper & Model Answer Key...")
            result = workflow.run(inputs, progress_callback=lambda p, d: progress(p, desc=d))
            
            paper_content = result.get("validated_questions", "Error generating question paper.")
            answer_content = result.get("answer_key", "Error generating answer key.")

            progress(0.88, desc="📄 Exporting Word (.docx) and PDF (.pdf) documents...")
            exported_files = ExporterAgent.export_all(paper_content, answer_content, exam_details)

            progress(0.96, desc="💾 Saving examination paper to faculty history...")
            save_paper(user_id, exam_details, paper_content, answer_content, exported_files)

            analytics_data = OBEAnalytics.parse_paper_metrics(paper_content)
            analytics_md = analytics_data["summary_md"]

            progress(1.0, desc="✅ Generation complete!")
            return (
                "✅ Generation Complete! Preview your Question Paper and Answer Key below, or download the files.",
                paper_content,
                answer_content,
                "",
                "",
                exported_files["paper_pdf"],
                exported_files["paper_docx"],
                exported_files["answer_pdf"],
                exported_files["answer_docx"],
                None,
                None,
                None,
                None,
                analytics_md
            )
    except Exception as e:
        err_msg = f"❌ Error during generation: {str(e)}"
        print(f"Generation error:\n{traceback.format_exc()}")
        return err_msg, "", "", "", "", None, None, None, None, None, None, None, None, "### ❌ Generation Error"

def process_question_swap(course_name, course_code, target_qno, current_question_text, blooms_level, co, po, marks, context_notes, progress=gr.Progress(track_tqdm=True)):
    try:
        progress(0.2, desc="🔍 Analyzing question constraints & Bloom's criteria...")
        c_name = course_name or "Generative AI"
        c_code = course_code or "60 CS E21"
        q_no = target_qno or "11.a"
        q_text = current_question_text or "Explain the foundational architecture of Transformer models with multi-head attention."
        b_level = blooms_level or "Apply"
        co_val = co or "CO1"
        po_val = po or "PO1"
        m_val = int(marks or 10)

        progress(0.6, desc="🤖 Generating 3 balanced curriculum-aligned alternatives...")
        alternatives = workflow.suggest_alternatives(c_name, c_code, q_no, q_text, b_level, co_val, po_val, m_val, context_notes)
        progress(1.0, desc="✅ Alternatives ready!")
        return alternatives
    except Exception as e:
        return f"❌ Error generating alternatives: {str(e)}"

def process_student_evaluation(student_name, roll_no, question_paper_text, model_answer_key_text, student_submission_text, student_file, progress=gr.Progress(track_tqdm=True)):
    try:
        final_text = student_submission_text.strip() if student_submission_text else ""
        if student_file:
            extracted = doc_processor.extract_file_content(student_file.name)
            if extracted:
                final_text = f"{extracted}\n\n{final_text}".strip()

        if not final_text:
            return "⚠️ Please provide student answers either by typing in the text box or uploading a student answer sheet file (.pdf, .docx, .txt).", None, None

        q_paper = question_paper_text.strip() if question_paper_text else "General Engineering Assessment"
        m_key = model_answer_key_text.strip() if model_answer_key_text else "General Assessment Rubric with point-wise mark allocation"

        progress(0.25, desc="🤖 AI grading student submission against model answer rubrics...")
        evaluation_report = workflow.evaluate_student(student_name, roll_no, q_paper, m_key, final_text)

        progress(0.85, desc="📄 Exporting Student Evaluation Report...")
        exported = ExporterAgent.export_evaluation_report(evaluation_report, student_name or "Student", roll_no or "")

        progress(1.0, desc="✅ Grading completed!")
        return evaluation_report, exported["report_pdf"], exported["report_docx"]
    except Exception as e:
        print(f"Evaluation error:\n{traceback.format_exc()}")
        return f"❌ Evaluation error: {str(e)}", None, None

def autofill_swapper(cname, ccode):
    return (
        cname or "Generative AI",
        ccode or "60 CS E21",
        "11.a",
        "Explain the architectural pipeline of Diffusion Models with forward and reverse processes.",
        "Apply (Ap)",
        "CO2",
        "PO1, PO2",
        10
    )

def autofill_evaluator(paper_text, answer_text):
    sample_student_ans = """Student Answer Submission:

Q1: Supervised learning is an ML approach where algorithms are trained on labeled datasets containing input-output pairs. Essential characteristics include target prediction and continuous model refinement.

Q2: Heuristic search algorithms evaluate states using cost g(n) and estimated distance h(n) to reach goal nodes faster.

Q11.a: Transformer architecture operates using Self-Attention mechanisms:
1. Multi-Head Attention: Computes attention across multiple subspaces using Q, K, V matrices.
2. Positional Encoding: Adds sinusoidal signals to retain word sequence order.
3. Feedforward Layers & Residual Connections: Prevent gradient vanishing."""

    return (
        paper_text if paper_text else "Continuous Assessment Test - Generative AI",
        answer_text if answer_text else "Model Answer Key with point-wise mark allocations",
        sample_student_ans
    )

def load_history(user_state):
    try:
        if hasattr(user_state, "value"):
            user_state = user_state.value
        if not user_state or not isinstance(user_state, dict):
            return []
        user_id = user_state.get("id")
        if not user_id:
            return []
        papers = get_user_papers(user_id)
        history_data = []
        for p in papers:
            history_data.append([
                p["id"],
                f"{p['course_code']} - {p['course_name']}",
                p["programme_branch"],
                p["semester"],
                p["assessment_type"],
                p["difficulty"],
                p["max_marks"],
                p["created_at"][:16] if p.get("created_at") else ""
            ])
        return history_data
    except Exception as e:
        print(f"Error loading history: {e}")
        return []

def select_history_paper(evt: gr.SelectData, user_state):
    try:
        if not user_state or not isinstance(user_state, dict):
            return "### No paper selected", "", "", None, None, None, None
        user_id = user_state.get("id")
        papers = get_user_papers(user_id)
        if evt and evt.index is not None:
            row_idx = evt.index[0] if isinstance(evt.index, (list, tuple)) else evt.index
            if 0 <= row_idx < len(papers):
                p = papers[row_idx]
                return (
                    f"### Selected Paper #{p['id']}: {p['course_code']} - {p['course_name']} ({p['assessment_type']})",
                    p["question_paper"],
                    p["answer_key"],
                    p["paper_pdf_path"] if (p["paper_pdf_path"] and os.path.exists(p["paper_pdf_path"])) else None,
                    p["paper_docx_path"] if (p["paper_docx_path"] and os.path.exists(p["paper_docx_path"])) else None,
                    p["answer_pdf_path"] if (p["answer_pdf_path"] and os.path.exists(p["answer_pdf_path"])) else None,
                    p["answer_docx_path"] if (p["answer_docx_path"] and os.path.exists(p["answer_docx_path"])) else None
                )
    except Exception as e:
        print(f"Error selecting history: {e}")
    return "### No paper selected", "", "", None, None, None, None


with gr.Blocks(title="KSRCT Faculty AI Question Paper Generator", theme=gr.themes.Soft(primary_hue="emerald", neutral_hue="slate"), css=custom_css) as demo:
    
    # State variable for current logged-in faculty user
    user_state = gr.State(None)

    # Top Brand Institutional Header
    gr.HTML("""
    <div class="college-header-card">
        <div class="college-title">🏛️ K.S. RANGASAMY COLLEGE OF TECHNOLOGY</div>
        <div class="college-sub">TIRUCHENGODE - 637 215, TAMIL NADU</div>
        <div class="college-affil">(An Autonomous Institution, Affiliated to Anna University, Chennai)</div>
        <div class="system-badge">⚡ AI-Powered Dynamic Question Paper & Answer Key Generator for Faculty</div>
    </div>
    """)

    with gr.Row(elem_id="brand_subheader_row"):
        with gr.Column(scale=8, elem_classes=["no-card-style"]):
            gr.Markdown("#### 📋 Autonomous OBE Examination Paper Setter & Evaluation System")
        with gr.Column(scale=4, elem_id="faculty_badge_col", elem_classes=["no-card-style"]):
            user_display = gr.Markdown("🔒 *Please login to access the faculty dashboard*", elem_id="faculty_status_badge")

    # ==========================================
    # AUTHENTICATION CONTAINER (AUTHORIZED FACULTY LOGIN ONLY)
    # ==========================================
    with gr.Column(visible=True) as auth_container:
        with gr.Column(elem_classes=["auth-card"]):
            gr.Markdown("### 🏛️ KSRCT Authorized Faculty & CoE Portal")
            gr.Markdown("Enter your authorized institutional faculty credentials to access the OBE Question Paper Setter & Evaluation System.")
            
            login_user = gr.Textbox(label="Institutional Email / Staff ID", placeholder="Enter institutional email (@ksrct.ac.in)...", value="")
            login_pass = gr.Textbox(label="Security Key / Password", type="password", placeholder="••••••••••••", value="")
            login_btn = gr.Button("🚀 Authenticate & Access Examination Portal →", variant="primary", size="lg")
            login_status = gr.Markdown(visible=False)


    # ==========================================
    # MAIN DASHBOARD (VISIBLE AFTER LOGIN)
    # ==========================================
    with gr.Column(visible=False) as dashboard_container:
        
        with gr.Row():
            with gr.Column(scale=9):
                gr.Markdown("### 🏛️ Faculty Dashboard")
            with gr.Column(scale=3, elem_classes=["text-right"]):
                logout_btn = gr.Button("🚪 Logout", variant="stop", size="sm")

        with gr.Tabs() as dashboard_tabs:
            
            # TAB 1: CREATE QUESTION PAPER
            with gr.TabItem("📄 1. Create Question Paper"):
                with gr.Row():
                    # Left Column: Exam Details Input Form
                    with gr.Column(scale=5):
                        gr.Markdown("#### 📋 1. Exam Information")
                        
                        programme_branch = gr.Textbox(
                            label="Programme & Branch",
                            value="B.E & Computer Science and Engineering",
                            placeholder="e.g., B.E & Computer Science and Engineering"
                        )
                        
                        with gr.Row():
                            semester = gr.Textbox(
                                label="Semester",
                                value="VI",
                                placeholder="e.g., VI or VII"
                            )
                            max_marks = gr.Number(
                                label="Maximum Marks",
                                value=60,
                                precision=0
                            )
                        
                        with gr.Row():
                            course_code = gr.Textbox(
                                label="Course Code",
                                value="60 CS E21",
                                placeholder="e.g., 60 CS E21"
                            )
                            course_name = gr.Textbox(
                                label="Course Name",
                                value="Generative AI",
                                placeholder="e.g., Generative AI"
                            )

                        assessment_type = gr.Textbox(
                            label="Assessment / Test Type",
                            value="Continuous Assessment Test I",
                            placeholder="e.g., Continuous Assessment Test I / End Semester Exam"
                        )
                        
                        with gr.Row():
                            exam_date = gr.Textbox(
                                label="Exam Date",
                                value=datetime.now().strftime("%d.%m.%Y"),
                                placeholder="e.g., 05.09.2026"
                            )
                            duration_time = gr.Textbox(
                                label="Duration and Time",
                                value="2:00 Hrs (10:00 AM to 12:00 Noon)",
                                placeholder="e.g., 2:00 Hrs (10:00 AM to 12:00 Noon)"
                            )

                        with gr.Row():
                            with gr.Column(scale=6):
                                gr.Markdown("#### 🎯 2. Select Difficulty Level")
                                difficulty = gr.Radio(
                                    choices=["Easy", "Medium", "Hard"],
                                    value="Medium",
                                    label="Difficulty Level",
                                    info="Easy: Fundamentals | Medium: Analysis | Hard: Complex Application"
                                )
                            with gr.Column(scale=6):
                                gr.Markdown("#### 📑 Multi-Set Generation")
                                multi_set_choice = gr.Radio(
                                    choices=["Single Set (Standard)", "Multi-Set (Set A & Set B)"],
                                    value="Single Set (Standard)",
                                    label="Examination Sets",
                                    info="Multi-Set generates 2 balanced variations for CoE submission."
                                )

                        gr.Markdown("#### 🎯 3. Select Course Outcomes (COs) to Assess")
                        selected_cos = gr.CheckboxGroup(
                            choices=["CO1", "CO2", "CO3", "CO4", "CO5"],
                            value=["CO1", "CO2"],
                            label="Target Course Outcomes (COs)",
                            info="The question paper and rubrics will be generated strictly covering the chosen COs."
                        )

                        gr.Markdown("#### 🧩 4. Select Number of Parts & Question Mark Distribution")
                        num_parts_choice = gr.Radio(
                            choices=["2 Parts (Part A, Part B)", "3 Parts (Part A, Part B, Part C)"],
                            value="2 Parts (Part A, Part B)",
                            label="Number of Examination Parts",
                            info="Select 2 Parts (CAT: Part A 10x2=20, Part B 4x10=40) or 3 Parts (Part A 10x2, Part B 2x16, Part C 1x8)."
                        )

                        with gr.Accordion("⚙️ Detailed Parts & Mark Distribution", open=True):
                            with gr.Row():
                                with gr.Column(elem_classes=["section-card"], scale=6):
                                    gr.Markdown("##### **PART A (Compulsory)**")
                                    with gr.Row():
                                        part_a_q_count = gr.Number(label="Questions Count", value=10, precision=0)
                                        part_a_marks_per_q = gr.Number(label="Marks / Question", value=2, precision=0)
                                    part_a_info = gr.Markdown("📊 *Total Part A: 10 × 2 = 20 Marks*")
                                
                                with gr.Column(elem_classes=["section-card"], scale=6):
                                    gr.Markdown("##### **PART B (with Internal Choice OR)**")
                                    with gr.Row():
                                        part_b_q_count = gr.Number(label="Questions Count", value=4, precision=0)
                                        part_b_marks_per_q = gr.Number(label="Marks / Question", value=10, precision=0)
                                    part_b_info = gr.Markdown("📊 *Total Part B: 4 × 10 = 40 Marks*")

                            with gr.Row(visible=False) as part_c_container:
                                with gr.Column(elem_classes=["section-card"]):
                                    gr.Markdown("##### **PART C (Application / Case Study with Internal Choice OR)**")
                                    with gr.Row():
                                        part_c_q_count = gr.Number(label="Questions Count", value=1, precision=0)
                                        part_c_marks_per_q = gr.Number(label="Marks / Question", value=8, precision=0)
                                    part_c_info = gr.Markdown("📊 *Total Part C: 1 × 8 = 8 Marks*")

                        def toggle_parts(choice):
                            if "3" in choice:
                                return (
                                    gr.update(visible=True),  # part_c_container
                                    2,                        # part_b_q_count
                                    16,                       # part_b_marks_per_q
                                    "📊 *Total Part B: 2 × 16 = 32 Marks*",
                                    60                        # max_marks
                                )
                            else:
                                return (
                                    gr.update(visible=False), # part_c_container
                                    4,                        # part_b_q_count
                                    10,                       # part_b_marks_per_q
                                    "📊 *Total Part B: 4 × 10 = 40 Marks*",
                                    60                        # max_marks
                                )

                        num_parts_choice.change(
                            fn=toggle_parts,
                            inputs=[num_parts_choice],
                            outputs=[part_c_container, part_b_q_count, part_b_marks_per_q, part_b_info, max_marks]
                        )

                        def update_part_a_calc(q_cnt, marks):
                            q = int(q_cnt or 0)
                            m = int(marks or 0)
                            return f"📊 *Total Part A: {q} × {m} = {q*m} Marks*"

                        part_a_q_count.change(update_part_a_calc, inputs=[part_a_q_count, part_a_marks_per_q], outputs=[part_a_info])
                        part_a_marks_per_q.change(update_part_a_calc, inputs=[part_a_q_count, part_a_marks_per_q], outputs=[part_a_info])

                        def update_part_b_calc(q_cnt, marks):
                            q = int(q_cnt or 0)
                            m = int(marks or 0)
                            return f"📊 *Total Part B: {q} × {m} = {q*m} Marks*"

                        part_b_q_count.change(update_part_b_calc, inputs=[part_b_q_count, part_b_marks_per_q], outputs=[part_b_info])
                        part_b_marks_per_q.change(update_part_b_calc, inputs=[part_b_q_count, part_b_marks_per_q], outputs=[part_b_info])

                        def update_part_c_calc(q_cnt, marks):
                            q = int(q_cnt or 0)
                            m = int(marks or 0)
                            return f"📊 *Total Part C: {q} × {m} = {q*m} Marks*"

                        part_c_q_count.change(update_part_c_calc, inputs=[part_c_q_count, part_c_marks_per_q], outputs=[part_c_info])
                        part_c_marks_per_q.change(update_part_c_calc, inputs=[part_c_q_count, part_c_marks_per_q], outputs=[part_c_info])

                        gr.Markdown("#### 📚 5. Upload Reference Materials per Course Outcome")
                        with gr.Accordion("📂 CO-Specific Reference PDF / Notes Upload", open=True):
                            co1_files = gr.File(
                                label="Upload CO1 Reference PDF / Notes (e.g., Unit-1.pdf)",
                                file_count="multiple",
                                file_types=[".pdf", ".docx", ".txt"],
                                visible=True
                            )
                            co2_files = gr.File(
                                label="Upload CO2 Reference PDF / Notes (e.g., Unit-2.pdf)",
                                file_count="multiple",
                                file_types=[".pdf", ".docx", ".txt"],
                                visible=True
                            )
                            co3_files = gr.File(
                                label="Upload CO3 Reference PDF / Notes (e.g., Unit-3.pdf)",
                                file_count="multiple",
                                file_types=[".pdf", ".docx", ".txt"],
                                visible=False
                            )
                            co4_files = gr.File(
                                label="Upload CO4 Reference PDF / Notes (e.g., Unit-4.pdf)",
                                file_count="multiple",
                                file_types=[".pdf", ".docx", ".txt"],
                                visible=False
                            )
                            co5_files = gr.File(
                                label="Upload CO5 Reference PDF / Notes (e.g., Unit-5.pdf)",
                                file_count="multiple",
                                file_types=[".pdf", ".docx", ".txt"],
                                visible=False
                            )
                            general_files = gr.File(
                                label="Upload General Syllabus / Combined Notes (Optional)",
                                file_count="multiple",
                                file_types=[".pdf", ".docx", ".txt"],
                                visible=True
                            )
                        
                        def update_co_upload_visibility(selected):
                            if not selected:
                                selected = []
                            return (
                                gr.update(visible="CO1" in selected),
                                gr.update(visible="CO2" in selected),
                                gr.update(visible="CO3" in selected),
                                gr.update(visible="CO4" in selected),
                                gr.update(visible="CO5" in selected),
                            )

                        selected_cos.change(
                            fn=update_co_upload_visibility,
                            inputs=[selected_cos],
                            outputs=[co1_files, co2_files, co3_files, co4_files, co5_files]
                        )
                        
                        reference_choice = gr.Dropdown(
                            choices=[
                                "Standard University OBE Format (Part A 10x2, Part B 2x16, Part C 1x8)",
                                "Custom Uploaded Reference Paper"
                            ],
                            value="Standard University OBE Format (Part A 10x2, Part B 2x16, Part C 1x8)",
                            label="Question Paper Format Reference"
                        )
                        
                        custom_ref_file = gr.File(
                            label="Upload Sample Reference Paper (Optional)",
                            file_types=[".txt", ".docx", ".pdf"],
                            visible=False
                        )

                        def toggle_custom_ref(choice):
                            return gr.update(visible=(choice == "Custom Uploaded Reference Paper"))

                        reference_choice.change(toggle_custom_ref, inputs=[reference_choice], outputs=[custom_ref_file])

                        with gr.Row():
                            generate_btn = gr.Button("🚀 Generate Question Paper & Answer Key", variant="primary", size="lg")
                            regenerate_btn = gr.Button("🔄 Regenerate New Variation", variant="secondary", size="lg")

                        gen_status = gr.Markdown("Ready to generate question paper.")

                    # Right Column: Live Preview, Analytics & Document Downloads
                    with gr.Column(scale=7):
                        gr.Markdown("#### 👁️ Live Examination Paper & Answer Key Preview")
                        with gr.Tabs() as preview_tabs:
                            with gr.TabItem("📝 Question Paper (Set A)"):
                                paper_preview = gr.Textbox(
                                    label="Question Paper",
                                    lines=20,
                                    interactive=False,
                                    placeholder="Generated Question Paper mapped with selected COs and Bloom's Taxonomy will appear here..."
                                )
                            with gr.TabItem("🔑 Model Answer Key (Set A)"):
                                answer_preview = gr.Textbox(
                                    label="Answer Key & Detailed Point-wise Rubric",
                                    lines=20,
                                    interactive=False,
                                    placeholder="Complete step-by-step Answer Key and Full-Text Rubric will appear here..."
                                )
                            with gr.TabItem("📝 Question Paper (Set B)"):
                                paper_b_preview = gr.Textbox(
                                    label="Set B Question Paper",
                                    lines=20,
                                    interactive=False,
                                    placeholder="Set B Question Paper (when Multi-Set is selected) will appear here..."
                                )
                            with gr.TabItem("🔑 Model Answer Key (Set B)"):
                                answer_b_preview = gr.Textbox(
                                    label="Set B Answer Key",
                                    lines=20,
                                    interactive=False,
                                    placeholder="Set B Answer Key will appear here..."
                                )

                        # Visual OBE Compliance Analytics Panel
                        analytics_display = gr.Markdown("### 📊 OBE Compliance & Bloom's Taxonomy Analytics will be displayed here upon generation.")

                        gr.Markdown("#### 💾 Download Exported Official Documents")
                        with gr.Row():
                            with gr.Column():
                                gr.Markdown("**SET - A Documents**")
                                download_paper_pdf = gr.File(label="Set A Paper PDF (.pdf)")
                                download_paper_docx = gr.File(label="Set A Paper Word (.docx)")
                                download_answer_pdf = gr.File(label="Set A Answer PDF (.pdf)")
                                download_answer_docx = gr.File(label="Set A Answer Word (.docx)")
                            with gr.Column():
                                gr.Markdown("**SET - B Documents (Multi-Set)**")
                                download_paper_b_pdf = gr.File(label="Set B Paper PDF (.pdf)")
                                download_paper_b_docx = gr.File(label="Set B Paper Word (.docx)")
                                download_answer_b_pdf = gr.File(label="Set B Answer PDF (.pdf)")
                                download_answer_b_docx = gr.File(label="Set B Answer Word (.docx)")

            # TAB 2: AI QUESTION SWAPPER & ALTERNATIVE RECOMMENDER
            with gr.TabItem("🔄 2. AI Question Swapper"):
                gr.Markdown("### 🔄 AI Smart Question Swapper & Alternative Recommender")
                gr.Markdown("Refine individual questions in your draft paper without having to regenerate the whole paper.")
                
                with gr.Row():
                    autofill_swap_btn = gr.Button("📥 Auto-Fill from Current Course Details", size="sm")
                
                with gr.Row():
                    with gr.Column(scale=5):
                        swap_cname = gr.Textbox(label="Course Name", value="Generative AI")
                        swap_ccode = gr.Textbox(label="Course Code", value="60 CS E21")
                        with gr.Row():
                            swap_qno = gr.Textbox(label="Target Q.No", value="11.a", placeholder="e.g., 11.a or 4")
                            swap_marks = gr.Number(label="Marks Allocated", value=10, precision=0)
                        
                        swap_curr_q = gr.Textbox(
                            label="Current Question Text to Replace",
                            value="Explain the architectural pipeline of Diffusion Models with forward and reverse processes.",
                            lines=3
                        )
                        with gr.Row():
                            swap_blooms = gr.Dropdown(choices=["Remember (Re)", "Understand (Un)", "Apply (Ap)", "Analyze (An)", "Evaluate (Ev)", "Create (Cr)"], value="Apply (Ap)", label="Bloom's Level")
                            swap_co = gr.Dropdown(choices=["CO1", "CO2", "CO3", "CO4", "CO5"], value="CO2", label="Target CO")
                            swap_po = gr.Textbox(label="Target PO", value="PO1, PO2")
                        
                        swap_context = gr.Textbox(label="Additional Topic Notes / Constraints (Optional)", placeholder="e.g., Focus on DDPM or Latent Diffusion models", lines=2)
                        swap_btn = gr.Button("⚡ Suggest 3 Smart Alternatives →", variant="primary", size="lg")
                    
                    with gr.Column(scale=7):
                        gr.Markdown("#### 💡 3 Curated AI Alternatives Matching OBE Criteria")
                        swap_results = gr.Markdown("Click 'Suggest 3 Smart Alternatives' to generate tailored replacements with rationale.")

                autofill_swap_btn.click(
                    fn=autofill_swapper,
                    inputs=[course_name, course_code],
                    outputs=[swap_cname, swap_ccode, swap_qno, swap_curr_q, swap_blooms, swap_co, swap_po, swap_marks]
                )

                swap_btn.click(
                    fn=process_question_swap,
                    inputs=[swap_cname, swap_ccode, swap_qno, swap_curr_q, swap_blooms, swap_co, swap_po, swap_marks, swap_context],
                    outputs=[swap_results]
                )

            # TAB 3: STUDENT ANSWER EVALUATOR & AUTOMATED GRADING
            with gr.TabItem("🤖 3. Student Answer Evaluator"):
                gr.Markdown("### 🤖 Automated AI Student Answer Evaluator & Grading Assistant")
                gr.Markdown("Grade student examination submissions against the official Point-wise Answer Key and Rubrics.")
                
                with gr.Row():
                    autofill_eval_btn = gr.Button("📥 Auto-Fill Question Paper & Answer Key (from Tab 1)", size="sm")

                with gr.Row():
                    with gr.Column(scale=5):
                        eval_stud_name = gr.Textbox(label="Student Full Name", placeholder="e.g., K. Vignesh", value="K. Vignesh")
                        eval_roll_no = gr.Textbox(label="Roll / Reg Number", placeholder="e.g., 22CSR145", value="22CSR145")
                        
                        eval_qpaper = gr.Textbox(
                            label="Examination Question Paper",
                            lines=4,
                            placeholder="Paste the Question Paper or click Auto-Fill..."
                        )
                        eval_model_key = gr.Textbox(
                            label="Model Answer Key & Point-wise Rubric",
                            lines=4,
                            placeholder="Paste the Official Model Answer Key or click Auto-Fill..."
                        )
                        eval_file = gr.File(
                            label="📂 Upload Student Answer Sheet File (.pdf, .docx, .txt) [Optional]",
                            file_types=[".pdf", ".docx", ".txt"]
                        )
                        eval_submission = gr.Textbox(
                            label="Student's Submitted Answers (Paste Text)",
                            lines=6,
                            placeholder="Paste the student's text response for evaluation..."
                        )
                        eval_btn = gr.Button("📊 Evaluate & Grade Submission →", variant="primary", size="lg")

                    with gr.Column(scale=7):
                        gr.Markdown("#### 📋 Detailed Question-by-Question Evaluation & Diagnostic Report")
                        eval_report_output = gr.Markdown("The comprehensive evaluation breakdown, awarded marks, and recommendations will appear here.")
                        
                        gr.Markdown("#### 💾 Download Student Evaluation Report")
                        with gr.Row():
                            eval_pdf_download = gr.File(label="Evaluation Report (.pdf)")
                            eval_docx_download = gr.File(label="Evaluation Report (.docx)")

                autofill_eval_btn.click(
                    fn=autofill_evaluator,
                    inputs=[paper_preview, answer_preview],
                    outputs=[eval_qpaper, eval_model_key, eval_submission]
                )

                eval_btn.click(
                    fn=process_student_evaluation,
                    inputs=[eval_stud_name, eval_roll_no, eval_qpaper, eval_model_key, eval_submission, eval_file],
                    outputs=[eval_report_output, eval_pdf_download, eval_docx_download]
                )

            # TAB 4: PREVIOUS QUESTION PAPERS (HISTORY)
            with gr.TabItem("🗂️ 4. Previous Question Papers"):
                gr.Markdown("#### 📚 History of Generated Papers")
                with gr.Row():
                    refresh_history_btn = gr.Button("🔄 Refresh History", size="sm")
                
                history_table = gr.Dataframe(
                    headers=["ID", "Course", "Programme & Branch", "Semester", "Assessment", "Difficulty", "Marks", "Generated On"],
                    datatype=["number", "str", "str", "str", "str", "str", "number", "str"],
                    interactive=False,
                    wrap=True
                )
                
                selected_history_title = gr.Markdown("### Click on any paper in the table above to view details & downloads")
                with gr.Tabs():
                    with gr.TabItem("📝 Saved Question Paper"):
                        hist_paper_preview = gr.Textbox(lines=16, label="Question Paper", interactive=False)
                    with gr.TabItem("🔑 Saved Answer Key"):
                        hist_answer_preview = gr.Textbox(lines=16, label="Answer Key", interactive=False)
                
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("**Download Saved Question Paper**")
                        hist_paper_pdf = gr.File(label="Saved Paper PDF")
                        hist_paper_docx = gr.File(label="Saved Paper Word")
                    with gr.Column():
                        gr.Markdown("**Download Saved Answer Key**")
                        hist_answer_pdf = gr.File(label="Saved Answer PDF")
                        hist_answer_docx = gr.File(label="Saved Answer Word")

            # TAB 5: FACULTY PROFILE
            with gr.TabItem("👤 5. Faculty Profile"):
                with gr.Row():
                    with gr.Column(scale=5):
                        gr.Markdown("#### 🏛️ Institutional Faculty Profile")
                        profile_details = gr.HTML("<div style='color: #94a3b8;'>Please log in to view faculty details.</div>")
                    
                    with gr.Column(scale=7):
                        gr.Markdown("#### 📋 Examination & OBE Setter Roles")
                        gr.HTML("""
                        <div style="background: linear-gradient(145deg, rgba(16, 26, 23, 0.9) 0%, rgba(9, 16, 14, 0.96) 100%); border: 1px solid rgba(16, 185, 129, 0.3); border-radius: 16px; padding: 24px; box-shadow: 0 12px 28px rgba(0,0,0,0.6);">
                            <div style="font-size: 17px; font-weight: 700; color: #34d399; margin-bottom: 12px;">🎯 OBE Examination Roles & Responsibilities</div>
                            <div style="font-size: 14px; color: #d1fae5; line-height: 1.6; margin-bottom: 16px;">
                                As an authorized faculty member of <b>K.S. Rangasamy College of Technology</b>, you are granted full permissions to:
                            </div>
                            <ul style="color: #a7f3d0; font-size: 13.5px; line-height: 1.8; margin-bottom: 20px; padding-left: 20px;">
                                <li>✨ <b>Generate Question Papers:</b> Formulate autonomous Continuous Assessment Tests (CAT-I, CAT-II) and End-Semester papers adhering strictly to Bloom's Taxonomy.</li>
                                <li>🔑 <b>Create Point-wise Answer Keys:</b> Generate step-by-step model solutions with bracketed mark distributions.</li>
                                <li>🔄 <b>Smart Question Swapping:</b> Customize individual questions with curriculum-aligned alternatives.</li>
                                <li>🤖 <b>Evaluate Student Submissions:</b> Auto-grade handwritten/text student answer scripts against official rubrics.</li>
                                <li>📑 <b>Export Institutional Documents:</b> Download formatted Word (<code>.docx</code>) and PDF (<code>.pdf</code>) documents.</li>
                            </ul>
                            <div style="display: flex; gap: 12px;">
                                <div style="background: rgba(16, 185, 129, 0.18); border: 1px solid #10b981; color: #6ee7b7; padding: 8px 14px; border-radius: 8px; font-size: 12.5px; font-weight: 600;">
                                    🛡️ NBA / NAAC Tier-1 Compliant
                                </div>
                                <div style="background: rgba(45, 212, 191, 0.18); border: 1px solid #2dd4bf; color: #a7f3d0; padding: 8px 14px; border-radius: 8px; font-size: 12.5px; font-weight: 600;">
                                    🔒 CoE Moderation Verified
                                </div>
                            </div>
                        </div>
                        """)



    # ==========================================
    # EVENT HANDLERS & WIRING
    # ==========================================
    login_btn.click(
        fn=handle_login,
        inputs=[login_user, login_pass],
        outputs=[login_status, user_state, auth_container, dashboard_container, user_display, profile_details, history_table]
    )

    logout_btn.click(
        fn=handle_logout,
        outputs=[
            user_state, auth_container, dashboard_container, user_display,
            login_status, download_paper_pdf, download_paper_docx, download_answer_pdf, download_answer_docx,
            download_paper_b_pdf, download_paper_b_docx, download_answer_b_pdf, download_answer_b_docx,
            paper_preview, answer_preview, profile_details, history_table
        ]
    )

    # Generation triggers
    gen_inputs = [
        user_state,
        programme_branch,
        semester,
        course_code,
        course_name,
        max_marks,
        assessment_type,
        exam_date,
        duration_time,
        difficulty,
        selected_cos,
        num_parts_choice,
        multi_set_choice,
        part_a_q_count,
        part_a_marks_per_q,
        part_b_q_count,
        part_b_marks_per_q,
        part_c_q_count,
        part_c_marks_per_q,
        co1_files,
        co2_files,
        co3_files,
        co4_files,
        co5_files,
        general_files,
        reference_choice,
        custom_ref_file
    ]

    gen_outputs = [
        gen_status,
        paper_preview,
        answer_preview,
        paper_b_preview,
        answer_b_preview,
        download_paper_pdf,
        download_paper_docx,
        download_answer_pdf,
        download_answer_docx,
        download_paper_b_pdf,
        download_paper_b_docx,
        download_answer_b_pdf,
        download_answer_b_docx,
        analytics_display
    ]

    generate_btn.click(fn=process_generate, inputs=gen_inputs, outputs=gen_outputs)
    regenerate_btn.click(fn=process_generate, inputs=gen_inputs, outputs=gen_outputs)

    # History triggers
    refresh_history_btn.click(fn=load_history, inputs=[user_state], outputs=[history_table])
    dashboard_tabs.select(fn=load_history, inputs=[user_state], outputs=[history_table])
    
    history_table.select(
        fn=select_history_paper,
        inputs=[user_state],
        outputs=[
            selected_history_title,
            hist_paper_preview,
            hist_answer_preview,
            hist_paper_pdf,
            hist_paper_docx,
            hist_answer_pdf,
            hist_answer_docx
        ]
    )

if __name__ == "__main__":
    demo.queue().launch(share=False, debug=True, theme=gr.themes.Soft(primary_hue="emerald", neutral_hue="slate"), css=custom_css)
