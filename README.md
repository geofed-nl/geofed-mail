# geofed-mail

Mail templates for the operator of a [geofed](https://github.com/geofed-nl/geofed) crawl node, and a script that fills them in with what the node knows. Dutch for now; other languages are a folder each (see [Languages](#languages)).

| Template (`nl`) | For |
|---|---|
| `bedankt-website` | a website that lets the crawler in: thanks, what geofed is and does with the site, how to check, correct or opt out |
| `gemeente-geblokkeerd` | a municipality whose website refuses the crawler (a 403 or a bot check such as Cloudflare): why it matters, how the crawler behaves, and an appendix for their web supplier on how to let it in |

## Use

Python 3.10 or newer, nothing to install.

```bash
# the websites on your node's crawl list, or only those whose last crawl failed
python geofed_mail.py list --node https://vught.noord-brabant.geofed.nl --errors

# a mail on screen (subject and plain text)
python geofed_mail.py bedankt-website --node https://vught.noord-brabant.geofed.nl --site kaatjejansvught.nl

# a draft to open in your mail program, check and send (text and HTML)
python geofed_mail.py gemeente-geblokkeerd --node https://vught.noord-brabant.geofed.nl --site vught.nl \
    --to info@vught.nl --eml vught.eml
```

`--lang en` picks another language (default `nl`). `--site` takes the website's address with or without `www.`, `https://` or a path. It must be on the node's crawl list.

The script reads only the node's public pages:

- **`/settings`:** your contact details, which are the signature, and the crawler's User-Agent.
- **`/region`:** the municipality's name.
- **`/regions/<id>/sites`:** the website's name, type, last crawl and why it failed.

It sends nothing. The `.eml` is a draft (`X-Unsent: 1`): Outlook opens it ready to send, and Thunderbird with *Edit as new*.

## Values

`--values` prints what was found. `--set key=value` adds or overrides one, e.g. `--set recipient="mevrouw De Vries"` or `--set municipality="Sint-Michielsgestel"`. A value that is still missing shows as `[key]` in the mail and is named on stderr (exit code 2), so you never send a mail with a gap by accident.

| Value | From |
|---|---|
| `municipality`, `node_url`, `contact_page` | the node |
| `owner`, `signature` | your contact details on **Instellingen** (organisation, else name) |
| `user_agent`, `crawler_name` | the crawler's User-Agent and its first word, the name for robots.txt |
| `server_ip` | the node's address in DNS. **Check it**: the crawler's outgoing address can differ, e.g. behind NAT. |
| `delay` | `1`, the crawler's default seconds between two requests to a website |
| `site_name`, `site_url`, `recipient` | the website (`recipient`: "beheerder van <name>") |
| `search_link` | a search for the website's name on your node |
| `has_news` | the website's type is one whose news and agenda the crawler follows |
| `last_crawl`, `observed`, `robots_readable` | the last crawl and what the site answered (e.g. `HTTP 403, ook voor robots.txt`) |

## Templates

Markdown files in `templates/<lang>/`, with the subject in front matter:

```
---
subject: {{ site_name }} is nu vindbaar in de lokale zoekmachine voor {{ municipality }}
---
Beste {{ recipient }},
...
{% if has_news %}a line only when has_news is set{% endif %}
```

Use `**bold**`, `[text](url)`, `` `code` ``, lists, tables, `---` and indented blocks, which become `<pre>` in the HTML version. A new `.md` file there is a new template right away.

Never work around a block yourself: the crawler only visits again once the website allows it.

## Languages

Each language is a folder: `templates/nl/`, `templates/en/`, and so on. It holds the templates in that language, which may have their own names, and a `lang.json` with the words the script puts in a mail itself:

| Key | Example (`nl`) |
|---|---|
| `name` | `Nederlands` |
| `subject` | `Onderwerp`, the label before the subject on screen |
| `recipient` | `beheerder van {name}`, the default salutation |
| `months`, `date` | the 12 month names and `{day} {month} {year}`, for `last_crawl` |
| `cloudflare`, `robots_too` | how `observed` says what the website answered |

To add a language, copy `templates/nl/` to `templates/<code>/` and translate it. The tests check that every `lang.json` has the same keys as the Dutch one. Keep the same `{{ values }}`, since they are filled in the same way in every language.

## Tests

```bash
python -m unittest
```

## License

[EUPL-1.2](LICENSE), like geofed.
