# Wochenabschnitt · Lernhilfen pro Parascha

Welche Reiter diese Seite zeigt, steht in `config.json`. Derselbe Code läuft im Repo **Shiurim** und im Repo **Zohar**:

| Repo | Reiter | Quelle und Lizenz |
|---|---|---|
| Shiurim | Chumash · Rashi – ganzer Wochenabschnitt Vers für Vers, Raschi aufklappbar | Sefaria · Hebräisch „Miqra according to the Masorah“ (CC-BY-SA) · Englisch und Raschi HE/EN „Metsudah Publications 2009“ (CC-BY) |
| Shiurim | Commentaries · מפרשים – Ramban, Abarbanel, Ibn Ezra, Or HaChaim, Rabbenu Bachya und Sforno vollständig, nach Kapiteln geordnet, Vers für Vers aufklappbar wie Chumash · Rashi; Auswahl einzelner Kommentatoren | Sefaria, lokal gespeichert · Ausgaben und Lizenzen siehe „Mefarshim in Shiurim“ |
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

Der Reiter „Commentaries“ zeigt die sechs Kommentare **vollständig**: pro Parascha alle Verse mit Toratext (Hebräisch/Englisch wie im Reiter Chumash · Rashi), darunter je Kommentator ein aufklappbarer Eintrag mit Anzahl der Abschnitte. Oben lässt sich „Alle“ oder ein einzelner Kommentator wählen (die Wahl bleibt im Browser gespeichert); „Open all“ öffnet nur die sichtbaren Einträge. Bei der ersten Parascha eines Buches stehen die Einleitungen der Kommentatoren voran. Die Sprache folgt der Umschaltung EN · עב · Parallel; wo es zu einem Vers keine englische Übersetzung gibt, erscheint der hebräische Text mit dem Hinweis „Hebrew only“.

Speicherung: `reader/editions/mefarshim/<buch>/<kommentator>.json.gz` (Kapitel → Vers → Abschnitte, mit Ausgaben- und Lizenzangaben). Erneuern mit `python3 reader/import_mefarshim.py` (oder nur einen Kommentator: `… import_mefarshim.py ramban`). Der Build schreibt pro Parascha eine eigene Seite `/parashah/<parascha>/mefarshim/`; das Panel lädt sie erst, wenn der Reiter geöffnet wird. Diese Seiten haben ein eigenes Größenbudget (80 MB), getrennt von der 50-MB-Grenze der übrigen Website – wie beim Hirsch-Kommentar.

| Kommentator | Hebräisch | Englisch (je Vers die erste vorhandene) |
|---|---|---|
| Ramban | Sefaria Vocalized Edition (CC0) | Chavel, Shilo 1971–76 (CC-BY) · Sefaria Community Translation (CC0) |
| Abarbanel | Warschau 1862 (gemeinfrei) | Sefaria Community Translation (CC0) – nur wenige Abschnitte übersetzt |
| Ibn Ezra | Piotrków 1907–11 bzw. „On Your Way“ (gemeinfrei) | Shachter (CC-BY, Deuteronomium) · Strickman/Silver, Menorah 1988–2004 (**CC-BY-NC**, nichtkommerzielle Nutzung) · Sefaria Community Translation (CC0) |
| Or HaChaim | Sefaria Vocalized Edition (CC0) | Munk (CC-BY) · Sefaria Community Translation (CC0) |
| Rabbenu Bachya | Sefaria Vocalized Edition (CC0) | Munk 1998 (CC-BY) · Sefaria Community Translation (CC0) |
| Sforno | Sefaria Vocalized Edition (CC0) | Munk, HaChut Hameshulash (CC-BY) · Sefaria Community Translation (CC0) · Wikisource (CC-BY-SA) |

Die einzige vollständige englische Übersetzung des Ibn Ezra auf Sefaria (Strickman/Silver) steht unter CC-BY-NC; sie ist eingebunden, weil Shiurim eine freie, nichtkommerzielle Lernseite ist. Soll sie entfallen, genügt es, `STRICKMAN` in `import_mefarshim.py` aus der Liste der Ibn-Ezra-Ausgaben zu nehmen und den Import zu wiederholen.

`commentaries/<torabuch>.json` enthält weiterhin die frühere Auswahl je Parascha. Daraus erscheinen unter „Further readings“ die Einleitungen des *Ben Ish Chai* und die passenden Halachot aus Rambams *Mishneh Torah*.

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
python reader/import_mefarshim.py                    # vollständige Mefarshim neu laden
python reader/parashah_commentaries.py               # Auswahl (Ben Ish Chai, Rambam) aktualisieren
python reader/parashah_panel.py --site _site         # Build-Schritt (im Publish-Workflow)
python -m unittest discover -s reader/tests -q
```
