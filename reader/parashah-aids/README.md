# Wochenabschnitt · Lernhilfen pro Parascha

Welche Reiter diese Seite zeigt, steht in `config.json`. Derselbe Code läuft im Repo **Shiurim** und im Repo **Zohar**:

| Repo | Reiter | Quelle und Lizenz |
|---|---|---|
| Shiurim | Chumash · Rashi – ganzer Wochenabschnitt Vers für Vers, Raschi aufklappbar | Sefaria · Hebräisch „Miqra according to the Masorah“ (CC-BY-SA) · Englisch und Raschi HE/EN „Metsudah Publications 2009“ (CC-BY) |
| Shiurim | Mefarshim – ausgewählte Stellen zu jeder Parascha | Sefaria-Export mit Versions- und Lizenznachweis pro Auszug. |
| Shiurim | Hirsch – deutsche Toraübersetzung und Kommentar | 5.846 Verse und 3.468 Kommentarabschnitte. Der Kommentar lässt sich am Vers aufklappen. |
| Shiurim | Ben Ish Chai – hebräisch-englische Leseausgabe | Vier gelieferte Bände, 154 Abschnitte und 2.967 zweisprachige Segmente. |
| Shiurim | Likkutei Sichos – Links zu „Selections from Likkutei Sichos“ (Englisch neben Hebräisch/Jiddisch) | Chabad.org / Sichos in English · nur verlinkt (Weitergabe auf Websites nur mit Genehmigung) |
| Zohar | DailyZohar – Link zur Parascha auf DailyZohar.com und zum ganzen Zohar-Abschnitt bei Sefaria | DailyZohar erlaubt keine Weitergabe, daher nur verlinkt |
| Zohar | Likutei Moharan – eine Lektion pro Parascha, zweisprachig: die Lektion, die laut Sefarias Querverweisen am meisten Verse dieser Parascha zitiert (jede Lektion nur einmal vergeben; wo keine Lektion die Parascha zitiert, die meistzitierende ihres Buches) | Sefaria · Hebräisch gemeinfrei · Englisch Breslov Research Institute (CC-BY-NC) |

Sprachmodus wie auf der übrigen Seite: EN, עב oder beides; das Panel hat eine eigene Umschaltung, weil es die der Seite verdeckt.

## Speicherung

`data/NN-<parascha>.json` – einmal abgerufen, dauerhaft im Repo. Der Website-Build ruft keine fremde Seite auf. Jede Parascha wird beim Build **einmal** als Seite `/parashah/<parascha>/` geschrieben (funktioniert auch ohne JavaScript); die Lehrseiten aller Zyklen laden sie nur bei Bedarf nach. So verdoppeln mehrere Zyklen nichts.

Weitere Dateien: `parashot.json` (54 Abschnitte mit Versgrenzen, von Sefaria), `sichos.json` (162 Sichos-Links, nur Shiurim), `moharan-links.json` (welche Tora-Verse jede der 411 Lektionen zitiert, nur Zohar).

## Mefarshim in Shiurim

`commentaries/<torabuch>.json` speichert pro Parascha hebräische Auszüge von Ramban (Nachmanides), Abarbanel, Ibn Ezra, Or HaChaim, Rabbenu Bachya ben Asher und Sforno. Bei Ramban, Or HaChaim, Rabbenu Bachya und Sforno ergänzt der Import die englische Übersetzung, wenn der konkrete Eintrag in einer offen lizenzierten Version vorliegt. Die Stellen stammen aus dem Versbereich der Parascha. Rambams *Mishneh Torah* wird bei ausgewählten Paraschot als thematisch passende Halakha geführt.

Die öffentlichen hebräischen Einleitungen zu *Ben Ish Chai* stammen aus der von Sefaria als gemeinfrei ausgewiesenen Wikisource-Ausgabe. Wo sich zwei Paraschot ein Kapitel teilen, zeigt die Quellenzeile den gemeinsamen Kapitelbezug. Die vorhandenen zweisprachigen Essenzen im Zyklus 5787 verwenden weiterhin die dafür bereits ausgewerteten Bände.

Der Offline-Bestand übernimmt die Texte der angegebenen Versionen. Fußnoten, externe Inline-Verweise und Layout-Auszeichnungen sind für die Leseansicht reduziert. Die Quellenangabe nennt die jeweilige Ausgabe und die Lizenzbezeichnung des Anbieters.

## Leseausgaben

Hirschs deutscher Text ist unter `reader/editions/hirsch/` versweise gespeichert. Die komprimierten Kommentarabschnitte stammen aus dem neun Punkt großen Satz der gelieferten PDFs. Gedruckte Kapitel- und Versüberschriften bestimmen die Zuordnung. Zwei nach einer Lücke einsetzende Fortsetzungen erscheinen mit ihren PDF-Seiten. Die Seitennummern beziehen sich auf die gelieferten PDFs einschließlich Vorsatz. In Genesis 24:63–67, 25:1–20 und 28:10–20 fehlen der deutsche Text und der Kommentar in der gelieferten Vorlage. Die deutsche Versübersetzung stammt dort aus der von Marina Struse digitalisierten Ausgabe auf [talmud.de](https://talmud.de/torah/index.html). Der Fundort ist am Vers vermerkt.

Die TXT-Dateien der vier Bände von Ben Ish Chai liefern den Wortlaut, die Reihenfolge, die Segmentnummern und Hervorhebungen für die Leseausgabe. Kapitel ohne ausdrückliche Überschrift sind nach Anfangsvers und Segment-ID zugeordnet. Überschneidende Kennungen bleiben in ihrem jeweiligen Band erhalten. Die Startseite `/ben-ish-chai/` bietet das vollständige Inhaltsverzeichnis einschließlich Einleitung, Derashot und Chanukka. Der Wochenreiter lädt die Kapitel der jeweiligen Parascha direkt in die Seitenleiste. Die Leseseite bleibt zusätzlich erreichbar.

## Befehle

```
python reader/parashah_aids.py status
python reader/parashah_aids.py fetch                 # fehlende Paraschot
python reader/parashah_aids.py fetch vayeshev bo     # bestimmte
python reader/parashah_aids.py fetch all --refresh   # alles neu
python reader/parashah_commentaries.py               # Mefarshim in Shiurim aktualisieren
python reader/parashah_panel.py --site _site         # Build-Schritt (im Publish-Workflow)
python -m unittest discover -s reader/tests -q
```
