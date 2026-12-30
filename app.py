"""
InnovationRadar AI - Discover. Analyze. Innovate.
Streamlit Dashboard with one-click automated discovery, analysis, HTML
newsletter generation, and individual Gmail SMTP delivery.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Dict, List

import streamlit as st
from dotenv import load_dotenv

from email_sender import (
    SMTP_PORT,
    SMTP_SERVER,
    compute_newsletter_hash,
    get_smtp_credentials,
    load_sent_history,
    render_newsletter_html,
    send_newsletter_bulk,
    send_single_email,
)
from innovation_analyzer import analyze_innovations
from innovation_fetcher import INDUSTRIES, fetch_innovations
from subscriber_manager import (
    add_subscriber,
    export_subscribers_csv,
    import_subscribers_csv,
    load_subscribers,
    remove_subscriber,
)

load_dotenv()

st.set_page_config(
    page_title="InnovationRadar AI",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_state() -> None:
    if "innovations" not in st.session_state:
        st.session_state.innovations = []
    if "source_report" not in st.session_state:
        st.session_state.source_report = []
    if "duplicates_removed" not in st.session_state:
        st.session_state.duplicates_removed = 0
    if "selected_industries" not in st.session_state:
        st.session_state.selected_industries = list(INDUSTRIES)
    if "days_back" not in st.session_state:
        st.session_state.days_back = 14
    if "use_gemini" not in st.session_state:
        st.session_state.use_gemini = False
    if "last_report" not in st.session_state:
        st.session_state.last_report = None
    if "emails_sent_total" not in st.session_state:
        history = load_sent_history()
        st.session_state.emails_sent_total = sum(h.get("sent_count", 0) for h in history)
    if "confirm_bulk_open" not in st.session_state:
        st.session_state.confirm_bulk_open = False
    if "subject" not in st.session_state:
        today = datetime.now(timezone.utc).strftime("%B %d, %Y")
        st.session_state.subject = f"InnovationRadar AI Digest — {today}"
    if "allow_resend" not in st.session_state:
        st.session_state.allow_resend = False


def run_fetch_pipeline(
    selected_industries: List[str],
    days_back: int,
    use_gemini: bool,
    include_github: bool = True,
) -> List[Dict]:
    raw = fetch_innovations(
        selected_industries=selected_industries,
        days_back=days_back,
        include_github_trending=include_github,
    )
    analyzed = analyze_innovations(
        articles=raw["articles"],
        selected_industries=selected_industries,
        use_gemini=use_gemini,
        api_key=os.getenv("GEMINI_API_KEY"),
    )
    st.session_state.innovations = analyzed
    st.session_state.source_report = raw["source_report"]
    st.session_state.duplicates_removed = raw["duplicates_removed"]
    return analyzed


def run_automated_workflow() -> None:
    subscribers = load_subscribers()
    gmail_addr, gmail_pw = get_smtp_credentials(
        st.session_state.get("ui_gmail_address"),
        st.session_state.get("ui_gmail_password"),
    )

    progress = st.progress(0, text="Starting automated InnovationRadar AI workflow...")
    progress.progress(20, text="Fetching latest innovations from verified public RSS feeds...")
    items = run_fetch_pipeline(
        selected_industries=st.session_state.selected_industries,
        days_back=st.session_state.days_back,
        use_gemini=st.session_state.use_gemini,
    )

    if not items:
        progress.empty()
        st.session_state.last_report = {
            "status": "warning",
            "message": "No innovations matched the selected industries and date window. Newsletter was not sent.",
            "sent": [],
            "failed": [],
        }
        return

    progress.progress(60, text=f"Analyzed {len(items)} innovations. Building HTML newsletter...")
    subject = st.session_state.subject

    progress.progress(80, text=f"Sending newsletter individually to {len(subscribers)} subscriber(s)...")
    report = send_newsletter_bulk(
        subscribers=subscribers,
        subject=subject,
        innovations=items,
        gmail_address=gmail_addr,
        gmail_app_password=gmail_pw,
        allow_duplicate_send=st.session_state.allow_resend,
    )
    st.session_state.last_report = report
    st.session_state.emails_sent_total += len(report.get("sent", []))
    progress.progress(100, text="Workflow completed.")


init_state()
subscribers = load_subscribers()

st.sidebar.title("InnovationRadar AI")
st.sidebar.caption("Discover. Analyze. Innovate.")
page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Innovation Discovery",
        "Subscriber Management",
        "Newsletter Preview",
        "Email Settings",
    ],
)

st.sidebar.divider()
st.sidebar.markdown(f"**Subscribers:** {len(subscribers)}")
st.sidebar.markdown(f"**Loaded innovations:** {len(st.session_state.innovations)}")
st.sidebar.markdown(f"**Analysis mode:** {'Gemini API' if st.session_state.use_gemini else 'Rule-based (free)'}")

# ---------------------------------------------------------------------------
# 1. Dashboard
# ---------------------------------------------------------------------------
if page == "Dashboard":
    st.title("InnovationRadar AI")
    st.caption("Automated multi-industry innovation discovery and Gmail newsletter delivery.")

    innovations = st.session_state.innovations
    industries_covered = len({i["industry"] for i in innovations})

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Innovations fetched", len(innovations))
    c2.metric("Industries covered", industries_covered)
    c3.metric("Total subscribers", len(subscribers))
    c4.metric("Emails successfully sent", st.session_state.emails_sent_total)

    st.divider()
    if st.session_state.last_report:
        rep = st.session_state.last_report
        if rep.get("status") == "completed":
            st.success(rep.get("message", "Completed"))
        elif rep.get("status") in ("duplicate_blocked", "warning"):
            st.warning(rep.get("message", "Skipped"))
        else:
            st.error(rep.get("message", "Failed"))

    st.subheader("Recent discoveries")
    if not innovations:
        st.info("No innovations fetched yet. Open Innovation Discovery to run Fetch Only or Fetch Innovations & Send Newsletter.")
    else:
        for item in innovations[:8]:
            with st.container(border=True):
                st.caption(f"{item['industry']} · {item['source']} · {item['published_at'][:10]}")
                st.markdown(f"**[{item['title']}]({item['url']})**")
                st.write(item["short_description"])
                st.caption(f"Key technology: {item['key_technology']} · Why it matters: {item['why_it_matters']}")

# ---------------------------------------------------------------------------
# 2. Innovation Discovery
# ---------------------------------------------------------------------------
elif page == "Innovation Discovery":
    st.title("Innovation Discovery")
    st.write("Select industries, filter by recency, and either fetch for review or run the complete automated fetch-and-send workflow.")

    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.session_state.selected_industries = st.multiselect(
            "Target industries",
            options=INDUSTRIES,
            default=st.session_state.selected_industries,
        )
    with col_b:
        st.session_state.days_back = st.selectbox(
            "Date filter (recency)",
            options=[3, 7, 14, 30],
            index=[3, 7, 14, 30].index(st.session_state.days_back),
            format_func=lambda d: f"Last {d} days",
        )
        st.session_state.use_gemini = st.checkbox(
            "Use Gemini API if GEMINI_API_KEY is set",
            value=st.session_state.use_gemini,
        )

    btn_col1, btn_col2, _ = st.columns([1.4, 1, 2])
    with btn_col1:
        if st.button("Fetch Innovations & Send Newsletter", type="primary", use_container_width=True):
            st.session_state.confirm_bulk_open = True
    with btn_col2:
        if st.button("Fetch Only", use_container_width=True):
            with st.spinner("Fetching and analyzing verified public RSS feeds..."):
                items = run_fetch_pipeline(
                    st.session_state.selected_industries,
                    st.session_state.days_back,
                    st.session_state.use_gemini,
                )
            st.success(f"Fetched {len(items)} deduplicated innovations ({st.session_state.duplicates_removed} duplicates removed).")

    if st.session_state.confirm_bulk_open:
        with st.container(border=True):
            st.warning(
                f"Confirm automated workflow: This will fetch the latest innovations across "
                f"{len(st.session_state.selected_industries)} industries, generate the HTML newsletter, "
                f"and immediately email all {len(subscribers)} subscriber(s) individually."
            )
            st.session_state.allow_resend = st.checkbox(
                "Allow resend if identical newsletter was previously sent",
                value=st.session_state.allow_resend,
            )
            c_yes, c_no, _ = st.columns([1, 1, 3])
            with c_yes:
                if st.button("Confirm & Run Workflow", type="primary"):
                    st.session_state.confirm_bulk_open = False
                    run_automated_workflow()
            with c_no:
                if st.button("Cancel"):
                    st.session_state.confirm_bulk_open = False
                    st.rerun()

    if st.session_state.last_report:
        rep = st.session_state.last_report
        with st.expander("Latest workflow report", expanded=True):
            st.write(rep.get("message", ""))
            if rep.get("sent"):
                st.write("Delivered:", ", ".join(s["email"] for s in rep["sent"]))
            if rep.get("failed"):
                st.write("Failed:", rep["failed"])

    search_q = st.text_input("Search fetched innovations", placeholder="Filter by title, technology, source, or industry")
    shown = st.session_state.innovations
    if search_q.strip():
        q = search_q.lower().strip()
        shown = [
            i for i in shown
            if q in i["title"].lower()
            or q in i["industry"].lower()
            or q in i["source"].lower()
            or q in i["short_description"].lower()
            or q in i["key_technology"].lower()
        ]

    st.caption(f"Showing {len(shown)} innovation(s).")
    for item in shown:
        with st.container(border=True):
            st.caption(f"{item['industry']} · {item['source']} · {item['published_at'][:10]} · {item['analysis_mode']}")
            st.markdown(f"#### [{item['title']}]({item['url']})")
            st.write(item["short_description"])
            m1, m2 = st.columns(2)
            with m1:
                st.markdown(f"**Key technology:** {item['key_technology']}")
                st.markdown(f"**Real-world applications:** {item['real_world_applications']}")
            with m2:
                st.markdown(f"**Why it matters:** {item['why_it_matters']}")
                st.markdown(f"[Read original article]({item['url']})")

# ---------------------------------------------------------------------------
# 3. Subscriber Management (JSON only)
# ---------------------------------------------------------------------------
elif page == "Subscriber Management":
    st.title("Subscriber Management")
    st.caption("Persisted in local JSON (`subscribers.json`). No database required.")

    with st.form("add_subscriber_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 2, 1])
        new_name = c1.text_input("Name", placeholder="Jane Doe")
        new_email = c2.text_input("Email address", placeholder="jane@example.com")
        submitted = c3.form_submit_button("Add subscriber", use_container_width=True)
        if submitted:
            ok, msg, subscribers = add_subscriber(new_name, new_email)
            st.success(msg) if ok else st.error(msg)

    st.divider()
    col_imp, col_exp = st.columns(2)
    with col_imp:
        uploaded = st.file_uploader("Import subscribers from CSV (columns: name, email)", type=["csv"])
        if uploaded is not None:
            content = uploaded.read().decode("utf-8", errors="ignore")
            added, dupes, invalid, subscribers = import_subscribers_csv(content)
            st.info(f"Import complete: {added} added, {dupes} duplicates skipped, {invalid} invalid rows.")
    with col_exp:
        csv_data = export_subscribers_csv(subscribers)
        st.download_button(
            "Export subscribers as CSV",
            data=csv_data,
            file_name="innovationradar_subscribers.csv",
            mime="text/csv",
        )

    st.subheader(f"Active subscribers ({len(subscribers)})")
    if not subscribers:
        st.info("No subscribers yet. Add one above or import a CSV file.")
    else:
        for sub in list(subscribers):
            r1, r2, r3 = st.columns([2, 3, 1])
            r1.write(sub["name"])
            r2.write(sub["email"])
            if r3.button("Remove", key=f"rm_{sub['email']}"):
                ok, msg, _ = remove_subscriber(sub["email"])
                st.toast(msg)
                st.rerun()

# ---------------------------------------------------------------------------
# 4. Newsletter Preview
# ---------------------------------------------------------------------------
elif page == "Newsletter Preview":
    st.title("Newsletter Preview")
    st.session_state.subject = st.text_input("Email subject line", value=st.session_state.subject)
    innovations = st.session_state.innovations
    st.caption(
        f"Recipients count: {len(subscribers)} subscriber(s) · "
        f"Innovations included: {len(innovations)} · "
        f"Content hash: {compute_newsletter_hash(st.session_state.subject, innovations)}"
    )

    if not innovations:
        st.info("Fetch innovations first to preview the rendered HTML newsletter.")
    else:
        sender_addr, _ = get_smtp_credentials(st.session_state.get("ui_gmail_address"))
        preview_html = render_newsletter_html(
            subject=st.session_state.subject,
            innovations=innovations,
            sender_email=sender_addr,
            recipient_name="Subscriber",
        )
        st.components.v1.html(preview_html, height=760, scrolling=True)

# ---------------------------------------------------------------------------
# 5. Email Settings
# ---------------------------------------------------------------------------
elif page == "Email Settings":
    st.title("Email Settings")
    st.caption(f"Gmail SMTP endpoint: {SMTP_SERVER}:{SMTP_PORT} (STARTTLS)")

    env_addr, env_pw = get_smtp_credentials()
    st.text_input(
        "Gmail address (defaults to GMAIL_ADDRESS env var)",
        value=st.session_state.get("ui_gmail_address", env_addr),
        key="ui_gmail_address",
    )
    st.text_input(
        "Gmail App Password (defaults to GMAIL_APP_PASSWORD env var)",
        type="password",
        value=st.session_state.get("ui_gmail_password", env_pw),
        key="ui_gmail_password",
        help="Use a 16-character Gmail App Password from Google Account Security > 2-Step Verification > App passwords.",
    )

    st.divider()
    test_recipient = st.text_input("Test email recipient", placeholder="you@example.com")
    if st.button("Send Test Email"):
        addr, pw = get_smtp_credentials(
            st.session_state.get("ui_gmail_address"),
            st.session_state.get("ui_gmail_password"),
        )
        sample_items = st.session_state.innovations[:3] or [
            {
                "title": "InnovationRadar AI SMTP Test",
                "industry": "General Science and Technology",
                "source": "InnovationRadar AI",
                "published_at": datetime.now(timezone.utc).isoformat(),
                "url": "https://example.org",
                "short_description": "This confirms your Gmail SMTP settings are working correctly.",
                "key_technology": "Gmail STARTTLS",
                "real_world_applications": "Automated innovation newsletter delivery.",
                "why_it_matters": "Verifies email delivery before sending to your full subscriber list.",
            }
        ]
        html_body = render_newsletter_html(
            subject="[Test] InnovationRadar AI Newsletter",
            innovations=sample_items,
            sender_email=addr,
            recipient_name="Administrator",
        )
        ok, msg = send_single_email(test_recipient, "[Test] InnovationRadar AI Newsletter", html_body, addr, pw)
        if ok:
            st.success(f"Test email sent to {test_recipient}.")
            st.info(msg)
        else:
            st.error(f"Test failed: {msg}")
