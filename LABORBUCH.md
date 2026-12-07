# Kleines Laborbuch: Reiz, Speicher und Nachklang in CPBasic

## 1. Einstieg: Warum dieses Modell?
Viele klassische Simulationen betrachten Systeme als starre Abfolge isolierter Rechenschritte: Ein Wert geht hinein, eine Formel läuft durch, ein Ergebnis kommt heraus. Dynamische Prozesse – ob in physikalischen Feldern, gekoppelten Schwingungssystemen oder abstrakten Netzwerken – verhalten sich jedoch selten so gedächtnislos. Ein lokaler Impuls trifft auf bestehende Grundzustände, hinterlässt eine Spur, wird gedämpft, rückgekoppelt oder über Verbindungen an Nachbarbereiche weitergereicht.

**CPBasic** ist als überschaubarer Prüfstand für genau solche gekoppelten, nicht-linearen Wechselwirkungen entstanden. Statt sofort ein riesiges, schwer durchschaubares Gesamtsystem zu konstruieren, steht eine schlichte Frage am Anfang: *Wie verhalten sich gekoppelte Zustandsfelder, lokale Speicher und Schwellenwerte, wenn sie taktweise aufeinander wirken?*

Dieses Laborbuch versteht `CPBasic` nicht als fertiges Naturgesetz und nicht als Beweis für reale biologische oder physikalische Systeme – sondern als **Werkbank und Experimentierumgebung**, mit der sich Prinzipien wie Ausgleich, Pfadbevorzugung, Dämpfung und Nachklang sauber isolieren und vergleichen lassen.

---

## 2. Leitende Überlegungen im Aufbau
Vier Grundgedanken prägen die Struktur des Modells:

* **Zustand und Spur gehören zusammen:** Ein aktueller Momentanwert reicht nicht aus. Erst wenn ein System eine eigene Vorgeschichte (`SPEICHER`) aufbaut und wieder abbaut, entsteht echte Dynamik aus aktuellem Reiz und bestehender Prägung.
* **Kopplung steuert Reichweite und Richtung:** Wie stark Bereiche miteinander verknüpft sind, entscheidet darüber, ob ein Impuls lokal hängen bleibt, weich verflacht oder spürbar über mehrere Knoten hinweg weitergetragen wird.
* **Dämpfung und Schwellen halten das System im Gleichgewicht:** Ohne Dämpfung und Begrenzung schaukeln sich Impulse auf; ohne Rückkopplung und Nachwirkung reagiert das System zu flach und kurzatmig.
* **Vergleichbare Stellschrauben statt Bauchgefühl:** Parameter wie Kopplungsgewichte, Dämpfung, Zeitschritt (`DT`) oder externe Stöße lassen sich gezielt verändern und gegenläufig testen.

---

## 3. Sprache (`CPBasic`) und Interpreter (`src/interpreter.py`)

### Die wichtigsten Elemente in `CPBasic`
`CPBasic` verbindet eine direkt lesbare, klassische Zeilenstruktur mit spezialisierten Feld- und Steuerbefehlen:

| Element / Befehl | Rolle im Ablauf |
| :--- | :--- |
| `KERN`, `RESO`, `AUSBREITUNG` | Trennen den aktuellen Kernzustand von Resonanz- und Differenzanteilen innerhalb einer 16-Element-Zelle. |
| `SPEICHER` | Hält die über Takte aufgebaute Nachwirkung bzw. Spur eines Impulses fest und wirkt gedämpft auf `KERN` zurück. |
| `KOPPEL(16, 16)` | Definiert die interne Kopplungsmatrix einer Zelle (inklusive zentralem Hub `0` und Nebendiagonalen). |
| `FEED` | Speist eine kontinuierliche Grundanregung (z. B. Kosinus-Schwingung mit `FEED_AMP` und `FEED_FREQ`) in `KERN` ein. |
| `EVOLVE` | Entwickelt `RESO` aus `KERN` über die Kopplungsmatrix und den Zeitschritt `DT` weiter. |
| `COHERE` | Führt Kohärenz- und Dämpfungsanteile (`KAPPA`, `DAMP`) auf dem Resonanzfeld zusammen. |
| `SIPHON` | Überführt Anteile aus `RESO` mit `SIPHON_RATE` in den `SPEICHER` und entlastet dadurch das laufende Feld. |
| `IMPORT "*.json"` | Lädt definierte Schwellen- und Hysterese-Fenster (z. B. `limen_hysteresis_window.json`) in den Ablauf. |

### Was der Interpreter leistet – und wo seine Grenzen liegen
Der Interpreter (`src/interpreter.py`) liest die `.cpb`-Programme sowie eingebundene `.json`-Konfigurationen ein, verwaltet die Vektoren und Matrizen und führt jeden Takt deterministisch aus.

* **Stärke:** Jede Veränderung ist exakt reproduzierbar. Ein einzelner Takt lässt sich isolieren, mit einem externen Stoß (`KERN(0) = KERN(0) + ...`) versehen und anschließend über Python-Steuerskripte mit anderen Zellen koppeln.
* **Grenze:** Werden viele Takte und mehrere Zellen jeweils über einzelne Subprozess-Aufrufe von `interpreter.py` gekoppelt, steigt der Rechen- und Zeitaufwand spürbar an. Für kompakte Testläufe (14–48 Takte, 2–5 Zellen) funktioniert dieser Aufbau zuverlässig; für große Netze wäre eine direkte Mehrzellen-Ausführung im Kern selbst der nächste logische Schritt.

---

## 4. Drei klare „Aha“-Momente aus den Tests
Statt einer unübersichtlichen Sammlung von Einzelversuchen genügen drei gezielte Testläufe, um das Verhalten des Systems greifbar zu machen:

1. **Lokaler Schock & Speicheraufbau (`2 Zellen`):** Ein Impuls auf einer Zelle zeigt, wie eine Brücke Energie an den Nachbarn abgibt, während `SPEICHER` den ursprünglichen Reizort als bleibende Spur festhält.
2. **Symmetrie vs. Pfadbevorzugung (`3 Zellen`):** Identische Kopplungsgewichte halten Nachbarn exakt synchron; ungleiche Gewichte lenken den Impuls gezielt auf den stärker gekoppelten Pfad.
3. **Schnappschuss vs. Nachklang (`5-Zellen-Kette`):** Schwache Kopplung und kurzes Zeitfenster lassen einen Reiz direkt nach der Quelle abfallen; stärkere Kopplung und längerer Nachklang erzeugen ein weiches Gefälle bis zum Ende der Kette.

---

## 5. Fazit & offene Fragen
Die Tests zeigen, dass die Grundmechanik aus `KERN`, `RESO`, `SPEICHER` und `SIPHON` stabil trägt: Impulse laufen nicht unkontrolliert aus dem Ruder, hinterlassen aber nachvollziehbare Spuren und verteilen sich abhängig von Kopplungsstärke und Zeitfenster messbar im System.

Offen bleibt für spätere Schritte vor allem die Skalierung: Wie verhält sich ein größeres, echtes Knotengitter, wenn nicht mehr alle Kanten gleichmäßig gewichtet sind und die Kopplung nicht mehr von außen über Einzeltakt-Skripte, sondern direkt im Kern gerechnet wird?