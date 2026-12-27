# JoystickBench · Fünf Netze am Amiga

Vier Joysticks, eine Tastatur und 250 Partien Dyna Blaster. Jedes der fünf
kleinen Netze hat 336 Parameter. Ein gemeinsamer Planer schlägt Spielzüge
vor. Welcher Zug ausgeführt wird, entscheidet das jeweilige Netz.

**[Dashboard herunterladen](https://github.com/Marc-Kamradt/JoystickBench/archive/refs/heads/main.zip) · [Messdaten ansehen](../site/games.csv) · [Zur englischen Projektseite](../README.md)**

[![250 Partien mit 155 Siegen und 95 Unentschieden. Die fünf Netze sind nach ihren Lehrmodellen benannt.](../site/screens/cover.png)](../site/screens/overview.png)

## Was passierte in Partie 219?

Entpacke das ZIP, öffne `site/index.html` im Browser und suche nach „Partie
219 ansehen“. Das Dashboard läuft lokal. Die Messdaten, alle 20 Diagramme
und die Ergebnisansichten brauchen keine zusätzliche Software.

Schwarz sendete in dieser Partie **1.049 Feuerbefehle**. Das Spiel endete
unentschieden. Bei der Bilderkennung änderten sich die gemessenen Positionen
236 Sekunden lang nicht. In Partie 78 waren es 234 Sekunden. Dort
sendeten alle fünf Spieler zusammen nur 48 Feuerbefehle.

Woran lag das? Die Daten lassen offen, ob eine Figur festsaß, ob ihre
Position falsch erkannt wurde oder ob die Steuerung immer wieder dieselbe
Aktion wählte. Im [Vergleich der beiden Partien](field-notes.md) kannst du
die Zahlen mit wenigen Zeilen Python nachrechnen.

## Wer lernte von wem?

Fünf lokale Sprachmodelle bekamen dieselben 480 Entscheidungssituationen.
Jeweils 384 Antworten dienten als Trainingsbeispiele für ein kleines Netz,
96 blieben für die Prüfung reserviert. Die Netze sammelten anschließend in
5.000 Trainingspartien Erfahrung durch Reinforcement Learning.

Im Turnier wählten die kleinen Netze ihre Züge 15-mal je Sekunde emulierter
Spielzeit. Jedes Netz spielte 50-mal auf jedem Startplatz. Am häufigsten
gewann das Netz, das von Qwen 3.8 27B gelernt hatte. Es holte 43 Siege.
Alle 95 Remis bleiben in der Wertung. Die Ergebnisse gelten für diese
Controller und den gemeinsamen Planer.

## Lohnt sich zehnmal so viel Training?

[![Trainingsdauer und der Vergleich unter 25 gleichen Startbedingungen](../site/screens/training-study.png)](../site/README.md#matched-transfer-follow-up)

Beim Schüler von Llama 3.1 8B stieg die Siegquote in der Übungsarena von
12,22 auf 38,62 Prozent. Dafür werteten wir je Trainingsstand 5.000
Testpartien über fünf Trainingsläufe aus.

Auf dem emulierten Amiga verglichen wir anschließend einen ausgewählten
Lauf unter 25 identischen Startbedingungen je Trainingsstand. Vorher
vier Siege, nachher wieder vier. Nur ein Sieg gelang beiden Versionen
unter derselben Bedingung. Die Stichprobe ist zu klein, um gleich gute
Spielstärke zu belegen.

## Was kannst du selbst ausprobieren?

- [Die CPU-Demo starten](../README.md#try-it-offline) und fünf Netze mit programmierten Lehrern in der numerischen Arena trainieren.
- [Die Messungen prüfen](../site/README.md) und die 250 Zeilen der Ergebnistabelle nachrechnen.
- [Eine Beobachtung melden](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=result.yml) oder [einen Vergleich vorschlagen](https://github.com/Marc-Kamradt/JoystickBench/issues/new?template=experiment.yml). Beiträge auf Deutsch oder Englisch sind willkommen.

Das öffentliche Paket enthält den Trainingscode und die Auswertung.
Der private Emulatoranschluss, Spieldateien, Aufnahmen und trainierte
Gewichte bleiben separat. Die verwendete Spielkopie hat einen veränderten
Startablauf. Ob sie sich im Spiel genau wie die Verkaufsversion verhält,
ist ungeklärt.
