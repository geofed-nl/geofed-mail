---
onderwerp: {{ site_name }} is nu vindbaar in de lokale zoekmachine voor {{ municipality }}
---
Beste {{ recipient }},

Omdat uw website, [{{ site_name }}]({{ site_url }}), zoekmachines toelaat, hebben wij hem opgenomen in [geofed](https://geofed.nl) en wel specifiek in de lokaal beheerde node voor [{{ municipality }}]({{ node_url }}). Dank u wel daarvoor!

Hieronder leggen we kort uit wat geofed is, waarom we uw website indexeren en wat dat voor u betekent.

**Waarom een lokale zoekmachine?**

Wie zoekt naar een vereniging, een winkel, een evenement of nieuws uit de eigen buurt, krijgt bij de grote zoekmachines vaak eerst advertenties en landelijke websites te zien. Lokale websites raken daartussen snel uit beeld. Een node van geofed zoekt alleen in websites uit en over de eigen regio, zodat wat er in {{ municipality }} te vinden en te beleven is ook gevonden wordt.

**Hoe werkt geofed?**

geofed is geen centrale zoekmachine van één bedrijf, maar een netwerk (een federatie) van nodes. Zo kan iedereen een eigen node opstarten die de websites uit bijvoorbeeld de eigen gemeente indexeert. Die van {{ municipality }} wordt beheerd door {{ owner }} en koppelt naar nodes voor overkoepelende regio's, bijvoorbeeld uw provincie en daarboven heel Nederland. Regionodes bewaren zelf niets: wie bijvoorbeeld op een provincienode zoekt, krijgt antwoord van alle gemeentelijke nodes in die provincie. Er is dus geen centrale verzameling van alle gegevens en niemand is eigenaar van het geheel. De software is open source. Bezoekers worden niet gevolgd, we bewaren geen IP-adressen en er zijn geen advertenties.

**Wat doen we met uw website?**

Onze crawler stelt zich voor als `{{ user_agent }}`. Hij houdt zich aan uw robots.txt, vraagt steeds één pagina tegelijk op en volgt geen links naar andere websites. We kijken gemiddeld eens per twee tot vier weken of er iets veranderd is. Nieuws en aankomende evenementen bekijken we vaker, zodat ze op tijd vindbaar zijn. In de zoekresultaten tonen we de titel en een kort stukje tekst van gevonden pagina's, met een link naar uw website: bezoekers komen dus bij u terecht.

**Wat kunt u doen?**

- Kijken hoe uw website erin staat: {{ search_link }}
- Laten weten of de locatie, het soort website of de naam niet klopt. Dan passen we dat aan.
{% if has_news %}- Uw nieuws en agenda verschijnen ook bij "Laatste nieuws" en "Komende evenementen" voor {{ municipality }}.
{% endif %}- Liever niet opgenomen worden? Zet dan in uw robots.txt:

      User-agent: {{ crawler_name }}
      Disallow: /

  Of stuur ons een berichtje, dan halen we uw website uit de lijst.

Meer over deze node en de crawler leest u op {{ contact_page }}.

Nogmaals bedankt dat u uw website openstelt. Daarmee helpt u inwoners van {{ municipality }} sneller informatie te vinden.

Met vriendelijke groet,

{{ signature }}
