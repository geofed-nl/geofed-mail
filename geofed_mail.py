#!/usr/bin/env python3
"""Mail from a template, filled in with what a geofed crawl node knows.

    python geofed_mail.py list --node https://vught.noord-brabant.geofed.nl [--errors]
    python geofed_mail.py bedankt-website --node https://... --site kaatjejansvught.nl
    python geofed_mail.py gemeente-geblokkeerd --node https://... --site vught.nl --eml vught.eml
    python geofed_mail.py <template> --lang en ...     (templates/<lang>/; default nl)

The node's public pages give the values: the owner and the crawler's User-Agent (/settings),
the region's name (/region) and the website: its name, type and why a crawl failed
(/regions/<id>/sites). --set key=value adds or overrides any value. A value that is still
missing shows as [key] in the mail and is listed on stderr, so nothing is sent half filled in.

Only the Python standard library is used."""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import socket
import sys
import urllib.parse
import urllib.request
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path
from typing import Any, Callable

TEMPLATES = Path(__file__).resolve().parent / "templates"
USER_AGENT = "geofed-mail/0.1"
DELAY_S = "1"  # the crawler's default pause between two requests to one website
# website types whose news and agenda the crawler follows (geofed/sitetypes.py: focus)
NEWS_TYPES = {"overheid", "vereniging", "nieuws", "evenementen"}
DEFAULT_LANG = "nl"
NO = {"", "0", "nee", "no", "false", "onwaar"}

Fetch = Callable[[str], Any]


def fetch_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


# ---------------------------------------------------------------- what the node knows

def host_of(url: str) -> str:
    """kaatjejansvught.nl for https://www.kaatjejansvught.nl/contact, www.x.nl or x.nl."""
    url = url.strip().lower()
    host = urllib.parse.urlsplit(url if "://" in url else "http://" + url).hostname or ""
    return host.removeprefix("www.")


# ---------------------------------------------------------------- languages

def languages() -> list[str]:
    """Every folder under templates/ with a lang.json: nl, en, ..."""
    return sorted(p.parent.name for p in TEMPLATES.glob("*/lang.json"))


def lang_of(code: str) -> dict[str, Any]:
    """The words the script itself puts in a mail, in that language (templates/<code>/lang.json)."""
    words: dict[str, Any] = json.loads((TEMPLATES / code / "lang.json").read_text(encoding="utf-8"))
    return words


def templates(code: str) -> list[str]:
    return sorted(p.stem for p in (TEMPLATES / code).glob("*.md"))


def local_date(ts: float | None, lang: dict[str, Any]) -> str | None:
    if not ts:
        return None
    d = dt.datetime.fromtimestamp(ts)
    return str(lang["date"]).format(day=d.day, month=lang["months"][d.month - 1], year=d.year)


def observed_of(error: str | None, lang: dict[str, Any]) -> str | None:
    """What the crawler got, in the words of the blocked-site mail, from the node's message."""
    if not error:
        return None
    code = re.search(r"HTTP (\d{3})", error)
    if "Cloudflare" in error:
        return lang["cloudflare"] + (f", HTTP {code.group(1)}" if code else "")
    if code:
        return f"HTTP {code.group(1)}" + (lang["robots_too"] if "robots.txt" in error else "")
    return None


def ip_of(host: str) -> str | None:
    try:
        return str(socket.getaddrinfo(host, 443, socket.AF_INET)[0][4][0])
    except (OSError, IndexError):
        return None


def node_values(node: str, fetch: Fetch = fetch_json, resolve: Callable[[str], str | None] | None = None) -> dict[str, Any]:
    node = node.rstrip("/")
    s = fetch(f"{node}/settings")
    region = fetch(f"{node}/region")
    ua = s.get("effective_user_agent") or ""
    info: dict[str, Any] = s.get("node") or {}
    contact = " · ".join(x for x in (s.get("email"), s.get("phone")) if x)
    return {
        "node_url": node,
        "node_id": info.get("id"),
        "municipality": region.get("name"),
        "owner": s.get("organisation") or s.get("name"),
        "owner_name": s.get("name"), "owner_organisation": s.get("organisation"),
        "owner_email": s.get("email"), "owner_phone": s.get("phone"),
        "user_agent": ua,
        "crawler_name": ua.split(" ")[0].split("/")[0] or None,
        "contact_page": s.get("contact_page") or f"{node}/contact",
        "signature": "\n".join(x for x in (s.get("name"), s.get("organisation"), contact, node) if x) or None,
        "server_ip": (resolve or ip_of)(urllib.parse.urlsplit(node).hostname or ""),
        "delay": DELAY_S,
    }


def find_site(sites: list[dict[str, Any]], wanted: str) -> dict[str, Any] | None:
    host = host_of(wanted)
    for s in sites:
        aliases: list[Any] = s.get("aliases") or []
        names = [s.get("host") or "", s.get("url") or ""] + [a for a in aliases if isinstance(a, str)]
        if host in {host_of(n) for n in names if n}:
            return s
    return None


def site_values(s: dict[str, Any], node: str, lang: dict[str, Any]) -> dict[str, Any]:
    name = s.get("name") or host_of(s.get("url") or s.get("host") or "")
    error = s.get("error")
    code = re.search(r"HTTP \d{3}", error or "")
    return {
        "site_name": name,
        "site_url": s.get("url"),
        "recipient": str(lang["recipient"]).format(name=name),
        "search_link": f"{node.rstrip('/')}/?q={urllib.parse.quote(name)}",
        "has_news": bool(set(s.get("types") or []) & NEWS_TYPES),
        "last_crawl": local_date(s.get("last_crawl"), lang),
        "error": error,
        "observed": observed_of(error, lang),
        # refused on the pages but not on robots.txt: that file was read and forbids nothing
        "robots_readable": bool(code) and "robots.txt" not in (error or ""),
    }


def sites_of(node: str, node_id: str, fetch: Fetch = fetch_json) -> list[dict[str, Any]]:
    sites: list[dict[str, Any]] = fetch(f"{node.rstrip('/')}/regions/{urllib.parse.quote(node_id)}/sites")["sites"]
    return sites


# ---------------------------------------------------------------- the template

def parse_template(text: str) -> tuple[dict[str, str], str]:
    """The front matter (subject: ...) and the body."""
    meta: dict[str, str] = {}
    if text.startswith("---\n"):
        head, _, text = text[4:].partition("\n---\n")
        for line in head.splitlines():
            key, _, value = line.partition(":")
            if key.strip():
                meta[key.strip()] = value.strip()
    return meta, text


def truthy(v: Any) -> bool:
    return v not in (None, False) and str(v).strip().lower() not in NO


def fill(text: str, values: dict[str, Any], missing: set[str]) -> str:
    """{% if key %}...{% endif %} kept when the value is set, {{ key }} replaced by it; a missing
    value becomes [key] and is added to missing."""
    text = re.sub(r"\{% if (\w+) %\}(.*?)\{% endif %\}",
                  lambda m: m.group(2) if truthy(values.get(m.group(1))) else "", text, flags=re.S)

    def value(m: re.Match[str]) -> str:
        v = values.get(m.group(1))
        if v is None or v == "":
            missing.add(m.group(1))
            return f"[{m.group(1)}]" + m.group(2)
        v = str(v)
        return v if v.endswith(".") else v + m.group(2)  # "door Ilom B.V." and not "B.V.."
    return re.sub(r"\{\{ *(\w+) *\}\}(\.?)", value, text)


def render(name: str, values: dict[str, Any], code: str = DEFAULT_LANG) -> tuple[str, str, set[str]]:
    """Subject, body (Markdown) and the values that were missing."""
    meta, body = parse_template((TEMPLATES / code / f"{name}.md").read_text(encoding="utf-8"))
    missing: set[str] = set()
    return fill(meta.get("subject", ""), values, missing), fill(body, values, missing).strip() + "\n", missing


# ---------------------------------------------------------------- Markdown to mail

INLINE = re.compile(r"`([^`]+)`|\[([^\]]+)\]\(([^)]*)\)|\*\*(.+?)\*\*|(https?://[^\s<]*[^\s<.,;:!?)])")


def blocks(md: str) -> list[list[str]]:
    out: list[list[str]] = []
    for chunk in re.split(r"\n\s*\n", md.strip("\n")):
        lines = chunk.split("\n")
        if lines and lines[0].strip():
            out.append(lines)
    return out


def kind(lines: list[str]) -> str:
    first = lines[0]
    if all(line.startswith("    ") or not line.strip() for line in lines):
        return "code"
    if first.strip() == "---":
        return "hr"
    if first.startswith("|"):
        return "table"
    if first.startswith("- "):
        return "ul"
    if re.match(r"\d+\. ", first):
        return "ol"
    return "p"


def items(lines: list[str], marker: str) -> list[str]:
    out: list[str] = []
    for line in lines:
        if re.match(marker, line):
            out.append(re.sub(marker, "", line, count=1))
        elif out:
            out[-1] += " " + line.strip()
    return out


def cells(lines: list[str]) -> list[list[str]]:
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    return [r for r in rows if any(c for c in r) and not all(set(c) <= set("-: ") for c in r)]


def text_inline(s: str) -> str:
    def one(m: re.Match[str]) -> str:
        code, label, url, bold, bare = m.groups()
        if code is not None:
            return code
        if label is not None:
            return label if not url or url == label else f"{label} ({url})"
        return bold if bold is not None else bare
    return INLINE.sub(one, s)


def to_text(md: str) -> str:
    out: list[str] = []
    for lines in blocks(md):
        k = kind(lines)
        if k == "code":
            out.append("\n".join(lines))
        elif k == "hr":
            out.append("-" * 40)
        elif k == "table":
            out.append("\n".join(f"{text_inline(r[0])}: {text_inline(' '.join(r[1:]))}" for r in cells(lines)))
        else:
            out.append("\n".join(text_inline(line) for line in lines))
    return "\n\n".join(out) + "\n"


def html_inline(s: str) -> str:
    def one(m: re.Match[str]) -> str:
        code, label, url, bold, bare = m.groups()
        if code is not None:
            return f"<code>{code}</code>"
        if label is not None:
            return f'<a href="{url}">{label}</a>' if url else label
        if bold is not None:
            return f"<strong>{bold}</strong>"
        return f'<a href="{bare}">{bare}</a>'
    return INLINE.sub(one, html.escape(s, quote=False))


def to_html(md: str, code: str = DEFAULT_LANG) -> str:
    out: list[str] = []
    for lines in blocks(md):
        k = kind(lines)
        if k == "code":
            indent = min(len(line) - len(line.lstrip()) for line in lines if line.strip())
            code = html.escape("\n".join(line[indent:] for line in lines), quote=False)
            out.append(f'<pre style="margin-left:1.5em">{code}</pre>')
        elif k == "hr":
            out.append("<hr>")
        elif k == "table":
            rows = "".join(f'<tr><td style="padding-right:1em;vertical-align:top">{html_inline(r[0])}</td>'
                           f"<td>{html_inline(' '.join(r[1:]))}</td></tr>" for r in cells(lines))
            out.append(f"<table>{rows}</table>")
        elif k in ("ul", "ol"):
            marker = r"- " if k == "ul" else r"\d+\. "
            out.append(f"<{k}>" + "".join(f"<li>{html_inline(i)}</li>" for i in items(lines, marker)) + f"</{k}>")
        else:
            style = ' style="margin-left:1.5em"' if lines[0].startswith("  ") else ""
            out.append(f"<p{style}>" + "<br>\n".join(html_inline(line.strip()) for line in lines) + "</p>")
    body = "\n".join(out)
    return f'<!DOCTYPE html>\n<html lang="{code}"><body style="font-family:sans-serif;line-height:1.5">\n{body}\n</body></html>\n'


def eml(subject: str, md: str, to: str | None, sender: tuple[str | None, str | None],
        code: str = DEFAULT_LANG) -> bytes:
    """A draft: mail programs open it to check, change and send (X-Unsent for Outlook)."""
    msg = EmailMessage()
    msg["Subject"] = subject
    if to:
        msg["To"] = to
    name, address = sender
    if address:
        msg["From"] = formataddr((name or "", address))
    msg["X-Unsent"] = "1"
    msg.set_content(to_text(md))
    msg["Content-Language"] = code
    msg.add_alternative(to_html(md, code), subtype="html")
    return bytes(msg)


# ---------------------------------------------------------------- command line

def overrides(pairs: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in pairs:
        key, sep, value = p.partition("=")
        if not sep or not key.strip():
            raise SystemExit(f"--set wants key=value, not {p!r}")
        out[key.strip()] = value
    return out


def main(argv: list[str] | None = None, fetch: Fetch = fetch_json) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else None)
    ap.add_argument("template", help=f"list, or a template ({DEFAULT_LANG}: {', '.join(templates(DEFAULT_LANG))})")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=languages(), help=f"the mail's language (default {DEFAULT_LANG})")
    ap.add_argument("--node", required=True, help="the crawl node's address, e.g. https://vught.noord-brabant.geofed.nl")
    ap.add_argument("--site", help="the website the mail is about (its address, with or without www.)")
    ap.add_argument("--to", help="the recipient's e-mail address (in the .eml)")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="add or override a value")
    ap.add_argument("--errors", action="store_true", help="list: only websites whose last crawl failed")
    out = ap.add_mutually_exclusive_group()
    out.add_argument("--html", action="store_true", help="print HTML instead of plain text")
    out.add_argument("--eml", metavar="FILE", help="write a draft mail (.eml) instead of printing")
    out.add_argument("--values", action="store_true", help="print the values found, as JSON")
    a = ap.parse_args(argv)

    values = node_values(a.node, fetch)
    sites = sites_of(a.node, values["node_id"] or "", fetch)
    if a.template == "list":
        for s in sites:
            if a.errors and s.get("state") != "error":
                continue
            print(f"{s.get('host', '')}\t{s.get('state', '')}\t{s.get('doc_count', 0)} pagina's\t"
                  f"{','.join(s.get('types') or [])}\t{(s.get('error') or '')[:100]}")
        return 0
    lang = lang_of(a.lang)
    if a.template not in templates(a.lang):
        ap.error(f"no template {a.template!r} in {a.lang}; there are: {', '.join(templates(a.lang))}")
    if a.site:
        s = find_site(sites, a.site)
        if s is None:
            ap.error(f"{a.site} is not on the crawl list of {a.node} (see: list)")
        values.update(site_values(s, a.node, lang))
    values.update(overrides(a.set))
    if a.values:
        print(json.dumps(values, indent=2, ensure_ascii=False))
        return 0

    subject, md, missing = render(a.template, values, a.lang)
    if a.eml:
        Path(a.eml).write_bytes(eml(subject, md, a.to, (values.get("owner_name"), values.get("owner_email")), a.lang))
        print(f"{a.eml} written", file=sys.stderr)
    elif a.html:
        print(to_html(md, a.lang), end="")
    else:
        print(f"{lang['subject']}: {subject}\n\n{to_text(md)}", end="")
    if missing:
        print("still to fill in (with --set key=value): " + ", ".join(sorted(missing)), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
