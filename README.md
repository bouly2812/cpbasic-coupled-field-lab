# CPBasic – Laborbuch: Reiz, Speicher und Nachklang

Ein kompakter Prüfstand für gekoppelte Zustandsfelder, lokale Speicherwirkung (`SPEICHER`) und gedämpfte Signalausbreitung auf Basis des `CPBasic`-Interpreters.

![Übersicht: Gekoppelte CPBasic-Zellen, Reiz, Speicher und Nachklang](same-10-dimensional-hypercube-image-with-10-colore.jpg)

## Worum geht es?
Dynamische Prozesse reagieren selten gedächtnislos. Ein Impuls trifft auf bestehende Grundzustände, hinterlässt eine Spur, wird gedämpft, rückgekoppelt oder über gewichtete Verbindungen an Nachbarzellen weitergereicht.

`CPBasic` bildet diese Wechselwirkungen in 16-Element-Zellen ab und macht Prinzipien wie **Ausgleich**, **Pfadbevorzugung** und **Nachklang** reproduzierbar messbar – nicht als abgeschlossenes Naturgesetz, sondern als offene Werkbank für kontrollierte Experimente.

## Aufbau des Pakets
- [src/interpreter.py](src/interpreter.py) – Der deterministische `CPBasic`-Interpreter für `.cpb`-Abläufe und `.json`-Schwellenfenster.
- [limen_hysteresis_window.json](limen_hysteresis_window.json) – Schwellen- und Hysterese-Konfiguration für die Dämpfungs- und Kohärenzlogik.
- [LABORBUCH.md](LABORBUCH.md) – Grundlagen, Sprachübersicht (`KERN`, `RESO`, `SPEICHER`, `SIPHON`, `EVOLVE`, `COHERE`) und Einordnung der Grenzen.
- [demo_laborbuch.py](demo_laborbuch.py) – Kompaktes Referenz-Skript, das die drei Kernphänomene direkt hintereinander ausführt und gegenüberstellt.
- [Plaintext.md](Plaintext.md) – Ergänzende Textnotizen zum Paket.

## Schnellstart
Im Hauptverzeichnis des Repositories ausführen:

```bash
python demo_laborbuch.py
