from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from collections import Counter
from typing import Any


SKILL_TERMS = {
    "python",
    "javascript",
    "typescript",
    "react",
    "next.js",
    "node.js",
    "sql",
    "postgresql",
    "mongodb",
    "aws",
    "azure",
    "gcp",
    "docker",
    "kubernetes",
    "ci/cd",
    "machine learning",
    "data analysis",
    "excel",
    "power bi",
    "tableau",
    "sales",
    "crm",
    "lead generation",
    "communication",
    "project management",
    "product management",
    "figma",
    "seo",
    "content",
    "analytics",
    "rest api",
    "graphql",
}

STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "you",
    "our",
    "are",
    "will",
    "this",
    "that",
    "from",
    "have",
    "has",
    "your",
    "job",
    "role",
    "team",
    "work",
    "about",
    "candidate",
    "experience",
    "skills",
    "responsibilities",
    "requirements",
    "company",
    "position",
    "need",
    "needs",
}


def analyze_jd(jd: str) -> dict[str, Any]:
    clean = re.sub(r"\s+", " ", jd).strip()
    lower = clean.lower()
    company = _extract_company(clean)
    role = _extract_role(clean)
    found_skills = sorted(term for term in SKILL_TERMS if term in lower)
    words = re.findall(r"[a-zA-Z][a-zA-Z+#./-]{2,}", lower)
    counts = Counter(word for word in words if word not in STOPWORDS)
    keywords = found_skills + [word for word, _ in counts.most_common(18) if word not in found_skills]
    keywords = list(dict.fromkeys(keywords))[:24]
    seniority = _extract_seniority(lower)
    return {
        "company": company,
        "role": role,
        "keywords": keywords,
        "skills": found_skills,
        "seniority": seniority,
        "summary": _summarize_jd(clean),
        "searchQueries": build_people_search_queries(company, role, keywords),
    }


def generate_application_pack(profile: dict[str, Any], jd: str) -> dict[str, Any]:
    analysis = analyze_jd(jd)
    ai_pack = _try_openai_pack(profile, jd, analysis)
    if ai_pack:
        resume_text = ai_pack.get("resume") or tailor_resume(profile, analysis)
        email_text = ai_pack.get("referral_email") or draft_referral_email(profile, analysis)
    else:
        resume_text = tailor_resume(profile, analysis)
        email_text = draft_referral_email(profile, analysis)

    return {
        "analysis": analysis,
        "resume": resume_text,
        "referralEmail": email_text,
        "employeeSearch": build_people_search_queries(
            analysis["company"], analysis["role"], analysis["keywords"]
        ),
        "emailPatterns": guess_email_patterns(analysis["company"]),
        "publicContacts": find_public_contacts(analysis["company"], analysis["role"]),
    }


def tailor_resume(profile: dict[str, Any], analysis: dict[str, Any]) -> str:
    original = profile.get("resume", "").strip()
    contact = [
        profile.get("name", "Candidate"),
        profile.get("email", ""),
        profile.get("phone", ""),
        profile.get("linkedin", ""),
        profile.get("portfolio", ""),
    ]
    contact_line = " | ".join(item for item in contact if item)
    keyword_line = ", ".join(analysis["keywords"][:14])
    skill_line = ", ".join(analysis["skills"][:10]) or keyword_line
    return "\n".join(
        part
        for part in [
            contact_line,
            "",
            f"TARGETED RESUME DRAFT FOR {analysis['company']} - {analysis['role']}",
            "",
            "TARGETED SUMMARY",
            (
                f"Candidate aligned to {analysis['role']} opportunities with emphasis on "
                f"{keyword_line}. This section is generated from the job description; the "
                "original resume content below is preserved for review."
            ),
            "",
            "RELEVANT KEYWORDS",
            skill_line,
            "",
            "ORIGINAL RESUME CONTENT",
            original,
            "",
            "REVIEW NOTE",
            (
                "Validate every generated line before sending. Do not claim a skill, tool, "
                "metric, employer, or achievement unless it is true."
            ),
        ]
        if part is not None
    )


def draft_referral_email(profile: dict[str, Any], analysis: dict[str, Any]) -> str:
    name = profile.get("name", "Candidate")
    role = analysis["role"]
    company = analysis["company"]
    keywords = ", ".join(analysis["keywords"][:6])
    linkedin = profile.get("linkedin", "")
    return (
        f"Subject: Referral request for {role} at {company}\n\n"
        "Hi [Employee Name],\n\n"
        f"I hope you are doing well. I am applying for the {role} role at {company} and "
        f"noticed that my background lines up with the role's focus on {keywords}.\n\n"
        "Would you be open to referring me or pointing me to the right person on the team? "
        "I have attached a tailored resume draft and can share any additional details that "
        "would make the referral easier.\n\n"
        f"Thanks,\n{name}\n"
        + (f"{linkedin}\n" if linkedin else "")
    )


def build_people_search_queries(company: str, role: str, keywords: list[str]) -> list[str]:
    key = " OR ".join(keywords[:4]) if keywords else role
    return [
        f'site:linkedin.com/in "{company}" recruiter OR talent acquisition',
        f'site:linkedin.com/in "{company}" "{role}"',
        f'"{company}" "{key}" email',
        f'"{company}" careers recruiter email',
    ]


def guess_email_patterns(company: str) -> list[str]:
    domain_hint = re.sub(r"[^a-z0-9]", "", company.lower())
    if not domain_hint:
        domain_hint = "company"
    domain = f"{domain_hint}.com"
    return [
        f"firstname.lastname@{domain}",
        f"firstinitiallastname@{domain}",
        f"firstname@{domain}",
        f"careers@{domain}",
        f"jobs@{domain}",
    ]


def find_public_contacts(company: str, role: str) -> list[dict[str, str]]:
    """Return public contacts from Hunter when configured; otherwise stay offline."""
    api_key = os.getenv("HUNTER_API_KEY")
    if not api_key:
        return []
    domain = re.sub(r"[^a-z0-9]", "", company.lower())
    if not domain:
        return []
    url = (
        "https://api.hunter.io/v2/domain-search"
        f"?domain={domain}.com&limit=10&api_key={api_key}"
    )
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return []
    emails = payload.get("data", {}).get("emails", [])
    role_terms = {part.lower() for part in re.findall(r"[a-zA-Z]{3,}", role)}
    contacts: list[dict[str, str]] = []
    for item in emails:
        position = (item.get("position") or "").lower()
        department = (item.get("department") or "").lower()
        is_relevant = any(term in position or term in department for term in role_terms)
        is_recruiter = any(term in position for term in ["recruit", "talent", "people", "hr"])
        if is_relevant or is_recruiter or len(contacts) < 3:
            contacts.append(
                {
                    "email": item.get("value", ""),
                    "name": " ".join(
                        part
                        for part in [item.get("first_name", ""), item.get("last_name", "")]
                        if part
                    ),
                    "position": item.get("position", ""),
                    "source": "Hunter public domain search",
                }
            )
    return [contact for contact in contacts if contact["email"]][:8]


def _extract_company(text: str) -> str:
    patterns = [
        r"(?:company|organization|employer)\s*[:\-]\s*([A-Z][A-Za-z0-9&.,' -]{1,60}?)(?:\s{2,}| Role:| Position:| Job Title:|$)",
        r"(?:at|join)\s+([A-Z][A-Za-z0-9&.' -]{2,60})\s+(?:as|is|we|team|,)",
        r"About\s+([A-Z][A-Za-z0-9&.' -]{2,60})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip(" .,-")
    return "Target Company"


def _extract_role(text: str) -> str:
    patterns = [
        r"(?:job title|role|position)\s*[:\-]\s*([A-Za-z0-9&/.,' +#-]{2,80}?)(?:\s{2,}| We | You | Responsibilities| Requirements|$)",
        r"hiring\s+(?:a|an)?\s*([A-Za-z0-9&/.,' +#-]{2,80}?)(?:\s{2,}| We | You | Responsibilities| Requirements|$)",
        r"([A-Z][A-Za-z0-9&/.,' +#-]{2,80})\s+(?:role|position)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip(" .,-")
    return "Open Role"


def _extract_seniority(lower: str) -> str:
    for label in ["intern", "junior", "associate", "mid", "senior", "lead", "principal", "manager"]:
        if label in lower:
            return label
    return "not specified"


def _summarize_jd(text: str) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(sentences[:3])[:700]


def _try_openai_pack(profile: dict[str, Any], jd: str, analysis: dict[str, Any]) -> dict[str, str] | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    model = os.getenv("OPENAI_MODEL") or "gpt-5.5"
    prompt = {
        "task": "Create a truthful tailored resume draft and referral email.",
        "rules": [
            "Do not invent employers, degrees, dates, metrics, certifications, or tools.",
            "Preserve the candidate's original resume content; add a clearly marked targeted summary/keyword layer only when useful.",
            "Use the JD only to prioritize wording and keywords.",
        ],
        "candidate_profile": {
            "name": profile.get("name"),
            "email": profile.get("email"),
            "phone": profile.get("phone"),
            "linkedin": profile.get("linkedin"),
            "portfolio": profile.get("portfolio"),
            "resume": profile.get("resume"),
        },
        "jd_analysis": analysis,
        "job_description": jd,
        "output_json_schema": {
            "resume": "string",
            "referral_email": "string",
        },
    }
    body = json.dumps(
        {
            "model": model,
            "input": [
                {
                    "role": "system",
                    "content": "You are a careful career assistant that keeps resume claims truthful.",
                },
                {"role": "user", "content": json.dumps(prompt)},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    text = _response_text(payload)
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {"resume": text, "referral_email": draft_referral_email(profile, analysis)}
    return parsed if isinstance(parsed, dict) else None


def _response_text(payload: dict[str, Any]) -> str:
    if isinstance(payload.get("output_text"), str):
        return payload["output_text"]
    chunks: list[str] = []
    for item in payload.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"}:
                chunks.append(content.get("text", ""))
    return "\n".join(chunk for chunk in chunks if chunk).strip()
