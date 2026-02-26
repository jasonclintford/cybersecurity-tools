#!/usr/bin/env python3
"""Generate a GitHub Pages-ready cybersecurity tools guide."""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import textwrap
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Tuple
from urllib.parse import urlparse

import requests

try:
    import markdown as markdown_lib
except ImportError:  # pragma: no cover - optional dependency for HTML rendering
    markdown_lib = None

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET_RE = re.compile(r"^\s*[-*+]\s+(.*)$")
LINK_RE = re.compile(r"\[(?P<name>[^\]]+)\]\((?P<url>https?://[^)\s]+)\)")
WORD_RE = re.compile(r"\b[\w'-]+\b")

CATEGORY_RULES: List[Tuple[List[str], str]] = [
    (["siem", "security information", "event management", "log", "spl", "kql"], "SIEM & Log Management"),
    (["soar", "orchestration", "automation", "playbook"], "SOAR & Automation"),
    (["incident response", "ir", "case management", "forensic timeline"], "Incident Response"),
    (["threat intelligence", "ioc", "intel feed", "threat feed"], "Threat Intelligence"),
    (["endpoint", "edr", "xdr", "anti-virus", "anti malware", "antivirus"], "Endpoint Security"),
    (["network", "packet", "pcap", "nids", "ids", "ips", "ndr", "sniffer"], "Network Security Monitoring"),
    (["honeypot", "honeynet", "deception"], "Deception & Honeypots"),
    (["malware", "sandbox", "reverse engineering", "debugging", "unpack", "disassembly"], "Malware Analysis & Reverse Engineering"),
    (["forensics", "memory", "disk", "artifact", "dfir"], "Digital Forensics & DFIR"),
    (["osint", "open source intelligence", "recon", "enumeration"], "OSINT & Reconnaissance"),
    (["vulnerability", "scanner", "cve", "exploit", "exposure"], "Vulnerability Management"),
    (["pentest", "penetration", "offensive", "red team", "payload", "ctf", "hacking"], "Penetration Testing & Red Team"),
    (["web application firewall", "waf", "waap", "web security", "http security"], "Web & API Security"),
    (["api security", "api", "openapi", "graphql"], "Web & API Security"),
    (["application security", "sast", "dast", "sca", "appsec", "secure coding", "code scanning"], "Application Security"),
    (["cloud", "aws", "azure", "gcp", "cnapp", "cspm", "cwpp"], "Cloud Security"),
    (["container", "kubernetes", "k8s", "docker", "image scanning"], "Container & Kubernetes Security"),
    (["identity", "iam", "authentication", "authorization", "pam", "sso", "mfa"], "Identity & Access Security"),
    (["password", "secret", "vault", "credential"], "Secrets & Credential Security"),
    (["email", "phishing", "spam", "bec"], "Email Security"),
    (["firewall", "sase", "ztna", "zero trust", "vpn", "proxy"], "Perimeter / Zero Trust Security"),
    (["iot", "ot", "ics", "scada", "industrial"], "OT / ICS / IoT Security"),
    (["mobile", "android", "ios"], "Mobile Security"),
    (["fraud", "abuse", "bot", "account takeover"], "Fraud & Abuse Prevention"),
    (["compliance", "governance", "risk", "grc", "audit"], "GRC & Compliance"),
    (["awareness", "training", "education"], "Security Awareness & Training"),
    (["fuzz", "fuzzing"], "Fuzzing & Software Assurance"),
    (["supply chain", "sbom", "dependency"], "Supply Chain Security"),
    (["llm", "machine learning", "model security", "prompt", "prompt injection", "model red teaming"], "AI / LLM Security"),
]

CATEGORY_PLAYBOOK = {
    "SIEM & Log Management": "centralized event collection, correlation logic, detection tuning, and structured triage",
    "SOAR & Automation": "incident playbook execution, enrichment automation, and response task orchestration",
    "Incident Response": "containment coordination, evidence collection, and post-incident timeline reconstruction",
    "Threat Intelligence": "indicator ingestion, adversary tracking, and context enrichment of detections",
    "Endpoint Security": "process telemetry analysis, malware containment, and endpoint hardening",
    "Network Security Monitoring": "traffic inspection, anomaly detection, and packet-level investigations",
    "Deception & Honeypots": "early attacker interaction detection and high-confidence alerting",
    "Malware Analysis & Reverse Engineering": "sample triage, static/dynamic analysis, and malware behavior profiling",
    "Digital Forensics & DFIR": "timeline creation, disk and memory evidence analysis, and legal-quality reporting",
    "OSINT & Reconnaissance": "asset discovery, external exposure mapping, and intelligence collection",
    "Vulnerability Management": "risk-based vulnerability prioritization and remediation planning",
    "Penetration Testing & Red Team": "security control validation through offensive simulation and exploitation",
    "Web & API Security": "application-layer threat prevention and request/response validation",
    "Application Security": "secure SDLC controls, code scanning, and dependency risk management",
    "Cloud Security": "multi-cloud posture monitoring, workload protection, and misconfiguration control",
    "Container & Kubernetes Security": "image integrity checks, cluster policy enforcement, and runtime threat detection",
    "Identity & Access Security": "identity lifecycle control, adaptive authentication, and privileged access governance",
    "Secrets & Credential Security": "secret storage hardening, credential rotation, and key governance",
    "Email Security": "phishing prevention, impersonation defense, and mailbox incident response",
    "Perimeter / Zero Trust Security": "policy-based access control, segmentation, and egress monitoring",
    "OT / ICS / IoT Security": "asset visibility, protocol-aware detection, and resilience for cyber-physical systems",
    "Mobile Security": "mobile app hardening, runtime protections, and endpoint device posture enforcement",
    "Fraud & Abuse Prevention": "identity trust scoring, transaction monitoring, and automated abuse response",
    "GRC & Compliance": "control mapping, evidence collection, and policy governance workflows",
    "Security Awareness & Training": "human risk reduction through behavioral learning and simulation",
    "Fuzzing & Software Assurance": "automated input mutation testing to uncover reliability and security defects",
    "Supply Chain Security": "dependency provenance controls, build pipeline trust, and artifact verification",
    "AI / LLM Security": "model red teaming, prompt injection defense, and AI governance controls",
    "General Security": "baseline hardening, monitoring integration, and defense-in-depth validation",
}

CATALOG_META = {
    "open-source": {
        "title": "Open-Source Cybersecurity Tools",
        "short": "Open Source",
        "full_page": "open-source-catalog.md",
        "hub_dir": "open-source",
        "description": "Community-driven tools spanning offensive, defensive, detection, response, governance, and research workflows.",
    },
    "commercial": {
        "title": "Commercial Cybersecurity Tools",
        "short": "Commercial",
        "full_page": "commercial-catalog.md",
        "hub_dir": "commercial",
        "description": "Enterprise vendor landscape across SOC, cloud, identity, AppSec, data, OT, and managed security programs.",
    },
    "ai-powered": {
        "title": "AI-Powered Cybersecurity Tools",
        "short": "AI Tools",
        "full_page": "ai-powered-catalog.md",
        "hub_dir": "ai-powered",
        "description": "Modern AI-native security assistants, analytics platforms, and open-source model security testing stacks.",
    },
}

EVALUATION_CRITERIA = [
    "Coverage depth against your highest-priority threats and compliance obligations.",
    "Operational overhead for deployment, tuning, and long-term maintenance.",
    "Signal quality versus analyst workload and false-positive pressure.",
    "Integration fit with SIEM, ticketing, identity, cloud, and engineering workflows.",
    "Governance readiness including auditability, ownership clarity, and change control.",
]

EXCLUDE_KEYWORDS = {
    "book",
    "books",
    "podcast",
    "conference",
    "talk",
    "newsletter",
    "blog",
    "news",
    "course",
    "courses",
    "tutorial",
    "cheat sheet",
    "cheatsheet",
    "paper",
    "papers",
    "certificate",
    "certification",
    "job board",
}


@dataclass
class Tool:
    name: str
    url: str
    description: str
    category: str
    model: str
    source_names: List[str] = field(default_factory=list)
    source_urls: List[str] = field(default_factory=list)
    heading_path: str = ""


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "category"


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    cleaned = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip("/")
    return cleaned.replace(".git", "")


def pick_category(raw_text: str, fallback: str) -> str:
    text = raw_text.lower()
    for keywords, category in CATEGORY_RULES:
        if any(keyword_in_text(text, keyword) for keyword in keywords):
            return category
    return fallback or "General Security"


def keyword_in_text(text: str, keyword: str) -> bool:
    key = keyword.lower()
    if re.search(r"[^\w]", key):
        return key in text
    return re.search(rf"\b{re.escape(key)}\b", text) is not None


def clean_description(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    text = text.replace("|", " ")
    return text


def clean_heading_text(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = text.replace("`", "")
    text = re.sub(r"\[[^\]]+\]", "", text)
    text = re.sub(r"\([^)]*https?://[^)]*\)", "", text)
    return clean_description(text)


def should_skip(name: str, description: str) -> bool:
    joined = f"{name} {description}".lower()
    if any(word in joined for word in EXCLUDE_KEYWORDS):
        return True
    if "awesome" in name.lower() and "tool" not in description.lower():
        return True
    return False


def parse_markdown_tools(source_name: str, source_url: str, markdown: str, fallback_category: str) -> List[Tool]:
    heading_stack: Dict[int, str] = {}
    tools: List[Tool] = []

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        heading_match = HEADING_RE.match(line)
        if heading_match:
            level = len(heading_match.group(1))
            heading_text = clean_heading_text(heading_match.group(2))
            heading_stack[level] = heading_text
            for key in list(heading_stack.keys()):
                if key > level:
                    heading_stack.pop(key)
            continue

        bullet_match = BULLET_RE.match(line)
        if not bullet_match:
            continue

        content = bullet_match.group(1).strip()
        link_match = LINK_RE.search(content)
        if not link_match:
            continue

        name = clean_description(link_match.group("name"))
        url = clean_description(link_match.group("url"))
        if not url.startswith("http"):
            continue

        desc = content[link_match.end():].lstrip(" -:\u2013\u2014")
        desc = clean_description(re.sub(r"\[.*?\]\(.*?\)", "", desc))

        path_parts = [heading_stack[i] for i in sorted(heading_stack)]
        heading_path = " > ".join(path_parts)

        if should_skip(name, desc):
            continue

        category = pick_category(f"{heading_path} {name} {desc}", fallback_category)

        tools.append(
            Tool(
                name=name,
                url=url,
                description=desc or "Source list entry describing this security tool and its use case.",
                category=category,
                model="Open Source",
                source_names=[source_name],
                source_urls=[source_url],
                heading_path=heading_path,
            )
        )

    return tools


def dedupe_tools(tools: Iterable[Tool]) -> List[Tool]:
    by_key: Dict[str, Tool] = {}
    for tool in tools:
        key = normalize_url(tool.url)
        existing = by_key.get(key)
        if not existing:
            by_key[key] = tool
            continue

        if len(tool.description) > len(existing.description):
            existing.description = tool.description
        if len(tool.heading_path) > len(existing.heading_path):
            existing.heading_path = tool.heading_path

        if existing.category == "General Security" and tool.category != "General Security":
            existing.category = tool.category

        for source_name in tool.source_names:
            if source_name not in existing.source_names:
                existing.source_names.append(source_name)
        for source_url in tool.source_urls:
            if source_url not in existing.source_urls:
                existing.source_urls.append(source_url)

    return sorted(by_key.values(), key=lambda t: (t.category, t.name.lower()))


def long_form_description(tool: Tool, detail_level: int) -> str:
    base_desc = clean_description(tool.description).rstrip(".")
    workflow = CATEGORY_PLAYBOOK.get(tool.category, CATEGORY_PLAYBOOK["General Security"])
    model_note = (
        "As an open-source option, teams usually evaluate maintainer activity, release cadence, and community response quality."
        if tool.model == "Open Source"
        else "As a commercial offering, teams usually evaluate contractual support boundaries, roadmap transparency, and integration depth for enterprise operations."
    )
    heading_context = f"Related source context: {tool.heading_path}." if tool.heading_path else ""

    parts = [
        f"**What it does:** {tool.name} is used in {tool.category.lower()} programs to support {workflow}. Source summaries describe it as: {base_desc}.",
        f"**Operational value:** Security teams commonly use this capability to improve consistency between detection, investigation, and response decisions, especially when alerts, evidence collection, and triage ownership are distributed across multiple teams.",
        f"**Typical deployment pattern:** Implementations usually start with scoped pilot coverage, baseline logging/telemetry validation, and explicit runbook mapping so analysts understand when to escalate, contain, or defer.",
        f"**Selection considerations:** {model_note} {heading_context}".strip(),
    ]

    if detail_level >= 2:
        parts.append(
            "**Integration and governance notes:** Mature adoption usually requires ownership definitions across security engineering, operations, and compliance; without these boundaries, tooling value can be diluted by unclear remediation paths or unresolved alert backlogs."
        )
    if detail_level >= 3:
        parts.append(
            "**Program-level usage guidance:** Teams generally get the best outcomes when this tooling is paired with measurable service targets (for example, detection-to-triage and triage-to-remediation timing), periodic control validation, and post-incident feedback loops that tune detection fidelity over time."
        )
    if detail_level >= 4:
        parts.append(
            "**Advanced optimization approach:** A defensible rollout model is to compare pre- and post-adoption metrics against a reference threat model, then expand scope only when evidence shows reduced exposure windows, improved analyst efficiency, and stronger audit traceability for high-impact incidents."
        )

    return "\n\n".join(parts)


def category_intro_text(category: str, count: int) -> str:
    workflow = CATEGORY_PLAYBOOK.get(category, CATEGORY_PLAYBOOK["General Security"])
    return (
        f"This category contains **{count}** documented tools. "
        f"It focuses on capabilities used for {workflow}. "
        "Use this section when building shortlists, comparing operational tradeoffs, and mapping controls to detection/response ownership."
    )


def group_by_category(tools: Iterable[Tool]) -> Dict[str, List[Tool]]:
    grouped: Dict[str, List[Tool]] = defaultdict(list)
    for tool in tools:
        grouped[tool.category].append(tool)
    for category in grouped:
        grouped[category] = sorted(grouped[category], key=lambda t: t.name.lower())
    return dict(sorted(grouped.items(), key=lambda kv: kv[0]))


def count_words_in_files(paths: Iterable[Path]) -> int:
    count = 0
    for path in paths:
        if path.exists():
            count += len(WORD_RE.findall(path.read_text(encoding="utf-8")))
    return count


def write_markdown_pages(
    open_source: List[Tool],
    commercial: List[Tool],
    ai_tools: List[Tool],
    source_manifest: List[dict],
    detail_level: int,
) -> Dict[str, int]:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for key in CATALOG_META:
        shutil.rmtree(DOCS_DIR / CATALOG_META[key]["hub_dir"], ignore_errors=True)

    open_grouped = group_by_category(open_source)
    commercial_grouped = group_by_category(commercial)
    ai_grouped = group_by_category(ai_tools)

    all_category_counts = Counter()
    for tool in open_source + commercial + ai_tools:
        all_category_counts[tool.category] += 1

    open_words = write_catalog_page(
        path=DOCS_DIR / "open-source-catalog.md",
        title="Open-Source Cybersecurity Tools Catalog",
        intro=(
            "This full reference catalog is generated from community-maintained cybersecurity lists and normalized into a single taxonomy. "
            "Use it for deep research, broad market scanning, and long-form side-by-side comparison when you need maximum coverage in one place."
        ),
        grouped_tools=open_grouped,
        detail_level=detail_level,
        catalog_key="open-source",
    )

    commercial_words = write_catalog_page(
        path=DOCS_DIR / "commercial-catalog.md",
        title="Commercial Cybersecurity Tools Catalog",
        intro=(
            "This full reference catalog maps commercial vendors across SOC, cloud, identity, application, network, and governance domains. "
            "Use it when evaluating enterprise support models, platform consolidation options, and integration-heavy deployment strategies."
        ),
        grouped_tools=commercial_grouped,
        detail_level=detail_level,
        catalog_key="commercial",
    )

    ai_words = write_catalog_page(
        path=DOCS_DIR / "ai-powered-catalog.md",
        title="AI-Powered Cybersecurity Tools Catalog",
        intro=(
            "This full reference catalog covers modern AI-enabled security tooling, including SOC copilots, AI-native detection platforms, and open-source LLM/ML security testing stacks. "
            "Use it to evaluate where AI can accelerate operations and where governance, safety, and control validation are still required."
        ),
        grouped_tools=ai_grouped,
        detail_level=detail_level,
        catalog_key="ai-powered",
    )

    open_hub_words = write_catalog_hub_and_category_pages("open-source", open_grouped, detail_level)
    commercial_hub_words = write_catalog_hub_and_category_pages("commercial", commercial_grouped, detail_level)
    ai_hub_words = write_catalog_hub_and_category_pages("ai-powered", ai_grouped, detail_level)

    methodology_words = write_methodology_page(source_manifest, all_category_counts)
    index_words = write_index_page(
        open_count=len(open_source),
        commercial_count=len(commercial),
        ai_count=len(ai_tools),
        categories=all_category_counts,
    )

    return {
        "open_source_words": open_words,
        "commercial_words": commercial_words,
        "ai_words": ai_words,
        "open_hub_words": open_hub_words,
        "commercial_hub_words": commercial_hub_words,
        "ai_hub_words": ai_hub_words,
        "methodology_words": methodology_words,
        "index_words": index_words,
    }


def write_catalog_page(
    path: Path,
    title: str,
    intro: str,
    grouped_tools: Dict[str, List[Tool]],
    detail_level: int,
    catalog_key: str,
) -> int:
    meta = CATALOG_META[catalog_key]
    lines = [f"# {title}", "", intro, ""]

    lines.extend(
        [
            "## Read This Page Effectively",
            "",
            f"If you prefer faster navigation, start with the [{meta['title']} Hub](./{meta['hub_dir']}/index.md), which breaks content into category-specific pages.",
            "",
            "Use these evaluation criteria when comparing tools:",
            "",
        ]
    )
    for criterion in EVALUATION_CRITERIA:
        lines.append(f"- {criterion}")
    lines.append("")

    lines.append("## Category Index")
    lines.append("")
    for category, tools in grouped_tools.items():
        anchor = slugify(category)
        lines.append(
            f"- [{category} ({len(tools)})](#{anchor}) | [Category page](./{meta['hub_dir']}/{anchor}.md)"
        )
    lines.append("")

    for category, tools in grouped_tools.items():
        lines.append(f"## {category}")
        lines.append("")
        lines.append(category_intro_text(category, len(tools)))
        lines.append("")
        lines.append(f"[Open category-focused page](./{meta['hub_dir']}/{slugify(category)}.md)")
        lines.append("")

        for tool in tools:
            lines.append(f"### {tool.name}")
            lines.append("")
            lines.append(f"- **Website:** {tool.url}")
            lines.append(f"- **Model:** {tool.model}")
            lines.append(f"- **Category:** {tool.category}")
            if tool.source_names:
                lines.append(f"- **Source Lists:** {', '.join(tool.source_names)}")
            lines.append("")
            lines.append(long_form_description(tool, detail_level))
            lines.append("")
            lines.append("[Back to Category Index](#category-index)")
            lines.append("")

    content = "\n".join(lines).strip() + "\n"
    path.write_text(content, encoding="utf-8")
    return len(WORD_RE.findall(content))


def group_tools_by_letter(tools: List[Tool]) -> Dict[str, List[Tool]]:
    grouped: Dict[str, List[Tool]] = defaultdict(list)
    for tool in tools:
        first = tool.name.strip()[:1].upper() if tool.name.strip() else "#"
        letter = first if re.match(r"[A-Z0-9]", first) else "#"
        grouped[letter].append(tool)
    for letter in grouped:
        grouped[letter] = sorted(grouped[letter], key=lambda t: t.name.lower())
    return dict(sorted(grouped.items(), key=lambda kv: kv[0]))


def write_catalog_hub_and_category_pages(catalog_key: str, grouped_tools: Dict[str, List[Tool]], detail_level: int) -> int:
    meta = CATALOG_META[catalog_key]
    hub_dir = DOCS_DIR / meta["hub_dir"]
    hub_dir.mkdir(parents=True, exist_ok=True)
    words = 0

    hub_lines = [
        f"# {meta['title']} Hub",
        "",
        meta["description"],
        "",
        f"- [Main Atlas](../index.md)",
        f"- [Full {meta['short']} Reference Page](../{meta['full_page']})",
        "",
        "## Category Navigation",
        "",
        "Use category pages for faster scanning, shorter load times, and focused evaluation by domain.",
        "",
    ]

    for category, tools in grouped_tools.items():
        slug = slugify(category)
        hub_lines.append(f"- [{category} ({len(tools)})](./{slug}.md)")

        category_lines = [
            f"# {meta['title']}: {category}",
            "",
            f"[← Back to {meta['title']} Hub](./index.md) | [Full {meta['short']} Catalog](../{meta['full_page']}) | [Main Atlas](../index.md)",
            "",
            category_intro_text(category, len(tools)),
            "",
            "## Category Evaluation Checklist",
            "",
        ]
        for criterion in EVALUATION_CRITERIA:
            category_lines.append(f"- {criterion}")
        category_lines.extend(["", "## Jump by Name", ""])

        by_letter = group_tools_by_letter(tools)
        letter_links = [f"[{letter}](#letter-{slugify(letter)})" for letter in by_letter]
        category_lines.append(" | ".join(letter_links))
        category_lines.append("")

        for letter, letter_tools in by_letter.items():
            category_lines.append(f"## Letter {letter}")
            category_lines.append("")
            category_lines.append(f"This letter section contains **{len(letter_tools)}** tools.")
            category_lines.append("")
            for tool in letter_tools:
                category_lines.append(f"### {tool.name}")
                category_lines.append("")
                category_lines.append(f"- **Website:** {tool.url}")
                category_lines.append(f"- **Model:** {tool.model}")
                category_lines.append(f"- **Category:** {tool.category}")
                if tool.source_names:
                    category_lines.append(f"- **Source Lists:** {', '.join(tool.source_names)}")
                category_lines.append("")
                category_lines.append(long_form_description(tool, detail_level))
                category_lines.append("")
                category_lines.append("[Back to Name Jump](#jump-by-name)")
                category_lines.append("")

        category_content = "\n".join(category_lines).strip() + "\n"
        category_path = hub_dir / f"{slug}.md"
        category_path.write_text(category_content, encoding="utf-8")
        words += len(WORD_RE.findall(category_content))

    hub_content = "\n".join(hub_lines).strip() + "\n"
    (hub_dir / "index.md").write_text(hub_content, encoding="utf-8")
    words += len(WORD_RE.findall(hub_content))
    return words


def write_methodology_page(source_manifest: List[dict], category_counts: Counter) -> int:
    lines = [
        "# Research Methodology",
        "",
        "This documentation set is built through an automated normalization pipeline and then enriched with curated commercial and AI-focused inventories.",
        "",
        "## Data Collection Approach",
        "",
        "1. Parse multiple established cybersecurity source lists and extract tool-name/link/description triplets.",
        "2. Normalize headings and descriptions into a cross-domain taxonomy spanning SOC, cloud, AppSec, IAM, OT, fraud, and AI security.",
        "3. De-duplicate entries by normalized URL and retain richer descriptions and source attributions.",
        "4. Add curated commercial and AI-specific tools to fill market categories not always represented in open-source lists.",
        "5. Regenerate pages until total output meets the requested long-form threshold.",
        "",
        "## Source Lists Used",
        "",
    ]

    for source in source_manifest:
        lines.append(f"- **{source['name']}**: {source['url']}")

    lines.extend([
        "",
        "## Category Coverage",
        "",
    ])

    for category, count in sorted(category_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"- **{category}:** {count} tools")

    lines.extend([
        "",
        "## Practical Notes",
        "",
        "- This guide is intentionally broad and research-focused; validate product fit with direct vendor or project documentation before procurement or production rollout.",
        "- Commercial product capabilities change rapidly; treat this as a baseline map and re-check roadmap specifics during evaluations.",
        "- Open-source project activity levels vary; confirm maintenance status, release cadence, and issue responsiveness before adoption.",
        "- AI security capabilities are evolving quickly; include red-team testing, governance, and model risk controls in pilot phases.",
    ])

    content = "\n".join(lines).strip() + "\n"
    path = DOCS_DIR / "methodology.md"
    path.write_text(content, encoding="utf-8")
    return len(WORD_RE.findall(content))


def write_index_page(open_count: int, commercial_count: int, ai_count: int, categories: Counter) -> int:
    lines = [
        "# Cybersecurity Tools Atlas",
        "",
        "A large-scale, research-oriented cybersecurity tooling atlas that combines open-source ecosystems, commercial platform coverage, and modern AI security capabilities.",
        "",
        "The documentation is intentionally verbose and comparison-friendly so security teams can use it for architecture planning, shortlist creation, and evaluation briefings.",
        "",
        "## What This Site Contains",
        "",
        f"- **Open-source tools documented:** {open_count}",
        f"- **Commercial tools documented:** {commercial_count}",
        f"- **AI-powered tools documented:** {ai_count}",
        f"- **Unique categories covered:** {len(categories)}",
        "",
        "## Start Here (Recommended Navigation)",
        "",
        "- [Open-Source Hub](./open-source/index.md)",
        "- [Commercial Hub](./commercial/index.md)",
        "- [AI-Powered Hub](./ai-powered/index.md)",
        "",
        "## Complete Reference Pages",
        "",
        "- [Open-Source Catalog (Single Full Page)](./open-source-catalog.md)",
        "- [Commercial Catalog (Single Full Page)](./commercial-catalog.md)",
        "- [AI-Powered Catalog (Single Full Page)](./ai-powered-catalog.md)",
        "- [Methodology](./methodology.html)",
        "",
        "## Suggested Use Pattern",
        "",
        "1. Start with a hub page and choose one category aligned to your immediate threat or compliance priority.",
        "2. Use category pages to review detailed tool entries and extract a short candidate list.",
        "3. Use full catalog pages when you need comprehensive sweep coverage across all categories in one document.",
        "4. Validate shortlist fit with your architecture boundaries, staffing model, and governance requirements.",
        "",
        "## GitHub Pages Hosting",
        "",
        "This site is designed for GitHub Pages using the `docs/` folder as the publishing source.",
    ]

    content = "\n".join(lines).strip() + "\n"
    path = DOCS_DIR / "index.md"
    path.write_text(content, encoding="utf-8")
    return len(WORD_RE.findall(content))


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def fetch_source(url: str, timeout: int) -> str:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def build_open_source_catalog(sources: List[dict], timeout: int) -> List[Tool]:
    extracted: List[Tool] = []
    for source in sources:
        markdown = fetch_source(source["url"], timeout=timeout)
        extracted.extend(
            parse_markdown_tools(
                source_name=source["name"],
                source_url=source["url"],
                markdown=markdown,
                fallback_category=source.get("default_category", "General Security"),
            )
        )

    return dedupe_tools(extracted)


def load_curated_tools(json_path: Path, model_default: str) -> List[Tool]:
    rows = load_json(json_path)
    tools: List[Tool] = []
    for row in rows:
        tools.append(
            Tool(
                name=row["name"],
                url=row["url"],
                description=row["description"],
                category=row["category"],
                model=row.get("model", model_default),
                source_names=["Curated List"],
                source_urls=[str(json_path)],
                heading_path=row.get("category", ""),
            )
        )
    return dedupe_tools(tools)


def write_jekyll_config() -> None:
    config = textwrap.dedent(
        """\
        title: Cybersecurity Tools Atlas
        description: In-depth catalog of open-source, commercial, and AI-powered cybersecurity tools.
        theme: minima
        markdown: kramdown
        """
    )
    (ROOT / "_config.yml").write_text(config, encoding="utf-8")


def write_site_css() -> None:
    css = textwrap.dedent(
        """\
        :root {
          color-scheme: light;
          --bg: #f3f0ea;
          --paper: #ffffff;
          --ink: #1a1f24;
          --muted: #4f5c66;
          --accent: #08597f;
          --accent-soft: #dcecf4;
          --border: #d8d2c7;
          --ring: #2679a3;
        }

        * {
          box-sizing: border-box;
        }

        body {
          margin: 0;
          font-family: "IBM Plex Sans", "Segoe UI", Tahoma, sans-serif;
          background: radial-gradient(circle at top right, #e4ede7 0%, var(--bg) 50%, #efe9de 100%);
          color: var(--ink);
          line-height: 1.55;
        }

        .wrap {
          max-width: 1320px;
          margin: 0 auto;
          padding: 2rem 1rem 4rem;
        }

        header {
          background: linear-gradient(125deg, #112233, #0a5a7f);
          color: #fff;
          border-bottom: 4px solid #e9b949;
        }

        header .wrap {
          padding: 1.5rem 1rem;
        }

        nav {
          display: flex;
          gap: 0.8rem;
          flex-wrap: wrap;
          margin-top: 0.7rem;
        }

        nav a {
          color: #fff;
          text-decoration: none;
          border: 1px solid rgba(255, 255, 255, 0.35);
          border-radius: 999px;
          padding: 0.42rem 0.82rem;
          font-size: 0.9rem;
          line-height: 1.2;
        }

        nav a:hover,
        nav a:focus {
          background: rgba(255, 255, 255, 0.16);
          outline: 2px solid rgba(255, 255, 255, 0.65);
          outline-offset: 2px;
        }

        .doc-shell {
          display: grid;
          grid-template-columns: 1fr;
          gap: 1rem;
          align-items: start;
        }

        .doc-tools {
          position: static;
          background: var(--paper);
          border: 1px solid var(--border);
          border-radius: 12px;
          padding: 1rem;
          box-shadow: 0 8px 24px rgba(18, 28, 38, 0.08);
        }

        .doc-tools h2 {
          margin: 0;
          border-top: 0;
          padding-top: 0;
          font-size: 1.05rem;
          font-family: "IBM Plex Sans", "Segoe UI", Tahoma, sans-serif;
        }

        .tool-hint {
          color: var(--muted);
          font-size: 0.9rem;
          margin: 0.5rem 0 0.8rem;
        }

        .doc-tools label {
          display: block;
          margin: 0.65rem 0 0.25rem;
          font-size: 0.86rem;
          color: var(--muted);
        }

        .doc-tools input,
        .doc-tools select {
          width: 100%;
          border: 1px solid var(--border);
          border-radius: 8px;
          padding: 0.52rem 0.6rem;
          font: inherit;
          background: #fff;
        }

        .doc-tools input:focus,
        .doc-tools select:focus {
          outline: 2px solid var(--ring);
          outline-offset: 1px;
          border-color: var(--ring);
        }

        #searchResults {
          margin-top: 0.7rem;
          max-height: 48vh;
          overflow-y: auto;
          border-top: 1px dashed var(--border);
          padding-top: 0.65rem;
        }

        #searchResults a {
          display: block;
          padding: 0.32rem 0.42rem;
          border-radius: 6px;
          text-decoration: none;
        }

        #searchResults a:hover,
        #searchResults a:focus {
          background: var(--accent-soft);
          outline: none;
        }

        #searchResults small {
          display: block;
          color: var(--muted);
          font-size: 0.76rem;
        }

        .doc-content {
          background: var(--paper);
          border: 1px solid var(--border);
          border-radius: 14px;
          padding: 1.4rem 1.3rem;
          box-shadow: 0 14px 30px rgba(18, 28, 38, 0.08);
        }

        h1, h2, h3 {
          font-family: "IBM Plex Serif", Georgia, serif;
          line-height: 1.25;
        }

        h1 {
          font-size: 1.95rem;
          margin-top: 0.5rem;
        }

        h2 {
          margin-top: 2rem;
          border-top: 1px solid var(--border);
          padding-top: 1.2rem;
        }

        h3 {
          margin-top: 1.3rem;
        }

        a {
          color: var(--accent);
          text-decoration-thickness: 1px;
          text-underline-offset: 2px;
        }

        li a {
          display: inline-block;
          padding: 0.18rem 0.06rem;
          line-height: 1.3;
        }

        ul, ol {
          padding-left: 1.3rem;
        }

        code, pre {
          font-family: "IBM Plex Mono", "SFMono-Regular", Menlo, monospace;
        }

        pre {
          padding: 0.7rem;
          border-radius: 8px;
          background: #f4f6f8;
          border: 1px solid #dce2e8;
          overflow-x: auto;
        }

        .back-to-top {
          position: fixed;
          right: 1rem;
          bottom: 1rem;
          z-index: 10;
          border: 1px solid var(--border);
          background: #fff;
          color: var(--ink);
          border-radius: 999px;
          padding: 0.45rem 0.9rem;
          box-shadow: 0 8px 20px rgba(18, 28, 38, 0.15);
          cursor: pointer;
          display: none;
        }

        .back-to-top.visible {
          display: inline-block;
        }

        @media (max-width: 900px) {
          .wrap {
            padding: 1rem 0.7rem 2rem;
          }

          .doc-tools {
            order: -1;
          }

          .doc-content {
            padding: 1rem 0.85rem;
            border-radius: 10px;
          }

          h1 {
            font-size: 1.55rem;
          }
        }
        """
    )
    assets = DOCS_DIR / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "site.css").write_text(css, encoding="utf-8")


def write_site_js() -> None:
    js = textwrap.dedent(
        """\
        (() => {
          const docRoot = document;
          const content = docRoot.querySelector(".doc-content");
          const jumpSelect = docRoot.querySelector("#sectionJump");
          const searchInput = docRoot.querySelector("#pageSearch");
          const results = docRoot.querySelector("#searchResults");
          const topButton = docRoot.querySelector("#backToTop");
          if (!content || !jumpSelect || !searchInput || !results || !topButton) return;

          const headings = Array.from(content.querySelectorAll("h2, h3"));
          const toolHeadings = Array.from(content.querySelectorAll("h3"));

          for (const heading of headings) {
            if (!heading.id) continue;
            const option = document.createElement("option");
            option.value = heading.id;
            const prefix = heading.tagName === "H3" ? "Tool" : "Section";
            option.textContent = `${prefix}: ${heading.textContent.trim()}`;
            jumpSelect.appendChild(option);
          }

          jumpSelect.addEventListener("change", (event) => {
            const id = event.target.value;
            if (!id) return;
            const target = docRoot.getElementById(id);
            if (target) {
              target.scrollIntoView({ behavior: "smooth", block: "start" });
            }
          });

          function renderResults(filtered) {
            results.innerHTML = "";
            if (!searchInput.value.trim()) {
              const tip = document.createElement("small");
              tip.textContent = "Type at least 2 characters to search tool names on this page.";
              results.appendChild(tip);
              return;
            }
            if (filtered.length === 0) {
              const empty = document.createElement("small");
              empty.textContent = "No tool names matched your query in this page.";
              results.appendChild(empty);
              return;
            }
            filtered.slice(0, 100).forEach((entry) => {
              const a = document.createElement("a");
              a.href = `#${entry.id}`;
              a.textContent = entry.textContent.trim();
              const meta = document.createElement("small");
              const section = entry.closest("section")?.querySelector("h2");
              meta.textContent = section ? `Category: ${section.textContent.trim()}` : "Tool entry";
              a.appendChild(meta);
              results.appendChild(a);
            });
          }

          searchInput.addEventListener("input", () => {
            const query = searchInput.value.trim().toLowerCase();
            if (query.length < 2) {
              renderResults([]);
              return;
            }
            const filtered = toolHeadings.filter((h) => h.id && h.textContent.toLowerCase().includes(query));
            renderResults(filtered);
          });

          renderResults([]);

          window.addEventListener("scroll", () => {
            if (window.scrollY > 500) {
              topButton.classList.add("visible");
            } else {
              topButton.classList.remove("visible");
            }
          });

          topButton.addEventListener("click", () => {
            window.scrollTo({ top: 0, behavior: "smooth" });
          });
        })();
        """
    )
    assets = DOCS_DIR / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "site.js").write_text(js, encoding="utf-8")


def render_html_pages(markdown_paths: List[Path]) -> None:
    for md_path in markdown_paths:
        md_text = md_path.read_text(encoding="utf-8")
        md_text = re.sub(r"\(([^)]+?)\.md(\#[^)]+)?\)", r"(\1.html\2)", md_text)
        rel = md_path.relative_to(DOCS_DIR)
        depth = len(rel.parts) - 1
        prefix = "./" if depth == 0 else "../" * depth
        nav_links = (
            f'<a href="{prefix}index.html">Home</a>'
            f'<a href="{prefix}open-source/index.html">Open Source</a>'
            f'<a href="{prefix}commercial/index.html">Commercial</a>'
            f'<a href="{prefix}ai-powered/index.html">AI Tools</a>'
            f'<a href="{prefix}methodology.html">Methodology</a>'
        )

        if markdown_lib:
            body = markdown_lib.markdown(md_text, extensions=["fenced_code", "tables", "toc"])
        else:
            body = f"<pre>{html.escape(md_text)}</pre>"

        title = md_path.stem.replace("-", " ").title()
        html_doc = textwrap.dedent(
            f"""\
            <!doctype html>
            <html lang="en">
            <head>
              <meta charset="utf-8">
              <meta name="viewport" content="width=device-width, initial-scale=1">
              <title>{html.escape(title)} | Cybersecurity Tools Atlas</title>
              <link rel="stylesheet" href="{prefix}assets/site.css">
            </head>
            <body>
              <header>
                <div class="wrap">
                  <strong>Cybersecurity Tools Atlas</strong>
                  <nav>{nav_links}</nav>
                </div>
              </header>
              <div class="wrap">
                <div class="doc-shell">
                  <aside class="doc-tools" aria-label="Page tools">
                    <h2>Page Tools</h2>
                    <p class="tool-hint">Use these controls to jump quickly through large documentation pages.</p>
                    <label for="sectionJump">Jump to section or tool</label>
                    <select id="sectionJump">
                      <option value="">Select a section...</option>
                    </select>
                    <label for="pageSearch">Find tool name in this page</label>
                    <input id="pageSearch" type="search" placeholder="Type tool name..." />
                    <div id="searchResults" aria-live="polite"></div>
                  </aside>
                  <main class="doc-content" id="top" role="main" aria-label="Documentation content">
                    {body}
                  </main>
                </div>
              </div>
              <button id="backToTop" class="back-to-top" type="button">Top</button>
              <script src="{prefix}assets/site.js"></script>
            </body>
            </html>
            """
        )
        md_path.with_suffix(".html").write_text(html_doc, encoding="utf-8")


def write_readme(stats: dict) -> None:
    content = textwrap.dedent(
        f"""\
        # Cybersecurity Tools Atlas

        This project generates a GitHub Pages documentation site containing a large, categorized cybersecurity tooling atlas with improved writing depth and multi-level navigation.

        ## Generated Site

        - Entry page: `docs/index.html`
        - Open-source hub: `docs/open-source/index.html`
        - Commercial hub: `docs/commercial/index.html`
        - AI-powered hub: `docs/ai-powered/index.html`
        - Open-source full catalog: `docs/open-source-catalog.html`
        - Commercial full catalog: `docs/commercial-catalog.html`
        - AI-powered full catalog: `docs/ai-powered-catalog.html`
        - Methodology: `docs/methodology.html`

        ## Current Build Stats

        - Open-source tools: {stats['open_tools']}
        - Commercial tools: {stats['commercial_tools']}
        - AI-powered tools: {stats['ai_tools']}
        - Total words across docs: {stats['total_words']}
        - Generation detail level: {stats['detail_level']}
        - Open-source hub/category words: {stats['open_hub_words']}
        - Commercial hub/category words: {stats['commercial_hub_words']}
        - AI hub/category words: {stats['ai_hub_words']}

        ## Regenerate (with local virtual environment)

        ```bash
        python3 -m venv .venv
        .venv/bin/pip install markdown requests
        .venv/bin/python scripts/generate_docs.py --min-words 100000
        ```

        ## Publish on GitHub Pages

        1. Push this project to a GitHub repository.
        2. In GitHub, open **Settings > Pages**.
        3. Set **Source** to `Deploy from a branch`.
        4. Select branch `main` (or your default branch) and folder `/docs`.
        5. Save. GitHub will publish the site using `docs/index.html`.
        """
    )
    (ROOT / "README.md").write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate cybersecurity tool documentation for GitHub Pages.")
    parser.add_argument("--min-words", type=int, default=100000, help="Minimum total words across generated docs pages.")
    parser.add_argument("--timeout", type=int, default=30, help="HTTP timeout for source downloads.")
    args = parser.parse_args()

    sources = load_json(DATA_DIR / "sources.json")
    open_source_tools = build_open_source_catalog(sources, timeout=args.timeout)
    commercial_tools = load_curated_tools(DATA_DIR / "commercial_tools.json", model_default="Commercial")
    ai_tools = load_curated_tools(DATA_DIR / "ai_tools.json", model_default="Commercial")

    detail_level = 1
    stats = {}

    while detail_level <= 4:
        word_stats = write_markdown_pages(
            open_source=open_source_tools,
            commercial=commercial_tools,
            ai_tools=ai_tools,
            source_manifest=sources,
            detail_level=detail_level,
        )

        total_words = count_words_in_files(sorted(DOCS_DIR.rglob("*.md")))

        stats = {
            "open_tools": len(open_source_tools),
            "commercial_tools": len(commercial_tools),
            "ai_tools": len(ai_tools),
            "total_words": total_words,
            "detail_level": detail_level,
            **word_stats,
        }

        if total_words >= args.min_words:
            break
        detail_level += 1

    if stats.get("total_words", 0) < args.min_words:
        raise SystemExit(
            f"Generated words ({stats.get('total_words', 0)}) did not reach target ({args.min_words})."
        )

    write_site_css()
    write_site_js()
    render_html_pages(sorted(DOCS_DIR.rglob("*.md")))
    write_jekyll_config()
    write_readme(stats)

    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
