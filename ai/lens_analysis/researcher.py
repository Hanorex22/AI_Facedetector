"""
External Product Research Module for Smart Eyewear Advisor.

Searches public web/manufacturer catalog listings when identifiable brand
or product name details are provided, extracts ONLY explicitly stated
product facts and source URLs, and handles offline/unavailable search
gracefully without ever inventing product specs.
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

import httpx


TRUSTED_OPTICAL_DOMAINS = (
    "ray-ban.com",
    "oliverpeoples.com",
    "tomford.com",
    "tomfordfashion.com",
    "persol.com",
    "warbyparker.com",
    "gucci.com",
    "oakley.com",
    "lindberg.com",
    "moscot.com",
    "essilor.com",
    "zeiss.com",
    "framesdirect.com",
    "lenscrafters.com",
    "sunglasshut.com",
    "specsavers.com",
    "eyebuydirect.com",
    "zennioptical.com",
    "smartbuyglasses.com",
    "glassesusa.com",
)

_SHAPE_KEYWORDS = [
    ("Wayfarer", ("wayfarer",)),
    ("Aviator", ("aviator", "pilot")),
    ("Cat Eye", ("cat eye", "cat-eye")),
    ("Browline", ("browline", "clubmaster")),
    ("Rimless", ("rimless",)),
    ("Semi-rimless", ("semi-rimless", "semi rimless", "half-rim")),
    ("Rectangle", ("rectangle", "rectangular")),
    ("Square", ("square",)),
    ("Round", ("round",)),
    ("Oval", ("oval",)),
    ("Geometric", ("geometric", "hexagonal", "octagonal")),
]

_COLOR_KEYWORDS = [
    ("Tortoise", ("tortoise", "havana")),
    ("Black", ("matte black", "jet black", "black")),
    ("Brown", ("espresso", "dark brown", "brown")),
    ("Gold", ("rose gold", "brushed gold", "gold")),
    ("Silver", ("silver", "platinum", "chrome")),
    ("Gunmetal", ("gunmetal", "charcoal")),
    ("Blue", ("cobalt", "navy", "blue")),
    ("Crystal", ("crystal", "clear", "transparent")),
]


def _clean_html_text(raw: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(no_tags)).strip()


def _extract_ddg_target_url(href: str) -> str:
    if "uddg=" in href:
        parsed = urlparse(href)
        qs = parse_qs(parsed.query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    return href


def _extract_explicit_dimensions(text: str) -> Optional[Dict[str, int]]:
    """
    Extract optical frame dimensions ONLY when explicitly written in standard
    bridge/lens/temple notation (e.g. 52-18-145 or 52 □ 18 - 145).
    """
    m = re.search(r"\b(4[4-9]|5\d|6[0-4])\s*[-–□/]\s*(1[4-9]|2[0-4])\s*[-–/]\s*(1[2-5]\d)\b", text)
    if m:
        return {
            "lensWidthMm": int(m.group(1)),
            "bridgeWidthMm": int(m.group(2)),
            "templeLengthMm": int(m.group(3)),
        }
    return None


class ExternalProductResearcher:
    """Queries public optical catalog listings with safe timeouts and fallback."""

    SEARCH_URL = "https://html.duckduckgo.com/html/"

    async def research(
        self,
        brand: Optional[str] = None,
        product_name: Optional[str] = None,
        frame_shape: Optional[str] = None,
        color: Optional[str] = None,
    ) -> Dict[str, Any]:
        brand_clean = (brand or "").strip()
        name_clean = (product_name or "").strip()

        # Without a brand or product name, a specific catalog item cannot be reliably identified online.
        if not brand_clean and not name_clean:
            return {
                "researchStatus": "Research Unavailable",
                "found": False,
                "query": None,
                "message": "No brand or product model name provided for external catalog lookup; relying on AI visual analysis.",
                "sources": [],
                "extractedFacts": {},
            }

        query_terms = [t for t in [brand_clean, name_clean, frame_shape or "", "eyeglasses frame"] if t]
        query = " ".join(query_terms).strip()

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(4.5, connect=2.5),
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SmartEyewearVerifier/1.0"},
            ) as client:
                resp = await client.post(self.SEARCH_URL, data={"q": query})
                if resp.status_code != 200 or not resp.text:
                    return {
                        "researchStatus": "Research Unavailable",
                        "found": False,
                        "query": query,
                        "message": f"External catalog search returned HTTP {resp.status_code}. Saved visual analysis remains available.",
                        "sources": [],
                        "extractedFacts": {},
                    }

                sources = self._parse_ddg_html(resp.text)
        except Exception as exc:
            return {
                "researchStatus": "Research Unavailable",
                "found": False,
                "query": query,
                "message": f"External research service unreachable ({type(exc).__name__}). Continuing with AI image verification.",
                "sources": [],
                "extractedFacts": {},
            }

        if not sources:
            return {
                "researchStatus": "Research Unavailable",
                "found": False,
                "query": query,
                "message": "No verifiable matching product catalog entries found online for this query.",
                "sources": [],
                "extractedFacts": {},
            }

        # Extract explicitly mentioned facts from top matching results
        combined_text = " ".join(f"{s['title']} {s['snippet']}" for s in sources[:3]).lower()
        found_shapes: List[str] = []
        for shape_label, kws in _SHAPE_KEYWORDS:
            if any(kw in combined_text for kw in kws):
                found_shapes.append(shape_label)

        found_colors: List[str] = []
        for color_label, kws in _COLOR_KEYWORDS:
            if any(kw in combined_text for kw in kws):
                found_colors.append(color_label)

        dims = _extract_explicit_dimensions(
            " ".join(f"{s['title']} {s['snippet']}" for s in sources[:3])
        )

        extracted_facts: Dict[str, Any] = {
            "matchedTitle": sources[0]["title"],
            "mentionedShapes": found_shapes,
            "mentionedColors": found_colors,
        }
        if dims:
            extracted_facts["dimensions"] = dims

        has_trusted = any(s["isOfficialOrCatalog"] for s in sources)
        return {
            "researchStatus": "Verified" if has_trusted else "Needs Review",
            "found": True,
            "query": query,
            "message": (
                f"Found {len(sources)} catalog reference(s) for '{query}'."
                if has_trusted
                else f"Found {len(sources)} web reference(s) (non-official domains) — please review carefully."
            ),
            "sources": sources[:4],
            "extractedFacts": extracted_facts,
        }

    def _parse_ddg_html(self, html_text: str) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        link_matches = list(
            re.finditer(
                r'<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                html_text,
                re.IGNORECASE | re.DOTALL,
            )
        )
        snippet_matches = list(
            re.finditer(
                r'class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</(?:a|div|span)>',
                html_text,
                re.IGNORECASE | re.DOTALL,
            )
        )

        for idx, m in enumerate(link_matches[:6]):
            raw_href = html.unescape(m.group(1))
            url = _extract_ddg_target_url(raw_href)
            if not url.startswith("http"):
                continue
            title = _clean_html_text(m.group(2))
            snippet = _clean_html_text(snippet_matches[idx].group(1)) if idx < len(snippet_matches) else ""
            domain = urlparse(url).netloc.lower().lstrip("www.")
            is_trusted = any(td in domain for td in TRUSTED_OPTICAL_DOMAINS)
            results.append({
                "title": title,
                "url": url,
                "domain": domain,
                "snippet": snippet,
                "isOfficialOrCatalog": is_trusted,
            })

        # Sort trusted optical/manufacturer domains first
        results.sort(key=lambda r: (not r["isOfficialOrCatalog"]))
        return results


external_product_researcher = ExternalProductResearcher()
