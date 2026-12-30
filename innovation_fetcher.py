"""
InnovationRadar AI - Innovation Fetcher Module
Fetches recent innovations from verified public RSS feeds and public web pages
using feedparser, requests, and BeautifulSoup.
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Dict, List, Optional
from urllib.parse import urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

INDUSTRIES: List[str] = [
    "Electrical Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
    "Software Engineering",
    "Artificial Intelligence",
    "Agriculture",
    "Robotics",
    "Renewable Energy",
    "Healthcare Technology",
    "Aerospace",
    "Automotive",
    "Construction Technology",
    "Environmental Technology",
    "General Science and Technology",
]

# Verified public RSS feeds mapped to primary industry categories.
# Articles are further reclassified by title/summary keywords.
RSS_SOURCES: List[Dict[str, str]] = [
    {
        "name": "IEEE Spectrum",
        "url": "https://spectrum.ieee.org/feeds/feed.rss",
        "default_industry": "Electrical Engineering",
    },
    {
        "name": "MIT Technology Review",
        "url": "https://www.technologyreview.com/feed/",
        "default_industry": "General Science and Technology",
    },
    {
        "name": "TechCrunch",
        "url": "https://techcrunch.com/feed/",
        "default_industry": "Software Engineering",
    },
    {
        "name": "Hacker News",
        "url": "https://hnrss.org/frontpage",
        "default_industry": "Software Engineering",
    },
    {
        "name": "arXiv CS & AI",
        "url": "https://rss.arxiv.org/rss/cs.AI",
        "default_industry": "Artificial Intelligence",
    },
    {
        "name": "arXiv Robotics",
        "url": "https://rss.arxiv.org/rss/cs.RO",
        "default_industry": "Robotics",
    },
    {
        "name": "NASA Breaking News",
        "url": "https://www.nasa.gov/rss/dyn/breaking_news.rss",
        "default_industry": "Aerospace",
    },
    {
        "name": "Google Research Blog",
        "url": "https://research.google/blog/rss/",
        "default_industry": "Artificial Intelligence",
    },
    {
        "name": "Engineering.com",
        "url": "https://www.engineering.com/feed/",
        "default_industry": "Mechanical Engineering",
    },
    {
        "name": "ScienceDaily Technology",
        "url": "https://www.sciencedaily.com/rss/matter_energy/technology.xml",
        "default_industry": "General Science and Technology",
    },
    {
        "name": "ScienceDaily Clean Energy",
        "url": "https://www.sciencedaily.com/rss/earth_climate/renewable_energy.xml",
        "default_industry": "Renewable Energy",
    },
    {
        "name": "ScienceDaily Agriculture",
        "url": "https://www.sciencedaily.com/rss/plants_animals/agriculture_and_food.xml",
        "default_industry": "Agriculture",
    },
    {
        "name": "ScienceDaily Health Tech",
        "url": "https://www.sciencedaily.com/rss/health_medicine/medical_devices.xml",
        "default_industry": "Healthcare Technology",
    },
    {
        "name": "ScienceDaily Environment",
        "url": "https://www.sciencedaily.com/rss/earth_climate/environmental_science.xml",
        "default_industry": "Environmental Technology",
    },
    {
        "name": "FAO News",
        "url": "https://www.fao.org/feeds/fao-newsroom-rss/en/",
        "default_industry": "Agriculture",
    },
    {
        "name": "CleanTechnica",
        "url": "https://cleantechnica.com/feed/",
        "default_industry": "Automotive",
    },
]

REQUEST_HEADERS = {
    "User-Agent": (
        "InnovationRadarAI/1.0 (+https://example.org/innovation-radar; "
        "educational newsletter aggregator)"
    )
}


def strip_html(raw_html: str) -> str:
    """Clean HTML markup into concise plain text."""
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    text = soup.get_text(separator=" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def normalize_url(url: str) -> str:
    """Normalize URL for duplicate detection."""
    if not url:
        return ""
    parsed = urlparse(url.strip())
    return f"{parsed.netloc.lower()}{parsed.path.rstrip('/')}".strip()


def title_fingerprint(title: str) -> str:
    """Create a normalized hash for deduplicating identical headlines."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
    return hashlib.sha1(cleaned.encode("utf-8")).hexdigest()


def parse_entry_date(entry: Dict) -> datetime:
    """Parse RSS entry publication timestamp safely into UTC datetime."""
    for field in ("published", "updated", "created"):
        raw = entry.get(field)
        if not raw:
            continue
        try:
            dt = parsedate_to_datetime(raw)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except Exception:
            pass
    for field in ("published_parsed", "updated_parsed"):
        parsed = entry.get(field)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    return datetime.now(timezone.utc)


def fetch_github_trending(max_items: int = 6, timeout: int = 10) -> List[Dict]:
    """
    Fetch public GitHub Trending repositories respectfully as supplemental
    Software Engineering / AI discoveries.
    """
    results: List[Dict] = []
    url = "https://github.com/trending"
    try:
        resp = requests.get(url, headers=REQUEST_HEADERS, timeout=timeout)
        if resp.status_code != 200:
            return results
        soup = BeautifulSoup(resp.text, "html.parser")
        rows = soup.select("article.Box-row")[:max_items]
        now_iso = datetime.now(timezone.utc).isoformat()
        for row in rows:
            link_tag = row.select_one("h2 a")
            if not link_tag:
                continue
            repo_path = link_tag.get("href", "").strip()
            repo_name = re.sub(r"\s+", "", link_tag.get_text(" ", strip=True))
            desc_tag = row.select_one("p")
            desc = (
                desc_tag.get_text(" ", strip=True)
                if desc_tag
                else f"Trending open-source repository {repo_name} on GitHub."
            )
            stars_tag = row.select_one("span.d-inline-block.float-sm-right")
            stars_note = f" ({stars_tag.get_text(' ', strip=True)})" if stars_tag else ""
            results.append(
                {
                    "title": f"{repo_name}{stars_note}",
                    "source": "GitHub Trending",
                    "url": f"https://github.com{repo_path}",
                    "published_at": now_iso,
                    "raw_summary": desc[:420],
                    "default_industry": "Software Engineering",
                }
            )
    except Exception:
        # Silently skip if network or site structure changes.
        pass
    return results


def fetch_innovations(
    selected_industries: Optional[List[str]] = None,
    days_back: int = 14,
    max_per_source: int = 6,
    include_github_trending: bool = True,
    timeout: int = 12,
) -> Dict[str, object]:
    """
    Fetch innovations from verified RSS feeds and GitHub Trending, remove
    duplicates, and filter by recency.

    Returns a dictionary containing:
      - articles: deduplicated list of raw article dicts
      - source_report: list of per-source status dicts
      - duplicates_removed: count of duplicates eliminated
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, days_back))
    seen_urls = set()
    seen_titles = set()
    articles: List[Dict] = []
    source_report: List[Dict] = []
    duplicates_removed = 0

    for src in RSS_SOURCES:
        name = src["name"]
        url = src["url"]
        fetched_count = 0
        status = "ok"
        error_msg = ""

        try:
            resp = requests.get(url, headers=REQUEST_HEADERS, timeout=timeout)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
            entries = feed.entries[: max_per_source * 2]

            for entry in entries:
                title = strip_html(entry.get("title", ""))
                link = (entry.get("link") or "").strip()
                if not title or not link or not link.startswith(("http://", "https://")):
                    continue

                pub_dt = parse_entry_date(entry)
                if pub_dt < cutoff:
                    continue

                norm_url = normalize_url(link)
                t_hash = title_fingerprint(title)
                if norm_url in seen_urls or t_hash in seen_titles:
                    duplicates_removed += 1
                    continue

                raw_desc = entry.get("summary") or entry.get("description") or ""
                clean_desc = strip_html(raw_desc)
                if len(clean_desc) > 500:
                    clean_desc = clean_desc[:497].rsplit(" ", 1)[0] + "..."
                if not clean_desc:
                    clean_desc = f"Recent engineering update published by {name}."

                seen_urls.add(norm_url)
                seen_titles.add(t_hash)
                articles.append(
                    {
                        "title": title,
                        "source": name,
                        "url": link,
                        "published_at": pub_dt.isoformat(),
                        "raw_summary": clean_desc,
                        "default_industry": src["default_industry"],
                    }
                )
                fetched_count += 1
                if fetched_count >= max_per_source:
                    break
        except Exception as exc:
            status = "error"
            error_msg = str(exc)[:140]

        source_report.append(
            {
                "name": name,
                "url": url,
                "status": status,
                "count": fetched_count,
                "error": error_msg,
            }
        )

    if include_github_trending:
        gh_items = fetch_github_trending(max_items=5, timeout=timeout)
        gh_kept = 0
        for item in gh_items:
            norm_url = normalize_url(item["url"])
            t_hash = title_fingerprint(item["title"])
            if norm_url in seen_urls or t_hash in seen_titles:
                duplicates_removed += 1
                continue
            seen_urls.add(norm_url)
            seen_titles.add(t_hash)
            articles.append(item)
            gh_kept += 1
        source_report.append(
            {
                "name": "GitHub Trending",
                "url": "https://github.com/trending",
                "status": "ok" if gh_kept > 0 else "warning",
                "count": gh_kept,
                "error": "" if gh_kept > 0 else "No repositories returned",
            }
        )

    # Sort newest first
    articles.sort(key=lambda item: item.get("published_at", ""), reverse=True)

    return {
        "articles": articles,
        "source_report": source_report,
        "duplicates_removed": duplicates_removed,
        "selected_industries": selected_industries or INDUSTRIES,
    }
