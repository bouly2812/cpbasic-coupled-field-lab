# CPBasic – Laborbuch: Reiz, Speicher und Nachklang

Ein kompakter Prüfstand für gekoppelte Zustandsfelder, lokale Speicherwirkung (`SPEICHER`) und gedämpfte Signalausbreitung auf Basis des `CPBasic`-Interpreters.

## Worum geht es?
Dynamische Prozesse reagieren selten gedächtnislos. Ein Impuls trifft auf bestehende Grundzustände, hinterlässt eine Spur, wird gedämpft, rückgekoppelt oder über gewichtete Verbindungen an Nachbarzellen weitergereicht. 

`CPBasic` bildet diese Wechselwirkungen in 16-Element-Zellen ab und macht Prinzipien wie **Ausgleich**, **Pfadbevorzugung** und **Nachklang** reproduzierbar messbar – nicht als abgeschlossenes Naturgesetz, sondern als offene Werkbank für kontrollierte Experimente.

## Aufbau des Pakets
* `src/interpreter.py` – Der deterministische `CPBasic`-Interpreter für `.cpb`-Abläufe und `.json`-Schwellenfenster.
* `limen_hysteresis_window.json` – Schwellen- und Hysterese-Konfiguration für die Dämpfungs- und Kohärenzlogik.
* `LABORBUCH.md` – Grundlagen, Sprachübersicht (`KERN`, `RESO`, `SPEICHER`, `SIPHON`, `EVOLVE`, `COHERE`) und Einordnung der Grenzen.
* `demo_laborbuch.py` – Kompaktes Referenz-Skript, das die drei Kernphänomene direkt hintereinander ausführt und gegenüberstellt.

## Schnellstart
Im Hauptverzeichnis von `CPBasic` ausführen:

```bash
python demo_laborbuch.py

## Lizenz
Dieses Projekt steht unter der Lizenz **CC BY-NC 4.0** (siehe `LICENSE`).