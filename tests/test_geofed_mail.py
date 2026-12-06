"""The generator against a made-up node: no network. Run with: python -m unittest"""
import email
import io
import json
import shutil
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import geofed_mail as gm  # noqa: E402

NODE = "https://vught.noord-brabant.example"
SETTINGS = {"name": "Jan Jansen", "organisation": "Stichting Lokaal B.V.", "email": "jan@lokaal.example",
            "phone": "0612345678", "effective_user_agent": f"geofed-crawler/0.1 (+{NODE}/contact; jan@lokaal.example)",
            "contact_page": f"{NODE}/contact", "node": {"id": "vught", "role": "crawl"}}
SITES = [
    {"host": "www.kaatjejansvught.example", "url": "https://www.kaatjejansvught.example/", "name": "Kaatje Jans",
     "types": ["evenementen"], "state": "done", "doc_count": 12, "last_crawl": 1796400000.0, "error": None},
    {"host": "www.vught.example", "url": "https://www.vught.example/", "name": "", "types": ["overheid"],
     "state": "error", "doc_count": 0, "last_crawl": 1796415446.0,
     "error": "De website weigert de crawler (HTTP 403, ook op robots.txt): de beveiliging van de site blokkeert hem."},
    {"host": "bakker.example", "url": "https://bakker.example/", "name": "Bakker", "types": ["bedrijf"],
     "state": "error", "doc_count": 0, "last_crawl": 1796415446.0,
     "error": "De website weigert de crawler (HTTP 403 op de pagina's): de beveiliging van de site blokkeert hem."},
]


def fake(url: str) -> Any:
    return {f"{NODE}/settings": SETTINGS, f"{NODE}/region": {"name": "Vught"},
            f"{NODE}/regions/vught/sites": {"sites": SITES}}[url]


def run(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    gm.ip_of = lambda host: "192.0.2.10"  # no DNS in tests
    with redirect_stdout(out), redirect_stderr(err):
        code = gm.main(list(argv), fetch=fake)
    return code, out.getvalue(), err.getvalue()


class Generate(unittest.TestCase):
    def test_thanks_mail_is_filled_in_from_the_node(self) -> None:
        code, out, err = run("bedankt-website", "--node", NODE, "--site", "kaatjejansvught.example")
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.startswith("Onderwerp: Kaatje Jans is nu vindbaar in de lokale zoekmachine voor Vught\n"))
        self.assertIn("Kaatje Jans (https://www.kaatjejansvught.example/)", out)
        self.assertIn("beheerd door Stichting Lokaal B.V. en koppelt", out)
        self.assertIn(f"{NODE}/?q=Kaatje%20Jans", out)
        self.assertIn("      User-agent: geofed-crawler\n", out)
        self.assertIn('"Komende evenementen" voor Vught', out)  # an events website: news and agenda line
        self.assertIn("Jan Jansen\nStichting Lokaal B.V.\njan@lokaal.example · 0612345678\n" + NODE, out)
        self.assertNotIn("{{", out)
        self.assertNotIn("{%", out)

    def test_a_business_without_news_gets_no_news_line(self) -> None:
        _, out, _ = run("bedankt-website", "--node", NODE, "--site", "https://bakker.example/contact")
        self.assertNotIn("Laatste nieuws", out)

    def test_blocked_mail_says_what_the_crawler_got(self) -> None:
        code, out, _ = run("gemeente-geblokkeerd", "--node", NODE, "--site", "vught.example")
        self.assertEqual(code, 0)
        self.assertIn("kreeg onze crawler een weigering terug (HTTP 403, ook voor robots.txt)", out)
        self.assertNotIn("In robots.txt staat namelijk geen verbod", out)  # robots.txt was refused too
        self.assertIn("Afkomstig van IP-adres: 192.0.2.10", out)
        self.assertIn("beheerd door Stichting Lokaal B.V. Provincie", out)  # no "B.V.."
        _, out, _ = run("gemeente-geblokkeerd", "--node", NODE, "--site", "bakker.example")
        self.assertIn("(HTTP 403). Wij vermoeden", out)
        self.assertIn("In robots.txt staat namelijk geen verbod", out)  # only the pages were refused

    def test_missing_values_stay_visible_and_set_overrides(self) -> None:
        code, out, err = run("gemeente-geblokkeerd", "--node", NODE, "--site", "vught.example", "--set", "server_ip=",
                             "--set", "municipality=Gemeente Vught")
        self.assertEqual(code, 2)
        self.assertIn("Afkomstig van IP-adres: [server_ip]", out)
        self.assertIn("server_ip", err)
        self.assertIn("website gemeente Gemeente Vught", out)

    def test_draft_eml_has_text_and_html(self) -> None:
        with TemporaryDirectory() as d:
            path = Path(d) / "m.eml"
            code, _, _ = run("gemeente-geblokkeerd", "--node", NODE, "--site", "vught.example",
                             "--to", "info@vught.example", "--eml", str(path))
            msg: Message = email.message_from_bytes(path.read_bytes())
        self.assertEqual(code, 0)
        self.assertEqual((msg["To"], msg["X-Unsent"]), ("info@vught.example", "1"))
        self.assertIn("jan@lokaal.example", msg["From"])
        parts = {p.get_content_type(): payload.decode() for p in msg.walk()
                 if not p.is_multipart() and isinstance(payload := p.get_payload(decode=True), bytes)}
        self.assertIn("HTTP 403", parts["text/plain"])
        page = parts["text/html"]
        self.assertIn('<a href="https://www.vught.example/">https://www.vught.example/</a>?', page)  # "?" not in the link
        self.assertIn("<strong>Wat we zien</strong>", page)
        self.assertIn("<td>192.0.2.10", page.replace("<code>", ""))
        self.assertIn("<pre", page)
        self.assertIn('<html lang="nl">', page)  # not overwritten by the code block before it

    def test_list_and_unknown_site(self) -> None:
        _, out, _ = run("list", "--node", NODE, "--errors")
        self.assertEqual([line.split("\t")[0] for line in out.splitlines()], ["www.vught.example", "bakker.example"])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run("bedankt-website", "--node", NODE, "--site", "elders.example")



class Languages(unittest.TestCase):
    def test_every_language_has_all_the_words_of_nl(self) -> None:
        nl = gm.lang_of("nl")
        for code in gm.languages():
            words = gm.lang_of(code)
            self.assertEqual(set(words), set(nl), code)
            self.assertEqual(len(words["months"]), 12, code)
            self.assertTrue(gm.templates(code), code)

    def test_a_second_language_is_a_folder(self) -> None:
        real = gm.TEMPLATES
        with TemporaryDirectory() as d:
            gm.TEMPLATES = Path(d)
            try:
                shutil.copytree(real / "nl", Path(d) / "nl")
                (Path(d) / "en").mkdir()
                (Path(d) / "en" / "lang.json").write_text(json.dumps({
                    **gm.lang_of("nl"), "name": "English", "subject": "Subject", "recipient": "{name} webmaster",
                    "months": ["January", "February", "March", "April", "May", "June", "July", "August",
                               "September", "October", "November", "December"],
                    "date": "{month} {day}, {year}", "robots_too": ", robots.txt too"}))
                (Path(d) / "en" / "blocked.md").write_text(
                    "---\nsubject: {{ site_url }} blocks us\n---\nDear {{ recipient }}, on {{ last_crawl }}: {{ observed }}.\n")
                code, out, _ = run("blocked", "--lang", "en", "--node", NODE, "--site", "bakker.example")
                self.assertEqual(code, 0)
                self.assertEqual(out, "Subject: https://bakker.example/ blocks us\n\n"
                                      "Dear Bakker webmaster, on December 4, 2026: HTTP 403.\n")
                _, out, _ = run("blocked", "--lang", "en", "--node", NODE, "--site", "vught.example", "--html")
                self.assertIn('<html lang="en">', out)
                self.assertIn("HTTP 403, robots.txt too", out)
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    run("bedankt-website", "--lang", "en", "--node", NODE, "--site", "bakker.example")
            finally:
                gm.TEMPLATES = real


if __name__ == "__main__":
    unittest.main()
