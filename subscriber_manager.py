"""
InnovationRadar AI - Subscriber Manager (JSON Persistence Only)
No database is used. Subscribers are stored as a simple Python list persisted
to a local JSON file (`subscribers.json`).
"""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
DEFAULT_FILE = Path(__file__).parent / "subscribers.json"


def is_valid_email(email: str) -> bool:
    """Validate email format."""
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def load_subscribers(filepath: Path = DEFAULT_FILE) -> List[Dict[str, str]]:
    """Load subscriber list from local JSON file."""
    if not filepath.exists():
        return []
    try:
        data = json.loads(filepath.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        cleaned: List[Dict[str, str]] = []
        seen = set()
        for item in data:
            if not isinstance(item, dict):
                continue
            email = str(item.get("email", "")).strip().lower()
            name = str(item.get("name", "")).strip() or email.split("@")[0]
            if is_valid_email(email) and email not in seen:
                seen.add(email)
                cleaned.append({"name": name, "email": email})
        return cleaned
    except Exception:
        return []


def save_subscribers(subscribers: List[Dict[str, str]], filepath: Path = DEFAULT_FILE) -> None:
    """Persist subscriber list cleanly to local JSON file."""
    filepath.write_text(json.dumps(subscribers, indent=2, ensure_ascii=False), encoding="utf-8")


def add_subscriber(
    name: str,
    email: str,
    filepath: Path = DEFAULT_FILE,
) -> Tuple[bool, str, List[Dict[str, str]]]:
    """Validate and add a single subscriber if not already present."""
    clean_email = (email or "").strip().lower()
    clean_name = (name or "").strip()

    if not clean_name:
        return False, "Please enter a subscriber name.", load_subscribers(filepath)
    if not is_valid_email(clean_email):
        return False, f"'{email}' is not a valid email address.", load_subscribers(filepath)

    subscribers = load_subscribers(filepath)
    if any(s["email"].lower() == clean_email for s in subscribers):
        return False, f"'{clean_email}' is already subscribed.", subscribers

    subscribers.append({"name": clean_name, "email": clean_email})
    save_subscribers(subscribers, filepath)
    return True, f"Added {clean_name} ({clean_email}).", subscribers


def remove_subscriber(
    email: str,
    filepath: Path = DEFAULT_FILE,
) -> Tuple[bool, str, List[Dict[str, str]]]:
    """Remove a subscriber by email address."""
    target = (email or "").strip().lower()
    subscribers = load_subscribers(filepath)
    updated = [s for s in subscribers if s["email"].lower() != target]
    if len(updated) == len(subscribers):
        return False, f"Subscriber '{target}' not found.", subscribers

    save_subscribers(updated, filepath)
    return True, f"Removed {target}.", updated


def import_subscribers_csv(
    csv_text: str,
    filepath: Path = DEFAULT_FILE,
) -> Tuple[int, int, int, List[Dict[str, str]]]:
    """
    Import subscribers from CSV text containing 'name' and 'email' columns
    (case-insensitive). Returns (added, duplicates, invalid, updated_list).
    """
    subscribers = load_subscribers(filepath)
    existing = {s["email"].lower() for s in subscribers}
    added = 0
    duplicates = 0
    invalid = 0

    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    for row in reader:
        lower_row = {str(k).strip().lower(): str(v or "").strip() for k, v in row.items() if k}
        email = lower_row.get("email", "").lower()
        name = lower_row.get("name", "") or (email.split("@")[0] if email else "Subscriber")

        if not is_valid_email(email):
            invalid += 1
            continue
        if email in existing:
            duplicates += 1
            continue

        subscribers.append({"name": name, "email": email})
        existing.add(email)
        added += 1

    if added > 0:
        save_subscribers(subscribers, filepath)
    return added, duplicates, invalid, subscribers


def export_subscribers_csv(subscribers: List[Dict[str, str]]) -> str:
    """Export subscriber list as CSV string."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["name", "email"])
    writer.writeheader()
    for sub in subscribers:
        writer.writerow({"name": sub.get("name", ""), "email": sub.get("email", "")})
    return output.getvalue()
