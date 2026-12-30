"""
InnovationRadar AI - Gmail SMTP Email Sender Module
Sends individual responsive HTML newsletters via smtp.gmail.com:587 using
environment variables (never hardcoded credentials). Includes duplicate-send
protection and per-recipient error handling.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import smtplib
import ssl
from collections import defaultdict
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from subscriber_manager import is_valid_email

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
TEMPLATE_FILE = Path(__file__).parent / "newsletter_template.html"
HISTORY_FILE = Path(__file__).parent / "sent_history.json"


def compute_newsletter_hash(subject: str, innovations: List[Dict]) -> str:
    """Generate a fingerprint of the newsletter content to avoid accidental resends."""
    urls = sorted(item.get("url", "") for item in innovations)
    payload = f"{subject}||{'|'.join(urls)}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def load_sent_history() -> List[Dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_sent_history(history: List[Dict]) -> None:
    HISTORY_FILE.write_text(json.dumps(history[-50:], indent=2), encoding="utf-8")


def was_recently_sent(content_hash: str) -> bool:
    history = load_sent_history()
    return any(entry.get("hash") == content_hash for entry in history)


def _format_display_date(iso_date: str) -> str:
    if not iso_date:
        return "Recent"
    try:
        dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        return dt.strftime("%b %d, %Y")
    except Exception:
        return iso_date[:10]


def render_newsletter_html(
    subject: str,
    innovations: List[Dict],
    sender_email: Optional[str] = None,
    recipient_name: str = "Subscriber",
) -> str:
    """Render the responsive HTML email newsletter safely with HTML escaping."""
    grouped: Dict[str, List[Dict]] = defaultdict(list)
    for item in innovations:
        grouped[item.get("industry", "General Science and Technology")].append(item)

    sections_html: List[str] = []
    for industry in sorted(grouped.keys()):
        items = grouped[industry]
        cards_html: List[str] = []
        for entry in items:
            safe_title = html.escape(entry.get("title", "Untitled"))
            safe_url = entry.get("url", "#")
            if not safe_url.startswith(("http://", "https://")):
                safe_url = "#"
            safe_url = html.escape(safe_url, quote=True)
            safe_source = html.escape(entry.get("source", "Public Source"))
            safe_date = html.escape(_format_display_date(entry.get("published_at", "")))
            safe_desc = html.escape(entry.get("short_description", ""))
            safe_tech = html.escape(entry.get("key_technology", "Emerging Technology"))
            safe_apps = html.escape(entry.get("real_world_applications", ""))
            safe_why = html.escape(entry.get("why_it_matters", ""))

            cards_html.append(
                f"""
                <tr>
                  <td style="padding: 18px 0; border-bottom: 1px solid #e2e8f0;">
                    <div style="font-size: 12px; color: #64748b; margin-bottom: 6px;">
                      {safe_source} &middot; {safe_date}
                    </div>
                    <h3 style="margin: 0 0 8px 0; font-size: 17px; line-height: 1.35; color: #0f172a;">
                      <a href="{safe_url}" style="color: #0f172a; text-decoration: none;">{safe_title}</a>
                    </h3>
                    <p style="margin: 0 0 10px 0; font-size: 14px; line-height: 1.6; color: #334155;">
                      {safe_desc}
                    </p>
                    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size: 13px; color: #334155; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px;">
                      <tr>
                        <td style="padding: 10px 12px;">
                          <div style="margin-bottom: 4px;"><strong style="color: #0f172a;">Key technology:</strong> {safe_tech}</div>
                          <div style="margin-bottom: 4px;"><strong style="color: #0f172a;">Applications:</strong> {safe_apps}</div>
                          <div><strong style="color: #0f172a;">Why it matters:</strong> {safe_why}</div>
                        </td>
                      </tr>
                    </table>
                    <div style="margin-top: 10px;">
                      <a href="{safe_url}" style="font-size: 13px; font-weight: 600; color: #1d4ed8; text-decoration: none;">Read original article &rarr;</a>
                    </div>
                  </td>
                </tr>
                """
            )

        sections_html.append(
            f"""
            <div style="margin-top: 28px;">
              <h2 style="margin: 0 0 8px 0; font-size: 15px; font-weight: 700; color: #1e3a5f; border-bottom: 2px solid #0f172a; padding-bottom: 6px;">
                {html.escape(industry)} ({len(items)})
              </h2>
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0">
                {''.join(cards_html)}
              </table>
            </div>
            """
        )

    date_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    unsubscribe_contact = html.escape(sender_email or os.getenv("GMAIL_ADDRESS", "the newsletter administrator"))

    template = (
        TEMPLATE_FILE.read_text(encoding="utf-8")
        if TEMPLATE_FILE.exists()
        else "<html><body><h1>{{SUBJECT}}</h1>{{SECTIONS}}</body></html>"
    )

    return (
        template.replace("{{SUBJECT}}", html.escape(subject))
        .replace("{{DATE}}", html.escape(date_str))
        .replace("{{RECIPIENT_NAME}}", html.escape(recipient_name))
        .replace("{{TOTAL_COUNT}}", str(len(innovations)))
        .replace("{{INDUSTRY_COUNT}}", str(len(grouped)))
        .replace("{{SECTIONS}}", "\n".join(sections_html))
        .replace("{{UNSUBSCRIBE_EMAIL}}", unsubscribe_contact)
    )


def get_smtp_credentials(
    gmail_address: Optional[str] = None,
    gmail_app_password: Optional[str] = None,
) -> Tuple[str, str]:
    """Read Gmail credentials from arguments or environment variables."""
    address = (gmail_address or os.getenv("GMAIL_ADDRESS") or "").strip()
    password = (gmail_app_password or os.getenv("GMAIL_APP_PASSWORD") or "").replace(" ", "").strip()
    return address, password


def send_single_email(
    recipient_email: str,
    subject: str,
    html_body: str,
    gmail_address: str,
    gmail_app_password: str,
):
    if not is_valid_email(recipient_email):
        return False, "Invalid email address"

    if not gmail_address or not gmail_app_password:
        return False, "Gmail credentials are missing"

    msg = MIMEMultipart("alternative")
    msg["From"] = f"InnovationRadar AI <{gmail_address}>"
    msg["To"] = recipient_email
    msg["Subject"] = subject

    msg.attach(MIMEText(subject, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    context = ssl.create_default_context()
    errors = []

    # Try Gmail SSL port 465 first
    try:
        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=30,
            context=context
        ) as server:
            server.ehlo()
            server.login(gmail_address, gmail_app_password)
            server.sendmail(
                gmail_address,
                [recipient_email],
                msg.as_string()
            )

        return True, "Email sent successfully using SSL port 465"

    except Exception as exc:
        errors.append(f"Port 465: {type(exc).__name__}: {exc}")

    # Fallback to STARTTLS port 587
    try:
        with smtplib.SMTP(
            "smtp.gmail.com",
            587,
            timeout=30
        ) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(gmail_address, gmail_app_password)
            server.sendmail(
                gmail_address,
                [recipient_email],
                msg.as_string()
            )

        return True, "Email sent successfully using STARTTLS port 587"

    except Exception as exc:
        errors.append(f"Port 587: {type(exc).__name__}: {exc}")

    return False, "Both Gmail SMTP connections failed:\n" + "\n".join(errors)


def send_newsletter_bulk(
    subscribers: List[Dict[str, str]],
    subject: str,
    innovations: List[Dict],
    gmail_address: Optional[str] = None,
    gmail_app_password: Optional[str] = None,
    allow_duplicate_send: bool = False,
) -> Dict:
    """
    Send the newsletter individually to every valid subscriber in the list.
    Never exposes subscriber addresses to other recipients.
    Continues delivery if an individual recipient fails.
    """
    sender, app_password = get_smtp_credentials(gmail_address, gmail_app_password)
    content_hash = compute_newsletter_hash(subject, innovations)

    if not sender or not app_password:
        return {
            "status": "error",
            "message": "Gmail credentials are not configured. Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD.",
            "sent": [],
            "failed": [],
            "skipped_duplicate": False,
        }

    if not allow_duplicate_send and was_recently_sent(content_hash):
        return {
            "status": "duplicate_blocked",
            "message": "This exact newsletter was already sent. Enable 'Allow resend' to send again.",
            "sent": [],
            "failed": [],
            "skipped_duplicate": True,
        }

    sent: List[Dict] = []
    failed: List[Dict] = []

    for sub in subscribers:
        email = str(sub.get("email", "")).strip()
        name = str(sub.get("name", "Subscriber")).strip()
        if not is_valid_email(email):
            failed.append({"name": name, "email": email, "error": "Invalid email address"})
            continue

        html_body = render_newsletter_html(
            subject=subject,
            innovations=innovations,
            sender_email=sender,
            recipient_name=name,
        )
        ok, info = send_single_email(
            recipient_email=email,
            subject=subject,
            html_body=html_body,
            gmail_address=sender,
            gmail_app_password=app_password,
        )
        if ok:
            sent.append({"name": name, "email": email})
        else:
            failed.append({"name": name, "email": email, "error": info})

    if sent:
        history = load_sent_history()
        history.append(
            {
                "hash": content_hash,
                "subject": subject,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "sent_count": len(sent),
                "failed_count": len(failed),
            }
        )
        save_sent_history(history)

    return {
        "status": "completed",
        "message": f"Delivered to {len(sent)} subscriber(s), {len(failed)} failed.",
        "sent": sent,
        "failed": failed,
        "skipped_duplicate": False,
        "hash": content_hash,
    }
