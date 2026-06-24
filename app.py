import html
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests
import streamlit as st
from bs4 import BeautifulSoup


# -----------------------------
# Portfolio setup
# -----------------------------
COMPANIES = {
    "Siemens Healthineers": {
        "direct_queries": [
            '"Siemens Healthineers"',
            '"Siemens Healthineers AG"',
            '"Varian Medical"',
            '"Varian Medical Systems"',
        ],
        "direct_terms": [
            "siemens healthineers",
            "siemens-healthineers",
            "varian medical",
            "varian medical systems",
            "varian",
        ],
        "sector_queries": [
            '"medical imaging" earnings',
            '"radiotherapy" market',
            '"diagnostics" "healthcare equipment"',
            '"hospital spending" "medical devices"',
            '"healthcare equipment" market',
        ],
        "sector_terms": [
            "medical imaging",
            "radiotherapy",
            "diagnostics",
            "healthcare equipment",
            "hospital spending",
            "medical devices",
            "cancer treatment",
        ],
    },
    "ANTA Sports": {
        "direct_queries": [
            '"ANTA Sports"',
            '"Anta Sports Products"',
            '"FILA China"',
            '"Amer Sports"',
        ],
        "direct_terms": [
            "anta sports",
            "anta sports products",
            "fila china",
            "amer sports",
            "arc'teryx",
            "salomon",
        ],
        "sector_queries": [
            '"China retail sales" sportswear',
            '"Chinese consumer demand" apparel',
            '"sportswear" China',
            '"athletic apparel" China',
            '"Hong Kong stocks" consumer',
        ],
        "sector_terms": [
            "china retail sales",
            "chinese consumer",
            "consumer demand",
            "sportswear",
            "athletic apparel",
            "retail sales",
            "hong kong stocks",
        ],
    },
    "Tomra": {
        "direct_queries": [
            '"Tomra"',
            '"Tomra Systems"',
            '"Tomra Systems ASA"',
        ],
        "direct_terms": [
            "tomra",
            "tomra systems",
            "tomra systems asa",
        ],
        "sector_queries": [
            '"deposit return scheme"',
            '"reverse vending"',
            '"recycling regulation"',
            '"bottle recycling" regulation',
            '"waste sorting" technology',
            '"circular economy" recycling',
        ],
        "sector_terms": [
            "deposit return",
            "deposit return scheme",
            "reverse vending",
            "recycling regulation",
            "bottle recycling",
            "waste sorting",
            "circular economy",
        ],
    },
    "Verbund": {
        "direct_queries": [
            '"Verbund AG"',
            '"Verbund" Austria electricity',
            '"Verbund" hydropower',
        ],
        "direct_terms": [
            "verbund ag",
            "verbund",
            "austrian utility",
        ],
        "sector_queries": [
            '"European power prices"',
            '"Austrian electricity"',
            '"hydropower" Europe',
            '"electricity prices" Europe',
            '"energy regulation" Europe',
            '"renewable power" Austria',
        ],
        "sector_terms": [
            "european power prices",
            "austrian electricity",
            "hydropower",
            "electricity prices",
            "energy regulation",
            "renewable power",
            "power prices",
        ],
    },
}

PREMIUM_DOMAINS = {
    "reuters.com": "Reuters",
    "bloomberg.com": "Bloomberg",
    "ft.com": "Financial Times",
    "wsj.com": "Wall Street Journal",
    "barrons.com": "Barron's",
    "cnbc.com": "CNBC",
    "marketwatch.com": "MarketWatch",
    "morningstar.com": "Morningstar",
}

BALANCED_DOMAINS = {
    **PREMIUM_DOMAINS,
    "apnews.com": "Associated Press",
    "bbc.com": "BBC",
    "bbc.co.uk": "BBC",
    "dw.com": "Deutsche Welle",
    "euronews.com": "Euronews",
    "scmp.com": "South China Morning Post",
    "nikkei.com": "Nikkei Asia",
    "caixinglobal.com": "Caixin Global",
    "finance.yahoo.com": "Yahoo Finance",
    "investing.com": "Investing.com",
    "marketscreener.com": "MarketScreener",
    "nasdaq.com": "Nasdaq",
    "globenewswire.com": "GlobeNewswire",
    "businesswire.com": "Business Wire",
    "prnewswire.com": "PR Newswire",
}

BROAD_BUT_STILL_USEFUL = {
    **BALANCED_DOMAINS,
    "seekingalpha.com": "Seeking Alpha",
    "stocktitan.net": "StockTitan",
    "tipranks.com": "TipRanks",
    "fool.com": "Motley Fool",
    "zacks.com": "Zacks",
    "thestreet.com": "TheStreet",
    "rttnews.com": "RTTNews",
    "finanznachrichten.de": "FinanzNachrichten",
}

SOURCE_MODES = {
    "Strict finance sources": PREMIUM_DOMAINS,
    "Recommended balance": BALANCED_DOMAINS,
    "Maximum coverage": BROAD_BUT_STILL_USEFUL,
}

FINANCE_EVENT_TERMS = [
    "earnings",
    "results",
    "profit",
    "revenue",
    "sales",
    "margin",
    "guidance",
    "forecast",
    "outlook",
    "shares",
    "stock",
    "dividend",
    "acquisition",
    "merger",
    "deal",
    "contract",
    "regulation",
    "lawsuit",
    "tariff",
    "ceo",
    "cfo",
    "downgrade",
    "upgrade",
    "analyst",
]

EXCLUDE_TERMS = [
    "job",
    "jobs",
    "career",
    "careers",
    "hiring",
    "coupon",
    "discount",
    "promo",
    "advertisement",
    "sponsored",
    "football match",
    "basketball",
    "tennis",
    "celebrity",
]


# -----------------------------
# Streamlit page setup
# -----------------------------
st.set_page_config(
    page_title="Portfolio News Dashboard",
    page_icon="📰",
    layout="wide",
)

st.markdown(
    """
    <style>
    .main .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
        max-width: 1550px;
    }
    .news-table {
        width: 100%;
        border-collapse: collapse;
        table-layout: fixed;
        margin-top: 0.6rem;
        margin-bottom: 1.4rem;
        font-size: 0.95rem;
    }
    .news-table th {
        text-align: left;
        background: #f4f6f8;
        border-bottom: 1px solid #d8dee4;
        padding: 10px 12px;
        font-weight: 700;
    }
    .news-table td {
        border-bottom: 1px solid #e5e7eb;
        vertical-align: top;
        padding: 12px;
        line-height: 1.45;
        word-wrap: break-word;
        overflow-wrap: anywhere;
    }
    .news-table .title {
        width: 25%;
        font-weight: 650;
    }
    .news-table .summary {
        width: 38%;
    }
    .news-table .why {
        width: 18%;
        color: #ff4b4b;
        font-weight: 650;
    }
    .news-table .date {
        width: 9%;
        white-space: nowrap;
    }
    .news-table .publisher {
        width: 10%;
        font-weight: 650;
    }
    .news-table a {
        text-decoration: none;
    }
    .small-muted {
        color: #6b7280;
        font-size: 0.9rem;
    }
    .score-pill {
        display: inline-block;
        background: #fff0f0;
        color: #ff4b4b;
        border: 1px solid #ffb3b3;
        border-radius: 999px;
        padding: 2px 8px;
        margin-bottom: 6px;
        font-size: 0.8rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------
# Helpers
# -----------------------------
def clean_text(value: str) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def normalize_domain(domain_or_url: str) -> str:
    if not domain_or_url:
        return ""
    value = domain_or_url.strip().lower()
    if value.startswith("http"):
        value = urlparse(value).netloc.lower()
    return value.replace("www.", "")


def base_domain(domain_or_url: str) -> str:
    d = normalize_domain(domain_or_url)
    parts = d.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return d


def source_display_name(domain: str, allowed_domains: dict) -> str:
    d = normalize_domain(domain)
    b = base_domain(d)

    if d in allowed_domains:
        return allowed_domains[d]
    if b in allowed_domains:
        return allowed_domains[b]

    for allowed, name in allowed_domains.items():
        if d.endswith("." + allowed) or allowed in d:
            return name

    if b:
        return b.split(".")[0].replace("-", " ").title()
    return "Source"


def article_date(article: dict) -> str:
    raw = article.get("seendate") or article.get("date") or article.get("published_at") or ""
    raw = str(raw)
    # GDELT dates often look like 20260624143000 or 20260624T143000Z
    try:
        digits = re.sub(r"\D", "", raw)
        if len(digits) >= 8:
            dt = datetime.strptime(digits[:8], "%Y%m%d")
            return dt.strftime("%d %b %Y")
    except Exception:
        pass
    return raw[:10]


def article_datetime_for_sort(article: dict) -> str:
    return str(article.get("seendate") or article.get("date") or "")


def text_blob(article: dict) -> str:
    return " ".join(
        [
            clean_text(article.get("title", "")),
            clean_text(article.get("description", "")),
            clean_text(article.get("url", "")),
            clean_text(article.get("domain", "")),
        ]
    ).lower()


def contains_any(text: str, terms: list[str]) -> list[str]:
    found = []
    low = text.lower()
    for term in terms:
        term_low = term.lower()
        if term_low in low:
            found.append(term)
    return found


def is_excluded(article: dict) -> bool:
    blob = text_blob(article)
    return any(term in blob for term in EXCLUDE_TERMS)


def is_allowed_domain(article: dict, allowed_domains: dict) -> bool:
    domain = normalize_domain(article.get("domain") or article.get("url") or "")
    b = base_domain(domain)
    if domain in allowed_domains or b in allowed_domains:
        return True
    return any(domain.endswith("." + allowed) for allowed in allowed_domains)


def build_gdelt_url(query: str, timespan: str, maxrecords: int, sort: str) -> str:
    return "https://api.gdeltproject.org/api/v2/doc/doc"


@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)
def fetch_gdelt(query: str, timespan: str, maxrecords: int, sort: str) -> list[dict]:
    """Fetch articles from GDELT DOC 2.0 Article List."""
    params = {
        "query": query,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": maxrecords,
        "sort": sort,
        "timespan": timespan,
    }

    headers = {
        "User-Agent": "PortfolioNewsDashboard/1.0 (personal research Streamlit app)"
    }

    response = requests.get(
        build_gdelt_url(query, timespan, maxrecords, sort),
        params=params,
        headers=headers,
        timeout=25,
    )
    response.raise_for_status()

    data = response.json()
    return data.get("articles", []) or []


@st.cache_data(ttl=7 * 24 * 60 * 60, show_spinner=False)
def fetch_page_meta_description(url: str) -> str:
    """Try to fetch a real meta description from the original article page."""
    if not url:
        return ""

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
        )
    }

    try:
        response = requests.get(url, headers=headers, timeout=6)
        if response.status_code >= 400:
            return ""

        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type:
            return ""

        soup = BeautifulSoup(response.text[:300000], "html.parser")

        candidates = [
            ("meta", {"name": "description"}),
            ("meta", {"property": "og:description"}),
            ("meta", {"name": "twitter:description"}),
        ]

        for tag_name, attrs in candidates:
            tag = soup.find(tag_name, attrs=attrs)
            if tag and tag.get("content"):
                return clean_text(tag.get("content"))

    except Exception:
        return ""

    return ""


def make_summary(article: dict, use_page_summaries: bool) -> str:
    title = clean_text(article.get("title", ""))
    description = clean_text(article.get("description", ""))

    if use_page_summaries:
        meta = fetch_page_meta_description(article.get("url", ""))
        if meta:
            return meta[:650] + ("…" if len(meta) > 650 else "")

    if description:
        return description[:650] + ("…" if len(description) > 650 else "")

    if title:
        return f"This article discusses: {title}"

    return "No summary was available for this article."


def relevance_score_and_reason(article: dict, company: dict, section: str, allowed_domains: dict) -> tuple[int, str]:
    blob = text_blob(article)
    title = clean_text(article.get("title", "")).lower()
    score = 0
    reasons = []

    direct_hits = contains_any(blob, company["direct_terms"])
    direct_title_hits = contains_any(title, company["direct_terms"])
    sector_hits = contains_any(blob, company["sector_terms"])
    event_hits = contains_any(blob, FINANCE_EVENT_TERMS)

    if section == "company":
        if direct_title_hits:
            score += 55
            reasons.append("company named in title")
        elif direct_hits:
            score += 40
            reasons.append("company directly mentioned")
        else:
            score -= 60
            reasons.append("weak company link")
    else:
        if sector_hits:
            score += 35
            examples = ", ".join(sector_hits[:2])
            reasons.append(f"sector driver: {examples}")
        if direct_hits:
            score += 15
            reasons.append("also mentions company")

    if event_hits:
        score += min(25, 5 * len(event_hits))
        examples = ", ".join(event_hits[:3])
        reasons.append(f"market event: {examples}")

    if is_allowed_domain(article, allowed_domains):
        score += 20
        reasons.append("trusted source")

    # Newer is usually better. GDELT sorts by newest, but add a small reward if date is present.
    if article.get("seendate") or article.get("date"):
        score += 5
        reasons.append("recent article")

    if is_excluded(article):
        score -= 100
        reasons.append("excluded topic")

    if not reasons:
        reasons.append("matched search query")

    return score, "; ".join(reasons[:4]) + "."


def deduplicate(articles: list[dict]) -> list[dict]:
    seen = set()
    output = []
    for article in articles:
        url = clean_text(article.get("url", "")).lower()
        title = clean_text(article.get("title", "")).lower()
        key = url or title
        if not key or key in seen:
            continue
        seen.add(key)
        output.append(article)
    return output


def collect_articles(
    queries: list[str],
    company: dict,
    section: str,
    allowed_domains: dict,
    timespan: str,
    maxrecords_per_query: int,
    strict_sources: bool,
    top_n: int,
    sort: str,
) -> list[dict]:
    all_articles = []

    for query in queries:
        try:
            fetched = fetch_gdelt(query, timespan, maxrecords_per_query, sort)
            for article in fetched:
                article["_query"] = query
                all_articles.append(article)
        except Exception as exc:
            st.warning(f"GDELT query failed for `{query}`: {exc}")

    articles = deduplicate(all_articles)

    # Basic filtering.
    filtered = []
    for article in articles:
        if is_excluded(article):
            continue

        if strict_sources and not is_allowed_domain(article, allowed_domains):
            continue

        score, reason = relevance_score_and_reason(article, company, section, allowed_domains)

        # Company section should really mention the company/brand.
        if section == "company" and score < 25:
            continue

        # Sector section should be broad but not random.
        if section == "sector" and score < 20:
            continue

        article["_score"] = score
        article["_why"] = reason
        filtered.append(article)

    filtered.sort(
        key=lambda a: (
            int(a.get("_score", 0)),
            article_datetime_for_sort(a),
        ),
        reverse=True,
    )

    return filtered[:top_n]


def render_table(articles: list[dict], allowed_domains: dict, use_page_summaries: bool):
    if not articles:
        st.info(
            "No matching articles found with these settings. Try: more days back, Recommended/Maximum coverage mode, or switch off strict-source filtering."
        )
        return

    rows = []
    for article in articles:
        url = clean_text(article.get("url", ""))
        title = clean_text(article.get("title", "Untitled article"))
        summary = make_summary(article, use_page_summaries)
        why = clean_text(article.get("_why", "Matched search query."))
        score = int(article.get("_score", 0))
        date = article_date(article)
        domain = normalize_domain(article.get("domain") or url)
        publisher = source_display_name(domain, allowed_domains)

        safe_url = html.escape(url, quote=True)
        safe_title = html.escape(title)
        safe_summary = html.escape(summary)
        safe_why = html.escape(why)
        safe_date = html.escape(date)
        safe_publisher = html.escape(publisher)

        title_html = f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_title}</a>' if url else safe_title
        publisher_html = f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_publisher}</a>' if url else safe_publisher

        rows.append(
            f"""
            <tr>
                <td class="title">{title_html}</td>
                <td class="summary">{safe_summary}</td>
                <td class="why"><span class="score-pill">Score {score}</span><br>{safe_why}</td>
                <td class="date">{safe_date}</td>
                <td class="publisher">{publisher_html}</td>
            </tr>
            """
        )

    st.markdown(
        f"""
        <table class="news-table">
            <thead>
                <tr>
                    <th>Title of Article</th>
                    <th>Short Summary</th>
                    <th>Why relevant?</th>
                    <th>Date</th>
                    <th>Publisher</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows)}
            </tbody>
        </table>
        """,
        unsafe_allow_html=True,
    )


# -----------------------------
# Main app
# -----------------------------
st.title("📰 Portfolio News Dashboard")

st.markdown(
    """
    This version uses **GDELT** as the main article source, so it does not depend on a small daily API-key quota.
    Choose one company at a time to keep the app fast and avoid unnecessary calls.
    """
)

with st.sidebar:
    st.header("Controls")

    company_name = st.selectbox("Company", list(COMPANIES.keys()))
    source_mode = st.selectbox(
        "Source quality mode",
        list(SOURCE_MODES.keys()),
        index=1,
        help="Strict gives fewer but higher-quality sources. Recommended is usually best. Maximum coverage reduces empty results.",
    )

    strict_sources = st.toggle(
        "Only show selected trusted sources",
        value=False,
        help="Turn this ON for maximum source strictness. Leave OFF if you want more articles but still ranked by trusted-source score.",
    )

    top_n = st.slider("Articles per section", min_value=3, max_value=12, value=5, step=1)

    timespan = st.selectbox(
        "Recency window",
        ["1d", "3d", "1w", "2w", "1m", "3m"],
        index=3,
        help="GDELT DOC searches recent online news. Longer windows give more results.",
    )

    maxrecords_per_query = st.slider(
        "Articles fetched per search query",
        min_value=25,
        max_value=250,
        value=100,
        step=25,
        help="Higher means more articles are fetched and filtered locally. This is not a Marketaux request quota.",
    )

    sort = st.selectbox(
        "GDELT sort",
        ["HybridRel", "DateDesc"],
        index=0,
        help="HybridRel usually gives better relevance. DateDesc gives newest first.",
    )

    use_page_summaries = st.toggle(
        "Try to fetch real page summaries",
        value=True,
        help="Uses the article page's meta description where available. Slower, but summaries are better.",
    )

    if st.button("Refresh cache"):
        st.cache_data.clear()
        st.rerun()

allowed_domains = SOURCE_MODES[source_mode]
company = COMPANIES[company_name]

st.subheader(company_name)
st.caption(
    "The app separates direct company articles from broader sector/event articles that could affect the company."
)

with st.expander("Search setup for this company", expanded=False):
    st.write("**Company searches:**", company["direct_queries"])
    st.write("**Sector/event searches:**", company["sector_queries"])
    st.write("**Source mode:**", source_mode)
    st.write("**Strict source filtering:**", strict_sources)

st.markdown("## Company News")
st.markdown('<div class="small-muted">Direct articles about the company, brand, subsidiary, or ticker-related entity.</div>', unsafe_allow_html=True)

with st.spinner(f"Searching direct company news for {company_name}..."):
    company_articles = collect_articles(
        queries=company["direct_queries"],
        company=company,
        section="company",
        allowed_domains=allowed_domains,
        timespan=timespan,
        maxrecords_per_query=maxrecords_per_query,
        strict_sources=strict_sources,
        top_n=top_n,
        sort=sort,
    )
    render_table(company_articles, allowed_domains, use_page_summaries)

st.markdown("## Sector News / Events Affecting the Company")
st.markdown(
    '<div class="small-muted">Broader sector, regulation, consumer, energy, or market events that may influence the company even when the company is not named directly.</div>',
    unsafe_allow_html=True,
)

with st.spinner(f"Searching sector/event news for {company_name}..."):
    sector_articles = collect_articles(
        queries=company["sector_queries"],
        company=company,
        section="sector",
        allowed_domains=allowed_domains,
        timespan=timespan,
        maxrecords_per_query=maxrecords_per_query,
        strict_sources=strict_sources,
        top_n=top_n,
        sort=sort,
    )
    render_table(sector_articles, allowed_domains, use_page_summaries)

st.markdown("---")
st.caption(
    "This is a personal research dashboard, not investment advice. Always read the original linked article before making investment decisions."
)
