#!/usr/bin/env python3
# ============================================================
# Serveur du site Go Horizon 1.1 + relais LiteLLM (même origine)
# ------------------------------------------------------------
# - Sert index.html (et les fichiers du dossier) sur le port 8000.
# - POST /v1/chat/completions : relaie la requête à ton proxy LiteLLM
#   local (127.0.0.1:4000). Si LiteLLM est injoignable ou en erreur,
#   il bascule automatiquement entre les fournisseurs gratuits
#   configurés (clés dans litellm/.env) puis les secours sans clé.
# Le navigateur n'appelle donc que l'adresse du site lui-même :
# aucun problème de cross-port / CORS / contenu mixte.
# Bibliothèque standard uniquement (aucune installation requise).
# ============================================================
import html
import http.client
import ipaddress
import json
import mimetypes
import os
import re
import secrets
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse, unquote

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8000"))
LITELLM_HOST = "127.0.0.1"
LITELLM_PORT = 4000


def load_dotenv():
    """Charge litellm/.env (sans écraser l'environnement existant)."""
    path = os.path.join(ROOT, "litellm", ".env")
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except OSError:
        pass


load_dotenv()


def provider_attempts():
    """Fournisseurs essayés dans l'ordre (après le proxy LiteLLM local)."""
    attempts = []
    if os.environ.get("GEMINI_API_KEY"):
        attempts.append(("generativelanguage.googleapis.com", "/v1beta/openai/chat/completions",
                         os.environ["GEMINI_API_KEY"], "gemini-2.5-flash", True))
    if os.environ.get("GROQ_API_KEY"):
        attempts.append(("api.groq.com", "/openai/v1/chat/completions",
                         os.environ["GROQ_API_KEY"], "openai/gpt-oss-120b", True))
    if os.environ.get("OPENROUTER_API_KEY"):
        attempts.append(("openrouter.ai", "/api/v1/chat/completions",
                         os.environ["OPENROUTER_API_KEY"], "openrouter/free", True))
    if os.environ.get("MISTRAL_API_KEY"):
        attempts.append(("api.mistral.ai", "/v1/chat/completions",
                         os.environ["MISTRAL_API_KEY"], "mistral-small-latest", True))
    # Secours sans clé (mêmes fournisseurs que le groupe "go-horizon-backup" du config LiteLLM)
    attempts.append(("text.pollinations.ai", "/openai/chat/completions", "dummy", "gpt-oss-20b", True))
    attempts.append(("api.llm7.io", "/v1/chat/completions", "unused", "gpt-oss:20b", True))
    return attempts




# ============================================================
# Recherche web pour Go Horizon (sources fiables en priorité)
# ============================================================
SEARCH_CACHE = {}
SEARCH_CACHE_LOCK = threading.Lock()
SEARCH_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
SEARCH_STOPWORDS = {
    "a", "au", "aux", "avec", "ce", "ces", "cet", "cette", "dans", "de", "des", "du", "elle", "en", "est", "et", "il", "ils", "je", "l", "la", "le", "les", "lui", "mais", "ne", "nous", "on", "ou", "par", "pas", "pour", "que", "quel", "quelle", "quels", "quelles", "qui", "quoi", "sa", "se", "ses", "son", "sur", "tu", "un", "une", "vous",
    "the", "a", "an", "and", "are", "as", "at", "for", "in", "is", "of", "on", "or", "to", "what", "when", "where", "who", "why",
    "encore", "toujours", "aussi", "plus", "continue", "continuer", "suite", "apres", "ensuite", "alors", "donc",
    "infos", "info", "information", "informations", "detail", "details", "precision", "precisions", "sujet", "chose", "truc", "ca", "cela", "ceci", "celui", "celle",
    "cherche", "recherche", "chercher", "rechercher", "trouve", "trouver", "verifie", "donne", "montre", "indique", "explique", "expliquer", "parle", "parler",
    "question", "reponse", "etait", "etais", "etre", "avoir", "mere", "merci", "bonjour", "salut", "stp", "internet", "web", "ligne",
}
_OFFICIAL_DOMAINS = {
    "europa.eu", "un.org", "who.int", "unesco.org", "worldbank.org", "imf.org", "oecd.org",
    "service-public.fr", "meteofrance.fr", "legifrance.gouv.fr", "vie-publique.fr", "education.gouv.fr",
    "sante.gouv.fr", "economie.gouv.fr", "interieur.gouv.fr", "justice.gouv.fr", "ecologie.gouv.fr",
    "admin.ch", "canada.ca", "gov.uk",
}
_RESEARCH_DOMAINS = {
    "cnrs.fr", "inserm.fr", "inria.fr", "pasteur.fr", "cea.fr", "ird.fr", "ifremar.fr", "inrae.fr",
    "sciencespo.fr", "france-universites.fr",
}
_ENCYCLOPEDIA_DOMAINS = {
    "wikipedia.org", "wikidata.org", "britannica.com", "larousse.fr", "universalis.fr", "cnrtl.fr",
}
_MEDIA_DOMAINS = {
    "lemonde.fr", "radiofrance.fr", "franceinfo.fr", "francetvinfo.fr", "france24.com", "rfi.fr",
    "ouest-france.fr", "lefigaro.fr", "liberation.fr", "lesechos.fr", "lopinion.fr", "bbc.com", "bbc.co.uk",
    "reuters.com", "apnews.com", "theguardian.com", "dw.com", "euronews.com", "tv5monde.com", "nicematin.com",
    "varmatin.com", "actu.fr",
}
_REFERENCE_DOMAINS = {
    "developer.mozilla.org", "docs.python.org", "w3.org", "ietf.org", "ecma-international.org",
    "numpy.org", "pandas.pydata.org", "react.dev", "vuejs.org", "angular.dev", "nodejs.org",
}
_BLOCKED_DOMAINS = {
    "facebook.com", "instagram.com", "x.com", "twitter.com", "youtube.com", "tiktok.com", "reddit.com",
    "quora.com", "zhihu.com", "bing.com", "duckduckgo.com", "google.com",
}


def _clean_search_text(value, limit=900):
    text = html.unescape(value or "")
    text = re.sub(r"(?is)<(script|style|noscript).*?>.*?</\1>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].strip()


def _normalize_search_text(value):
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def _search_terms(query):
    terms = []
    for term in _normalize_search_text(query).split():
        if len(term) >= 2 and term not in SEARCH_STOPWORDS and term not in terms:
            terms.append(term)
    return terms


def _domain_of(url):
    try:
        host = (urlparse(url).hostname or "").lower().strip(".")
    except Exception:
        return ""
    return host[4:] if host.startswith("www.") else host


def _root_domain(domain):
    parts = [p for p in domain.split(".") if p]
    if len(parts) <= 2:
        return domain
    if ".".join(parts[-2:]) in {"co.uk", "com.au", "co.jp"}:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _source_reliability(domain):
    d = (domain or "").lower()
    root = _root_domain(d)
    if not d or root in _BLOCKED_DOMAINS or d in _BLOCKED_DOMAINS:
        return 0, "Source à éviter"
    if root in _OFFICIAL_DOMAINS or d in _OFFICIAL_DOMAINS or d.endswith((".gouv.fr", ".gov.uk", ".gob.es")) or root.endswith(".gov"):
        return 100, "Source officielle"
    if root in _REFERENCE_DOMAINS or d in _REFERENCE_DOMAINS:
        return 94, "Référence spécialisée"
    if root in _RESEARCH_DOMAINS or d.endswith(".edu") or ".ac." in d or d.startswith("univ-") or ".univ-" in d:
        return 92, "Institution / recherche"
    if root in _ENCYCLOPEDIA_DOMAINS:
        return 84, "Encyclopédie"
    if root in _MEDIA_DOMAINS:
        return 80, "Média fiable"
    if d.startswith("forum.") or d.startswith("community.") or d.startswith("blog."):
        return 28, "Source web"
    if root.endswith(".org") or d.endswith(".edu"):
        return 66, "Organisation / éducation"
    if root.endswith(".fr"):
        return 52, "Source web française"
    return 45, "Source web"


def _relevance_score(query, title, snippet):
    qterms = _search_terms(query)
    if not qterms:
        return 0
    title_norm = " " + _normalize_search_text(title) + " "
    text_norm = " " + _normalize_search_text(title + " " + snippet) + " "
    # Pour une personne/un lieu nommé, exiger le nom complet : évite les faux positifs ("Marie" seule, etc.).
    raw_tokens = re.findall(r"[A-ZÀ-ÖØ-Þ][a-zà-ÿ'’.-]*", query or "")
    skip_capitals = {"Qui", "Que", "Quel", "Quelle", "Quels", "Quelles", "Où", "Quand", "Pourquoi", "Comment", "Combien", "Cherche", "Recherche", "Trouve", "Vérifie", "Est", "Sont", "Le", "La", "Les", "Un", "Une", "Des"}
    entity_terms = []
    for idx, token in enumerate(raw_tokens):
        if idx == 0 and token in skip_capitals:
            continue
        term = _normalize_search_text(token)
        if len(term) >= 3 and term not in SEARCH_STOPWORDS and term not in entity_terms:
            entity_terms.append(term)
    if len(entity_terms) >= 2:
        present = [term for term in entity_terms if (" " + term + " ") in text_norm or term in text_norm]
        if len(present) < len(entity_terms):
            return 0
        if all((" " + term + " ") in title_norm for term in entity_terms):
            score = 14
        else:
            score = 8
    else:
        score = 0
    for term in qterms:
        token = " " + term + " "
        if token in title_norm:
            score += 4
        elif term in title_norm:
            score += 2
        if token in text_norm:
            score += 1
    phrase = " ".join(qterms)
    if len(phrase) >= 8 and phrase in _normalize_search_text(title + " " + snippet):
        score += 6
    # Si on demande une personne, un film/livre/podcast homonyme n'est pas la meilleure source.
    q_norm = _normalize_search_text(query)
    if re.search(r"\b(qui etait|qui est|biographie|naissance|mort|vie de)\b", q_norm):
        if re.search(r"\b(film|documentaire|roman|livre|podcast|emission)\b", title_norm):
            if not re.search(r"\b(film|documentaire|roman|livre|podcast|emission)\b", q_norm):
                score -= 9
        if re.search(r"\b(rue|lycee|ecole|college|universite|etablissement|bac|promotion)\b", title_norm):
            if not re.search(r"\b(rue|lycee|ecole|college|universite|etablissement|bac|promotion)\b", q_norm):
                score -= 10
    return max(0, score)


def _http_get_bytes(url, timeout=8, headers=None, max_bytes=700000):
    req_headers = {"User-Agent": SEARCH_USER_AGENT, "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.6"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(max_bytes + 1)


def _http_get_text(url, timeout=8, headers=None, max_bytes=700000):
    data = _http_get_bytes(url, timeout=timeout, headers=headers, max_bytes=max_bytes)
    return data.decode("utf-8", "ignore")


def _append_search_result(results, query, title, url, snippet="", published="", domain_override="", provider=""):
    title = _clean_search_text(title, 220)
    url = (url or "").strip()
    if not title or not url.startswith(("http://", "https://")):
        return
    domain = _domain_of(domain_override or url) or _domain_of(url)
    reliability, kind = _source_reliability(domain)
    if reliability <= 0 and provider != "Google News":
        return
    snippet = _clean_search_text(snippet, 900)
    relevance = _relevance_score(query, title, snippet)
    results.append({
        "title": title,
        "url": url,
        "domain": domain,
        "snippet": snippet,
        "published": _clean_search_text(published, 80),
        "kind": kind,
        "reliability": reliability,
        "relevance": relevance,
        "provider": provider,
    })


def _fetch_bing_rss(query):
    results = []
    url = "https://www.bing.com/search?format=rss&mkt=fr-FR&setlang=fr&q=" + urllib.parse.quote_plus(query)
    root = ET.fromstring(_http_get_bytes(url, timeout=8))
    for item in root.findall(".//item")[:14]:
        _append_search_result(
            results, query, item.findtext("title") or "", item.findtext("link") or "",
            item.findtext("description") or "", provider="Bing",
        )
    return results


def _fetch_google_news(query):
    results = []
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote_plus(query) +
           "&hl=fr&gl=FR&ceid=FR%3Afr")
    root = ET.fromstring(_http_get_bytes(url, timeout=9, max_bytes=1500000))
    for item in root.findall(".//item")[:12]:
        title = item.findtext("title") or ""
        source_el = item.find("source")
        source_name = (source_el.text or "").strip() if source_el is not None else ""
        source_url = source_el.get("url") if source_el is not None else ""
        if source_name and " - " in title:
            title = title.rsplit(" - ", 1)[0].strip()
        _append_search_result(
            results, query, title, item.findtext("link") or "",
            item.findtext("description") or "", published=item.findtext("pubDate") or "",
            domain_override=source_url, provider="Google News",
        )
        if results and source_name and not results[-1].get("sourceName"):
            results[-1]["sourceName"] = source_name
    return results


def _fetch_wikipedia(query, lang="fr"):
    results = []
    params = {
        "action": "query", "format": "json", "prop": "extracts|info", "inprop": "url",
        "explaintext": "1", "exintro": "1", "generator": "search",
        "gsrsearch": query, "gsrlimit": "6", "gsrnamespace": "0",
    }
    url = "https://%s.wikipedia.org/w/api.php?%s" % (lang, urllib.parse.urlencode(params))
    data = json.loads(_http_get_text(url, timeout=8, headers={"User-Agent": "GoHorizon/1.1 web-research (local assistant; contact: local user)"}))
    pages = []
    for page in (data.get("query", {}).get("pages", {}) or {}).values():
        pages.append(page)
    pages.sort(key=lambda p: p.get("index", 999))
    for page in pages:
        _append_search_result(
            results, query, page.get("title") or "", page.get("canonicalurl") or page.get("fullurl") or "",
            page.get("extract") or "", provider="Wikipedia",
        )
    return results


def _fetch_duckduckgo_instant(query):
    results = []
    url = ("https://api.duckduckgo.com/?q=" + urllib.parse.quote_plus(query) +
           "&format=json&no_html=1&skip_disambig=1")
    data = json.loads(_http_get_text(url, timeout=8))

    def visit_topic(topic):
        if not isinstance(topic, dict):
            return
        if topic.get("FirstURL"):
            text = topic.get("Text") or ""
            parts = re.split(r"\s+-\s+", text, maxsplit=1)
            title = topic.get("Result") or (parts[0] if parts else "")
            snippet = parts[1] if len(parts) > 1 else text
            _append_search_result(results, query, title, topic.get("FirstURL") or "", snippet, provider="DuckDuckGo")
        for child in topic.get("Topics", []) or []:
            visit_topic(child)

    abstract_url = data.get("AbstractURL")
    abstract_text = data.get("AbstractText")
    if abstract_url and abstract_text:
        _append_search_result(results, query, data.get("Heading") or query, abstract_url, abstract_text, provider="DuckDuckGo")
    definition_url = data.get("DefinitionURL")
    if definition_url and data.get("Definition"):
        _append_search_result(results, query, data.get("Heading") or query, definition_url, data.get("Definition"), provider="DuckDuckGo")
    answer_url = data.get("Redirect")
    if answer_url == "":
        answer_url = None
    if answer_url and data.get("Answer"):
        _append_search_result(results, query, data.get("Heading") or query, answer_url, data.get("Answer"), provider="DuckDuckGo")
    for topic in data.get("RelatedTopics", []) or []:
        visit_topic(topic)
    return results[:10]


def _fetch_brave_api(query):
    key = os.environ.get("BRAVE_SEARCH_API_KEY", "").strip()
    if not key:
        return []
    results = []
    url = ("https://api.search.brave.com/res/v1/web/search?q=" + urllib.parse.quote_plus(query) +
           "&count=12&country=FR&search_lang=fr&safesearch=strict")
    data = json.loads(_http_get_text(url, timeout=9, headers={"X-Subscription-Token": key, "Accept": "application/json"}))
    for item in ((data.get("web") or {}).get("results") or [])[:12]:
        _append_search_result(
            results, query, item.get("title") or "", item.get("url") or "",
            item.get("description") or "", provider="Brave",
        )
    return results


class _ReadableTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "svg", "form"}:
            self.skip_depth += 1
        if tag in {"p", "div", "section", "article", "li", "h1", "h2", "h3", "td", "th"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "svg", "form"} and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data):
        if not self.skip_depth:
            self.parts.append(data)


def _is_public_http_url(url):
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().strip("[]")
    except Exception:
        return False
    if parsed.scheme not in {"http", "https"} or not host:
        return False
    if host in {"localhost"} or host.endswith((".local", ".internal", ".lan", ".home")):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified)
    except ValueError:
        return "." in host


def _extract_relevant_page_text(page_html, query):
    parser = _ReadableTextParser()
    try:
        parser.feed(page_html or "")
    except Exception:
        pass
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    if len(text) < 180:
        return ""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) >= 35]
    terms = set(_search_terms(query))
    scored = []
    for idx, sentence in enumerate(sentences[:120]):
        norm = set(_normalize_search_text(sentence).split())
        overlap = len(terms & norm)
        if overlap:
            scored.append((overlap, -idx, sentence))
    scored.sort(reverse=True)
    chosen = []
    used = set()
    for _, _, sentence in scored:
        if sentence in used:
            continue
        used.add(sentence)
        chosen.append(sentence)
        if sum(len(x) + 1 for x in chosen) >= 850:
            break
    summary = " ".join(chosen).strip()
    return summary[:950] if len(summary) >= 120 else text[:700]


def _enrich_search_result(query, result):
    url = result.get("url") or ""
    domain = result.get("domain") or ""
    if domain == "google.com" or "news.google.com" in url or result.get("reliability", 0) < 55:
        return result
    if domain.endswith("wikipedia.org") or domain.endswith("wikidata.org"):
        return result
    if not _is_public_http_url(url):
        return result
    try:
        page_html = _http_get_text(url, timeout=6, max_bytes=420000)
        summary = _extract_relevant_page_text(page_html, query)
        nav_markers = ("Aller au contenu", "Menu principal", "Plan du site", "Se connecter", "Politique de confidentialité")
        if summary and len(summary) < 220:
            summary = ""
        if summary and any(marker.lower() in summary[:260].lower() for marker in nav_markers):
            summary = ""
        if summary:
            result = dict(result)
            result["snippet"] = summary
    except Exception:
        pass
    return result


def _canonical_search_key(result):
    try:
        parsed = urlparse(result.get("url") or "")
        query_items = []
        for key, value in urllib.parse.parse_qsl(parsed.query or "", keep_blank_values=True):
            if key.lower() not in {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "gclid", "fbclid", "oc"}:
                query_items.append((key, value))
        query_items.sort()
        host = (parsed.hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        return (host, parsed.path.rstrip("/").lower(), tuple(query_items))
    except Exception:
        return (result.get("url") or "",)


def web_search(query, lang="fr", limit=6, mode="auto"):
    query = _clean_search_text(query, 240)
    limit = max(3, min(8, int(limit or 6)))
    if len(query) < 2:
        return {"query": query, "results": [], "error": "Requête trop courte"}
    cache_key = (_normalize_search_text(query), lang or "fr", limit, mode or "auto")
    now = time.time()
    with SEARCH_CACHE_LOCK:
        cached = SEARCH_CACHE.get(cache_key)
        if cached and cached[0] > now:
            return cached[1]

    fetchers = [_fetch_bing_rss, _fetch_duckduckgo_instant, _fetch_google_news]
    fetchers.append(lambda q: _fetch_wikipedia(q, "fr" if (lang or "fr").startswith("fr") else "en"))
    if os.environ.get("BRAVE_SEARCH_API_KEY"):
        fetchers.append(_fetch_brave_api)

    merged = []
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(fn, query) for fn in fetchers]
        for fut in as_completed(futures):
            try:
                merged.extend(fut.result() or [])
            except Exception as exc:
                sys.stderr.write("[recherche] fournisseur indisponible: %s\n" % exc)
                sys.stderr.flush()

    # Déduplication puis classement : fiabilité d'abord, pertinence ensuite.
    unique = {}
    for result in merged:
        if result.get("relevance", 0) <= 0 and result.get("reliability", 0) < 90:
            continue
        key = _canonical_search_key(result)
        title_key = _normalize_search_text(result.get("title") or "")
        dedupe_key = key if key[0] else title_key
        previous = unique.get(dedupe_key)
        score = result.get("reliability", 0) * 1.35 + result.get("relevance", 0) * 7
        if mode == "general" and result.get("provider") == "Google News":
            score -= 18
        result = dict(result)
        result["_score"] = score
        if previous is None or score > previous.get("_score", 0):
            unique[dedupe_key] = result

    ranked = sorted(unique.values(), key=lambda r: r.get("_score", 0), reverse=True)
    reliable = [r for r in ranked if r.get("reliability", 0) >= 70]
    standard = [r for r in ranked if r.get("reliability", 0) >= 58]
    selected_pool = reliable if len(reliable) >= 2 else standard
    if not selected_pool:
        # Pas de source vraiment fiable : on garde quand même les résultats les plus pertinents,
        # ils seront étiquetés « Fiabilité faible » dans la réponse.
        selected_pool = [r for r in ranked if r.get("relevance", 0) > 0] or ranked[:]

    selected = []
    per_domain = {}
    for result in selected_pool:
        domain = result.get("domain") or ""
        if per_domain.get(domain, 0) >= 2:
            continue
        per_domain[domain] = per_domain.get(domain, 0) + 1
        selected.append(result)
        if len(selected) >= limit:
            break

    selected = [_enrich_search_result(query, r) for r in selected[:4]] + selected[4:]
    clean_results = []
    for result in selected:
        reliability = result.get("reliability", 0)
        kind = result.get("kind", "Source web")
        if reliability < 58:
            kind = "Fiabilité faible"
        clean_results.append({
            "title": result.get("title", ""),
            "url": result.get("url", ""),
            "domain": result.get("domain", ""),
            "sourceName": result.get("sourceName", ""),
            "snippet": result.get("snippet", ""),
            "published": result.get("published", ""),
            "kind": kind,
            "reliability": reliability,
        })

    response = {"query": query, "results": clean_results, "provider": "web"}
    with SEARCH_CACHE_LOCK:
        SEARCH_CACHE[cache_key] = (now + 600, response)
    return response


# ---------- Connexion Google du site (OAuth2) ----------
GOOGLE_CFG_PATH = os.path.join(ROOT, "google_oauth.json")
GOOGLE_SESSIONS = {}
GOOGLE_STATES = {}


def google_load_cfg():
    # Hébergement public (ex. Render) : identifiants en variables d'environnement
    # (le système de fichiers y est temporaire, un fichier serait perdu au redémarrage).
    env_id = (os.environ.get("GOOGLE_CLIENT_ID") or "").strip()
    env_sec = (os.environ.get("GOOGLE_CLIENT_SECRET") or "").strip()
    if env_id and env_sec:
        cfg = {"client_id": env_id, "client_secret": env_sec}
        env_redir = (os.environ.get("GOOGLE_REDIRECT_URI") or "").strip()
        if env_redir:
            cfg["redirect_uri"] = env_redir
        return cfg
    try:
        with open(GOOGLE_CFG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if isinstance(cfg, dict) and cfg.get("client_id") and cfg.get("client_secret"):
            return cfg
    except Exception:
        pass
    return None


def google_save_cfg(cfg):
    with open(GOOGLE_CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    try:
        os.chmod(GOOGLE_CFG_PATH, 0o600)
    except Exception:
        pass


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GoHorizon/1.0"

    # -- utilitaires -------------------------------------------------
    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stderr.flush()

    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "authorization, content-type")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    # -- fichiers statiques ------------------------------------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path == "/v1/models":
            return self.handle_models()
        if path == "/api/web-search":
            return self.handle_web_search(parsed)
        if path in ("/api/auth/google/config", "/api/auth/google/login", "/api/auth/google/callback", "/api/auth/google/me"):
            if path.endswith("/config"):
                return self.handle_google_config_get(parsed)
            if path.endswith("/login"):
                return self.handle_google_login(parsed)
            if path.endswith("/callback"):
                return self.handle_google_callback(parsed)
            return self.handle_google_me(parsed)
        if path in ("/", ""):
            # Redirection versionnée : casse les caches navigateur qui serviraient
            # une ancienne page du site (ancienne logique d'adresses IA).
            self.send_response(302)
            self.send_header("Location", "/index.html?v=20261225-relais2")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        # Sécurité : rester dans ROOT
        target = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
        if not (target == ROOT or target.startswith(ROOT + os.sep)):
            return self.send_text(403, "Forbidden")
        if not os.path.isfile(target):
            return self.send_text(404, "Not Found")
        ctype = mimetypes.guess_type(target)[0] or "application/octet-stream"
        with open(target, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_cors()
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_text(self, code, text):
        data = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_cors()
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, code, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_cors()
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def handle_web_search(self, parsed):
        params = parse_qs(parsed.query or "")
        query = (params.get("q", [""])[0] or "").strip()[:240]
        lang = (params.get("lang", ["fr"])[0] or "fr")[:12]
        mode = (params.get("mode", ["auto"])[0] or "auto")[:12]
        if mode not in {"auto", "general", "news"}:
            mode = "auto"
        try:
            limit = int(params.get("limit", ["6"])[0] or 6)
        except Exception:
            limit = 6
        try:
            result = web_search(query, lang=lang, limit=limit, mode=mode)
        except Exception as exc:
            sys.stderr.write("[recherche] erreur: %s\n" % exc)
            sys.stderr.flush()
            result = {"query": query, "results": [], "error": "Recherche web indisponible"}
        return self.send_json(200, result)

    def handle_models(self):
        # Interroge le proxy LiteLLM local ; à défaut, liste synthétique.
        try:
            conn = http.client.HTTPConnection(LITELLM_HOST, LITELLM_PORT, timeout=3)
            headers = {}
            auth = self.headers.get("Authorization")
            if auth:
                headers["Authorization"] = auth
            conn.request("GET", "/v1/models", headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            conn.close()
            if resp.status == 200:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_cors()
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        except OSError:
            pass
        data = json.dumps({"object": "list", "data": [
            {"id": "go-horizon", "object": "model"},
            {"id": "go-horizon-backup", "object": "model"},
        ]}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_cors()
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # -- relais IA -----------------------------------------------------
    # -- Connexion Google du site (OAuth2) -----------------------------
    def _req_scheme(self):
        proto = (self.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        if proto in ("https", "http"):
            return proto
        host = self.headers.get("Host") or ""
        if "e2b.app" in host:
            return "https"
        return "http"

    def _google_redirect_uri(self, cfg):
        if cfg and cfg.get("redirect_uri"):
            return cfg["redirect_uri"]
        host = self.headers.get("Host") or ("127.0.0.1:%d" % PORT)
        return "%s://%s/api/auth/google/callback" % (self._req_scheme(), host)

    def _cookie_value(self, name):
        raw = self.headers.get("Cookie") or ""
        for part in raw.split(";"):
            part = part.strip()
            if part.startswith(name + "="):
                return unquote(part[len(name) + 1:])
        return ""

    def _send_redirect(self, location, extra=None):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        if extra:
            for k, v in extra:
                self.send_header(k, v)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def handle_google_config_get(self, parsed):
        cfg = google_load_cfg()
        return self.send_json(200, {"configured": bool(cfg), "redirect_uri": self._google_redirect_uri(cfg)})

    def handle_google_config_post(self, parsed):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            body = {}
        cid = str(body.get("client_id") or "").strip()
        sec = str(body.get("client_secret") or "").strip()
        redir = str(body.get("redirect_uri") or "").strip()
        if not cid or not sec:
            return self.send_json(400, {"error": "client_id et client_secret requis"})
        if redir and not (redir.startswith("http://") or redir.startswith("https://")):
            return self.send_json(400, {"error": "redirect_uri invalide"})
        cfg = {"client_id": cid, "client_secret": sec}
        if redir:
            cfg["redirect_uri"] = redir
        try:
            google_save_cfg(cfg)
        except Exception:
            return self.send_json(500, {"error": "enregistrement impossible"})
        return self.send_json(200, {"configured": True, "redirect_uri": self._google_redirect_uri(cfg)})

    def handle_google_login(self, parsed):
        cfg = google_load_cfg()
        if not cfg:
            return self.send_json(503, {"error": "not_configured", "configured": False, "redirect_uri": self._google_redirect_uri(None)})
        state = secrets.token_urlsafe(24)
        now = time.time()
        GOOGLE_STATES[state] = now
        for k in [k for k, v in GOOGLE_STATES.items() if now - v > 600]:
            GOOGLE_STATES.pop(k, None)
        params = {
            "client_id": cfg["client_id"],
            "redirect_uri": self._google_redirect_uri(cfg),
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "online",
            "prompt": "select_account",
            "state": state,
        }
        url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
        cookie = "go_oauth_state=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=600" % state
        return self._send_redirect(url, [("Set-Cookie", cookie)])

    def handle_google_callback(self, parsed):
        def fail(code_name):
            return self._send_redirect("/index.html?go_error=" + code_name)
        cfg = google_load_cfg()
        if not cfg:
            return fail("not_configured")
        qs = parse_qs(parsed.query)
        code = (qs.get("code") or [""])[0]
        state = (qs.get("state") or [""])[0]
        if (qs.get("error") or [""])[0]:
            return fail("google")
        ts = GOOGLE_STATES.pop(state, None)
        if not state or state != self._cookie_value("go_oauth_state") or ts is None or (time.time() - ts > 600):
            return fail("state")
        if not code:
            return fail("code")
        form = urllib.parse.urlencode({
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": self._google_redirect_uri(cfg),
            "grant_type": "authorization_code",
        }).encode("utf-8")
        try:
            req = urllib.request.Request("https://oauth2.googleapis.com/token", data=form, headers={"Content-Type": "application/x-www-form-urlencoded"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                tok = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return fail("token")
        access = tok.get("access_token") or ""
        if not access:
            return fail("token")
        try:
            req2 = urllib.request.Request("https://openidconnect.googleapis.com/v1/userinfo", headers={"Authorization": "Bearer " + access})
            with urllib.request.urlopen(req2, timeout=20) as resp:
                info = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return fail("userinfo")
        email = str(info.get("email") or "").strip()
        if not email or not info.get("sub"):
            return fail("userinfo")
        sid = secrets.token_urlsafe(32)
        GOOGLE_SESSIONS[sid] = {
            "email": email,
            "name": (str(info.get("name") or "").strip() or None),
            "picture": info.get("picture") or None,
            "provider": "Google",
            "ts": int(time.time()),
        }
        secure = "; Secure" if self._req_scheme() == "https" else ""
        cookie = "go_site_session=%s; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000%s" % (sid, secure)
        clear_state = "go_oauth_state=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
        return self._send_redirect("/index.html?go=connected", [("Set-Cookie", cookie), ("Set-Cookie", clear_state)])

    def handle_google_me(self, parsed):
        sid = self._cookie_value("go_site_session")
        user = GOOGLE_SESSIONS.get(sid) if sid else None
        if not user:
            return self.send_json(200, {"connected": False})
        payload = {"connected": True}
        payload.update(user)
        return self.send_json(200, payload)

    def handle_google_logout(self, parsed):
        sid = self._cookie_value("go_site_session")
        if sid:
            GOOGLE_SESSIONS.pop(sid, None)
        secure = "; Secure" if self._req_scheme() == "https" else ""
        cookie = "go_site_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0" + secure
        data = json.dumps({"connected": False}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_cors()
        self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        parsed = urlparse(self.path)
        p = parsed.path.rstrip("/")
        if p == "/api/auth/google/config":
            return self.handle_google_config_post(parsed)
        if p == "/api/auth/google/logout":
            return self.handle_google_logout(parsed)
        if parsed.path.rstrip("/") != "/v1/chat/completions":
            return self.send_text(404, "Not Found")
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            body = {}
        # 1) Proxy LiteLLM local (relais transparent, streaming inclus)
        if self.try_upstream(LITELLM_HOST, LITELLM_PORT, False, "/v1/chat/completions",
                             raw, self.headers.get("Authorization"), "LiteLLM local"):
            return
        # 2) Bascule directe entre fournisseurs gratuits (même logique que les fallbacks LiteLLM)
        for host, path, key, model, use_https in provider_attempts():
            b = dict(body)
            b["model"] = model
            try:
                braw = json.dumps(b).encode("utf-8")
            except Exception:
                continue
            if self.try_upstream(host, 443 if use_https else 80, use_https, path,
                                 braw, "Bearer " + key, model):
                return
        # Tout a échoué
        data = json.dumps({"error": {"message": "Tous les fournisseurs IA ont échoué, réessaie dans quelques secondes."}}).encode("utf-8")
        self.send_response(502)
        self.send_header("Content-Type", "application/json")
        self.send_cors()
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def try_upstream(self, host, port, use_https, path, raw_body, auth_header, label):
        """Tente un fournisseur. True si la réponse a été relayée (succès)."""
        conn_cls = http.client.HTTPSConnection if use_https else http.client.HTTPConnection
        conn = conn_cls(host, port, timeout=120)
        headers = {"Content-Type": "application/json"}
        if auth_header:
            headers["Authorization"] = auth_header
        try:
            conn.request("POST", path, body=raw_body, headers=headers)
            resp = conn.getresponse()
        except (OSError, http.client.HTTPException) as e:
            sys.stderr.write("[relais] %s injoignable (%s)\n" % (label, e))
            sys.stderr.flush()
            try:
                conn.close()
            except Exception:
                pass
            return False
        if resp.status != 200:
            try:
                detail = resp.read(4096).decode("utf-8", "ignore")[:300]
            except Exception:
                detail = ""
            sys.stderr.write("[relais] %s -> HTTP %s %s\n" % (label, resp.status, detail))
            sys.stderr.flush()
            conn.close()
            return False
        # Succès : relais en streaming (chunked), token par token
        sys.stderr.write("[relais] réponse de %s\n" % label)
        sys.stderr.flush()
        ctype = resp.getheader("Content-Type") or "application/json"
        try:
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Transfer-Encoding", "chunked")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Accel-Buffering", "no")
            self.send_cors()
            self.end_headers()
            while True:
                chunk = resp.read1(8192)
                if not chunk:
                    break
                self.wfile.write(("%X\r\n" % len(chunk)).encode("ascii") + chunk + b"\r\n")
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass
        return True


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    print("Go Horizon : site + relais LiteLLM sur le port %d (dossier %s)" % (PORT, ROOT), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
