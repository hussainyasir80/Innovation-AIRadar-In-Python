"""
InnovationRadar AI - Innovation Analyzer Module
Supports both:
  1. Zero-AI-API rule-based classification and analysis (default, free)
  2. Optional Google Gemini API analysis via GEMINI_API_KEY
"""

from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional

INDUSTRY_KEYWORDS: Dict[str, List[str]] = {
    "Artificial Intelligence": [
        "ai", "llm", "machine learning", "neural", "deep learning", "transformer",
        "generative", "agent", "diffusion", "inference", "foundation model", "multimodal",
        "computer vision", "nlp", "gemini", "openai", "benchmark",
    ],
    "Robotics": [
        "robot", "robotics", "humanoid", "autonomous", "drone", "uav", "actuator",
        "manipulation", "exoskeleton", "lidar", "slam", "gripper", "mobile robot",
    ],
    "Renewable Energy": [
        "solar", "wind turbine", "photovoltaic", "battery", "solid-state", "grid",
        "hydrogen", "fuel cell", "geothermal", "fusion", "energy storage", "renewable",
        "perovskite", "inverter",
    ],
    "Electrical Engineering": [
        "circuit", "semiconductor", "chip", "transistor", "rf", "power electronics",
        "antenna", "pcb", "voltage", "microgrid", "photonics", "silicon", "fpga", "ieee",
        "wireless", "sensor", "quantum",
    ],
    "Mechanical Engineering": [
        "turbine", "thermodynamic", "cnc", "bearing", "composite", "alloy", "fluid",
        "heat exchanger", "additive manufacturing", "3d printing", "fea", "cad",
        "actuator", "mechanical", "propulsion",
    ],
    "Civil Engineering": [
        "bridge", "concrete", "seismic", "structural", "highway", "tunnel", "dam",
        "geotechnical", "infrastructure", "asphalt", "urban planning", "water treatment",
        "asce", "flood",
    ],
    "Construction Technology": [
        "construction", "bim", "prefab", "modular building", "excavator", "site safety",
        "digital twin", "scaffolding", "cement", "masonry", "real estate tech", "building",
    ],
    "Software Engineering": [
        "software", "compiler", "rust", "python", "typescript", "javascript", "open-source",
        "github", "api", "kubernetes", "cloud", "database", "cybersecurity", "encryption",
        "linux", "webassembly", "developer", "framework",
    ],
    "Agriculture": [
        "crop", "farm", "agriculture", "soil", "irrigation", "precision farming", "seed",
        "livestock", "greenhouse", "fertilizer", "harvest", "agritech", "food security",
        "drought",
    ],
    "Healthcare Technology": [
        "medical", "clinical", "hospital", "diagnostic", "biotech", "mri", "wearable",
        "patient", "surgical", "genomic", "therapy", "vaccine", "health", "drug discovery",
        "implant", "imaging",
    ],
    "Aerospace": [
        "nasa", "spacecraft", "rocket", "satellite", "orbit", "launch", "lunar", "mars",
        "aviation", "aircraft", "supersonic", "avionics", "telescope", "aerospace",
        "propellant", "eva",
    ],
    "Automotive": [
        "ev", "electric vehicle", "automotive", "self-driving", "charging", "tesla",
        "sedan", "powertrain", "adas", "fleet", "hybrid", "lithium-ion", "car", "truck",
        "autonomous vehicle",
    ],
    "Environmental Technology": [
        "climate", "carbon capture", "recycling", "plastic", "decarbonization", "emission",
        "sustainability", "ocean", "air quality", "waste", "desalination", "biodiversity",
        "pollution", "methane", "water",
    ],
}

INDUSTRY_APPLICATIONS: Dict[str, str] = {
    "Artificial Intelligence": "Enterprise automation, scientific research acceleration, and assistive software tools.",
    "Robotics": "Warehouse logistics, industrial assembly, field inspection, and hazardous environment operations.",
    "Renewable Energy": "Utility-scale power generation, resilient microgrids, and long-duration energy storage.",
    "Electrical Engineering": "High-efficiency electronics, next-generation communications, and smart grid hardware.",
    "Mechanical Engineering": "Precision manufacturing, thermal management, and lightweight structural systems.",
    "Civil Engineering": "Durable transport networks, climate-resilient cities, and municipal water systems.",
    "Construction Technology": "Faster modular project delivery, safer job sites, and lower-carbon building materials.",
    "Software Engineering": "Developer productivity, reliable distributed systems, and secure cloud infrastructure.",
    "Agriculture": "Precision crop monitoring, reduced water and fertilizer waste, and resilient food supply chains.",
    "Healthcare Technology": "Earlier clinical diagnostics, minimally invasive care, and improved patient monitoring.",
    "Aerospace": "Lower-cost orbital access, deep-space exploration, and cleaner commercial aviation.",
    "Automotive": "Longer-range electric mobility, faster charging networks, and safer driver-assistance systems.",
    "Environmental Technology": "Industrial emissions reduction, circular material recovery, and cleaner water/air systems.",
    "General Science and Technology": "Cross-disciplinary R&D, commercial prototyping, and industrial modernization.",
}

INDUSTRY_WHY_MATTERS: Dict[str, str] = {
    "Artificial Intelligence": "Shifts AI systems from experimental demos toward measurable productivity and scientific discovery.",
    "Robotics": "Lowers cost and physical risk for repetitive or precision-sensitive real-world tasks.",
    "Renewable Energy": "Accelerates grid decarbonization while reducing long-term energy generation costs.",
    "Electrical Engineering": "Expands compute, sensing, and power efficiency limits for modern connected hardware.",
    "Mechanical Engineering": "Improves system durability, energy efficiency, and manufacturability at industrial scale.",
    "Civil Engineering": "Extends the service life of critical public infrastructure under changing climate stress.",
    "Construction Technology": "Addresses chronic labor shortages, schedule delays, and embodied carbon in construction.",
    "Software Engineering": "Enables engineering teams to ship faster, safer, and more maintainable digital products.",
    "Agriculture": "Helps growers maintain yields while adapting to tighter water, climate, and cost constraints.",
    "Healthcare Technology": "Improves diagnostic accuracy and expands access to timely, targeted medical interventions.",
    "Aerospace": "Unlocks new scientific observations, resilient communications, and safer flight technologies.",
    "Automotive": "Speeds up the transition toward cleaner, lower-maintenance, and safer transportation.",
    "Environmental Technology": "Turns regulatory and sustainability targets into deployable, economically viable solutions.",
    "General Science and Technology": "Highlights emerging technical shifts that may reshape multiple industries over the next 2–5 years.",
}


def classify_industry(title: str, summary: str, default_industry: str) -> str:
    """Classify an article into one of the 14 supported industries using keyword scoring."""
    combined = f"{title} {summary}".lower()
    best_industry = default_industry
    best_score = 0

    for industry, keywords in INDUSTRY_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if len(kw) <= 3:
                if re.search(rf"\b{re.escape(kw)}\b", combined):
                    score += 2
            elif kw in combined:
                score += 2 if kw in title.lower() else 1
        if score > best_score:
            best_score = score
            best_industry = industry

    return best_industry


def extract_key_technology(title: str, summary: str, industry: str) -> str:
    """Extract a concrete technology phrase without fabricating facts."""
    combined = f"{title}. {summary}"
    for kw in INDUSTRY_KEYWORDS.get(industry, []):
        if len(kw) >= 4 and kw in combined.lower():
            return kw.title()
    # Fallback to capitalized multi-word phrase or concise title segment
    short_title = re.sub(r"[:|\-–].*$", "", title).strip()
    words = short_title.split()
    return " ".join(words[:5]) if words else industry


def analyze_with_rules(article: Dict) -> Dict:
    """Zero-AI-API rule-based innovation analysis grounded strictly in article text."""
    title = article.get("title", "").strip()
    raw_summary = article.get("raw_summary", "").strip()
    source = article.get("source", "Public Source")
    default_industry = article.get("default_industry", "General Science and Technology")

    industry = classify_industry(title, raw_summary, default_industry)
    key_tech = extract_key_technology(title, raw_summary, industry)

    short_description = raw_summary
    if len(short_description) > 260:
        short_description = short_description[:257].rsplit(" ", 1)[0] + "..."

    return {
        "title": title,
        "industry": industry,
        "source": source,
        "published_at": article.get("published_at", ""),
        "url": article.get("url", ""),
        "short_description": short_description or f"Reported by {source}.",
        "key_technology": key_tech,
        "real_world_applications": INDUSTRY_APPLICATIONS.get(
            industry, INDUSTRY_APPLICATIONS["General Science and Technology"]
        ),
        "why_it_matters": INDUSTRY_WHY_MATTERS.get(
            industry, INDUSTRY_WHY_MATTERS["General Science and Technology"]
        ),
        "analysis_mode": "rule-based",
    }


def analyze_with_gemini(
    articles: List[Dict],
    api_key: Optional[str] = None,
    model_name: str = "gemini-2.5-flash",
) -> List[Dict]:
    """
    Optional Gemini-powered analysis. Falls back cleanly to rule-based analysis
    if the key is absent, the package is missing, or the API call fails.
    """
    key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    base_results = [analyze_with_rules(a) for a in articles]

    if not key or not articles:
        return base_results

    try:
        from google import genai
    except ImportError:
        return base_results

    try:
        client = genai.Client(api_key=key)
        batch = base_results[:20]
        payload = [
            {
                "index": idx,
                "title": item["title"],
                "source": item["source"],
                "industry_hint": item["industry"],
                "excerpt": item["short_description"],
            }
            for idx, item in enumerate(batch)
        ]

        prompt = (
            "Analyze the following real innovation headlines and excerpts strictly from the "
            "provided text. Never invent facts, numbers, or claims not supported by the excerpt. "
            "Return ONLY a valid JSON array where each object has keys: "
            "index (int), industry (one of the 14 standard engineering/science industries), "
            "short_description (max 2 sentences), key_technology (short phrase), "
            "real_world_applications (1 concise sentence), why_it_matters (1 concise sentence).\n\n"
            f"ARTICLES:\n{json.dumps(payload, ensure_ascii=False)}"
        )

        response = client.models.generate_content(model=model_name, contents=prompt)
        raw_text = (response.text or "").strip()
        # Extract JSON array even if wrapped in markdown fences
        match = re.search(r"\[.*\]", raw_text, flags=re.DOTALL)
        if not match:
            return base_results
        parsed = json.loads(match.group(0))
        by_index = {int(row["index"]): row for row in parsed if isinstance(row, dict) and "index" in row}

        for idx, item in enumerate(batch):
            enriched = by_index.get(idx)
            if not enriched:
                continue
            item["industry"] = str(enriched.get("industry") or item["industry"]).strip()
            item["short_description"] = str(enriched.get("short_description") or item["short_description"]).strip()
            item["key_technology"] = str(enriched.get("key_technology") or item["key_technology"]).strip()
            item["real_world_applications"] = str(enriched.get("real_world_applications") or item["real_world_applications"]).strip()
            item["why_it_matters"] = str(enriched.get("why_it_matters") or item["why_it_matters"]).strip()
            item["analysis_mode"] = "gemini"
        return base_results
    except Exception:
        return base_results


def analyze_innovations(
    articles: List[Dict],
    selected_industries: Optional[List[str]] = None,
    use_gemini: bool = False,
    api_key: Optional[str] = None,
) -> List[Dict]:
    """Analyze articles using Gemini (optional) or rule-based engine, then filter industries."""
    if use_gemini:
        analyzed = analyze_with_gemini(articles, api_key=api_key)
    else:
        analyzed = [analyze_with_rules(a) for a in articles]

    if selected_industries:
        allowed = set(selected_industries)
        filtered = [item for item in analyzed if item["industry"] in allowed]
        return filtered

    return analyzed
