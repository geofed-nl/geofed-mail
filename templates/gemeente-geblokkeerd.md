---
onderwerp: Verzoek: website gemeente {{ municipality }} toegankelijk maken voor de lokale zoekmachine geofed
---
Geachte heer/mevrouw,

Wij beheren in {{ municipality }} een node van [geofed](https://geofed.nl), een open source zoekmachine voor lokale informatie. Daarin zoeken inwoners en bezoekers in websites uit en over de gemeente: van verenigingen, ondernemers, scholen en evenementen. De website van de gemeente hoort daar natuurlijk bij. Op dit moment weigert {{ site_url }} onze crawler echter. Wij vragen u vriendelijk of u hem wilt toelaten.

**Wat we zien**

Bij ons laatste bezoek, op {{ last_crawl }}, kreeg onze crawler een weigering terug ({{ observed }}). Wij vermoeden dat dit geen bewuste keuze is, maar dat een beveiliging of firewall alle onbekende bezoekers weert die geen gewone browser zijn.{% if robots_readable %} In robots.txt staat namelijk geen verbod voor onze crawler.{% endif %} Daardoor is de informatie van de gemeente nu niet te vinden in de zoekresultaten voor {{ municipality }}.

**Waarom dit van belang is**

De gemeente publiceert veel informatie die inwoners juist lokaal zoeken: afvalinformatie, vergunningen, evenementen, nieuws, wegwerkzaamheden en openingstijden. Een lokale zoekmachine toont die informatie naast die van verenigingen en ondernemers uit de gemeente. In de resultaten staan alleen de titel en een kort stukje tekst, met een link naar uw website. Bezoekers komen dus altijd bij de gemeente zelf terecht. Dat sluit aan bij het doel om overheidsinformatie zo vindbaar en toegankelijk mogelijk te maken.

**Wat is geofed?**

geofed is geen commerciële zoekmachine, maar een netwerk van kleine zoekmachines dat de kaart van Nederland volgt. Elke gemeente kan een eigen node hebben; die van {{ municipality }} wordt beheerd door {{ owner }}. Provincie- en landelijke nodes bewaren zelf niets: zij vragen bij elke zoekopdracht de gemeenten eronder om antwoord. Er is geen centrale opslag en er zijn geen advertenties. Van bezoekers bewaren we niets, ook geen IP-adressen. De software is openbaar en vrij te gebruiken (EUPL).

**Hoe de crawler zich gedraagt**

- Hij stelt zich duidelijk voor met naam en contactadres (zie de bijlage).
- Hij houdt zich aan robots.txt, ook aan Crawl-delay.
- Hij vraagt één pagina tegelijk op, met minstens {{ delay }} seconde tussen twee aanvragen.
- Hij leest alleen openbare pagina's, logt nergens in en vult geen formulieren in.
- Hij komt gemiddeld eens per twee tot vier weken langs en kijkt dan alleen of er iets is veranderd. Nieuws en evenementen bekijkt hij vaker.

**Ons verzoek**

Wilt u onze crawler toelaten op {{ site_url }}? De technische gegevens daarvoor staan hieronder. Wilt u liever dat we minder vaak langskomen of alleen een deel van de website lezen? Dan kunt u dat aangeven in robots.txt, of laat het ons weten, dan stellen we het voor u in. En besluit de gemeente dat de website niet in geofed hoort, dan respecteren we dat natuurlijk. Een kort bericht is dan voldoende.

Meer over deze node en de crawler leest u op {{ contact_page }}. Heeft u vragen, dan bel of mail ik graag.

Met vriendelijke groet,

{{ signature }}

---

**Bijlage: technische gegevens voor de websitebeheerder**

| | |
|---|---|
| User-Agent | `{{ user_agent }}` |
| Naam voor robots.txt | `{{ crawler_name }}` |
| Afkomstig van IP-adres | `{{ server_ip }}` |
| Tempo | één aanvraag tegelijk, minstens {{ delay }} s ertussen; Crawl-delay wordt gevolgd |
| Wat we zagen | {{ last_crawl }}: {{ observed }} |

Toelaten kan op een van deze manieren:

1. **In de firewall of botbescherming** (bijvoorbeeld Cloudflare, Akamai of de WAF van de leverancier): een uitzondering voor de User-Agent hierboven, het liefst samen met het IP-adres. Een User-Agent alleen is makkelijk na te bootsen.
2. **In robots.txt** bepaalt u wat de crawler mag lezen. Een voorbeeld dat alles toestaat behalve een map, met een rustiger tempo:

       User-agent: {{ crawler_name }}
       Disallow: /zoeken/
       Crawl-delay: 5

Na de aanpassing zien wij in onze node vanzelf of de crawler weer pagina's ontvangt. We laten het u weten als er nog iets niet lukt.
