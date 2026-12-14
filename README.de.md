<p align="center">
  <img src="HA_Liga_Tracker.png" alt="HA Liga Tracker" width="480">
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Default-41BDF5.svg" alt="hacs_badge"></a>
  <a href="https://github.com/charly166/ha-ligatracker/releases"><img src="https://img.shields.io/github/v/release/charly166/ha-ligatracker" alt="GitHub Release"></a>
  <a href="https://github.com/charly166/ha-ligatracker/blob/main/LICENSE"><img src="https://img.shields.io/github/license/charly166/ha-ligatracker" alt="License"></a>
</p>

# HA Liga Tracker

Fußball-Spielplan, Ergebnisse und Tabellenplätze deiner Lieblingsmannschaften in Home Assistant –
für Bundesliga, 2. Bundesliga, 3. Liga, DFB-Pokal, Champions League, Europa League, Conference
League und die Nationalmannschaft. Datenquelle ist [OpenLigaDB](https://www.openligadb.de)
(kostenlos, ohne API-Key, deutschsprachig).

## Einrichtung

Einstellungen → Geräte & Dienste → Integration hinzufügen → „HA Liga Tracker“.

1. **Mannschaften** wählen (eine oder mehrere). Alle Wettbewerbe, in denen die Mannschaft spielt
   (Liga, Pokal, Europapokal …), werden automatisch berücksichtigt.
2. **Ligen** (optional) wählen: Für jede gewählte Liga entsteht zusätzlich ein Kalender mit
   *allen* Partien dieser Liga.

Beides lässt sich später über „Konfigurieren“ ändern.

## Entitäten

Pro Mannschaft entsteht ein Gerät mit:

| Entität | Beschreibung |
|---|---|
| `calendar.<team>` | Alle Spiele der Mannschaft in allen Wettbewerben. Nach Abpfiff steht das Ergebnis im Titel (z. B. „VfB Stuttgart 1:1 Atletico Madrid“). |
| `image.<team>_vereinslogo` | Vereinslogo der Mannschaft (für Bild-Karten und eigene Dashboards). Dasselbe Logo dient als Entitätsbild der Team-Sensoren und steht als Attribut `team_logo` bereit. |
| `sensor.<team>_nachstes_spiel` | Anstoßzeit des nächsten Spiels; Attribute: Gegner, Wettbewerb, Spieltag, Heim/Auswärts. |
| `sensor.<team>_letztes_ergebnis` | Ergebnis des letzten Spiels aus Sicht der Mannschaft (eigene Tore zuerst, z. B. `2:1`); Attribut `result` = win/draw/loss. |
| `sensor.<team>_nachster_gegner`, `_nachster_wettbewerb` | Gegner und Wettbewerb des nächsten Spiels (z. B. „Borussia Mönchengladbach“, „Bundesliga“). Der Gegner-Sensor zeigt das Vereinslogo als Bild. |
| `sensor.<team>_letzter_gegner`, `_letzter_wettbewerb` | Gegner und Wettbewerb des letzten Spiels. |
| `sensor.<team>_nachstes_spiel_heim_auswarts`, `_letztes_spiel_heim_auswarts` | `Heimspiel` oder `Auswärtsspiel` für das nächste bzw. letzte Spiel. |
| `sensor.<team>_spielstatus` | `live` während eines Spiels, sonst `idle`; Attribut `score`. |
| `sensor.<team>_tabellenplatz_<wettbewerb>` | Tabellenplatz inkl. Punkte, Tore usw. (Ligen und Ligaphase der Europapokale). |

| `sensor.<team>_ubersicht` | Diagnose-Sensor mit allen Wettbewerben der Mannschaft als Attribut (Datenquelle der Karte). |

Pro gewählter Liga entsteht ein Gerät mit einem Kalender (`calendar.<liga>`) aller Partien und einem Diagnose-Sensor „Spieltage“ (`sensor.<liga>_spieltage`) mit dem letzten und nächsten Spieltag (Datenquelle der Ligakarte), einem Diagnose-Sensor „Tabelle“ (`sensor.<liga>_tabelle`, Datenquelle der Tabellenkarte; nur Ligen und Ligaphasen) sowie einer Bild-Entität „Liga-Logo“ (`image.<liga>_liga_logo`).

## Mannschaftskarte

Die Integration bringt eine Lovelace-Karte mit, die beim Start automatisch geladen wird
(kein manuelles Eintragen unter „Ressourcen“). Sie zeigt pro Mannschaft: Name mit Logo, die Liga
mit Tabellenplatz sowie letztem und nächstem Spiel (mit Logos beider Mannschaften), darunter
„Weitere Wettbewerbe“ (DFB-Pokal, Europapokal …) mit demselben Aufbau.

```yaml
type: custom:ligatracker-team-card
entity: sensor.vfb_stuttgart_ubersicht   # Übersicht-Sensor der Mannschaft
name: VfB Stuttgart                      # optional
```

Im Karten-Editor erscheint sie als „HA Liga Tracker Mannschaftskarte“. Nach dem ersten Update
einmal hart neu laden (Strg+F5).

<p align="center">
  <img src="docs/team-card.png" alt="Mannschaftskarte VfB Stuttgart" width="340">
</p>

## Ligakarte

Zeigt für eine gewählte Liga das Liga-Logo mit Namen als Überschrift und darunter alle Partien des
**nächsten** oder **letzten** Spieltags, nach Tagen gruppiert, mit den Logos beider Mannschaften.
Gespielte Partien zeigen das Ergebnis, noch offene die Anstoßzeit.

```yaml
type: custom:ligatracker-league-card
entity: sensor.bundesliga_spieltage   # Spieltage-Sensor der Liga
matchday: next                        # next (Standard) oder last
name: Bundesliga                      # optional
```

<p align="center">
  <img src="docs/league-card-next.png" alt="Ligakarte: nächster Spieltag der Champions League" width="300">
  &nbsp;
  <img src="docs/league-card-last.png" alt="Ligakarte: letzter Spieltag der Bundesliga" width="300">
</p>
<p align="center"><sub>Links: nächster Spieltag (Champions League), rechts: letzter Spieltag (Bundesliga)</sub></p>

Im Karten-Editor: „HA Liga Tracker Ligakarte“. Der Spieltag ist der mit der frühesten noch offenen
Partie; läuft er schon teilweise, steht er unter „nächster“ (mit den bereits gespielten Ergebnissen)
und der davor unter „letzter“. Die Liga muss im Setup unter „Ligen“ gewählt sein.

Liga-Logos: Alle Logos sind in der Integration enthalten (`custom_components/ligatracker/logos/`,
quadratische PNGs mit Rand, damit die Bild-Entität sie nicht abschneidet) und werden von Home Assistant
selbst ausgeliefert, ohne Abruf von Fremdservern. Sie sind als Bild-Entität der Liga verfügbar,
die Karte nutzt dieses Bild. OpenLigaDB selbst liefert keine Liga-Logos.

## Tabellenkarte

Die komplette Tabelle einer gewählten Liga mit den Logos der Mannschaften; deine Mannschaften
sind hervorgehoben. Während der Spiele rechnen die Tabellen von Bundesliga, 2. Bundesliga und
3. Liga die aktuellen Spielstände ein (Live-Tabelle). Die Tabellen der europäischen Ligaphasen
werden so angezeigt, wie OpenLigaDB sie liefert.

```yaml
type: custom:ligatracker-table-card
entity: sensor.bundesliga_tabelle   # Tabellen-Sensor der Liga
details: true                       # optional: Siege, Unentschieden, Niederlagen und Tore
name: Bundesliga                    # optional
```

## Hinweise

- OpenLigaDB wird von der Community gepflegt. Ergebnisse stehen im Test wenige Minuten nach
  Abpfiff drin; **ob der Live-Stand während des Spiels aktualisiert wird, hängt von den
  Freiwilligen ab** und ist je Wettbewerb unterschiedlich.
- Während eines Spiels einer gewählten Mannschaft wird minütlich, sonst alle 15 Minuten
  aktualisiert. Liga-Kalender folgen dem 15-Minuten-Takt.
- Manche Vereinslogos liefert OpenLigaDB als eingebettetes Bild statt als Adresse (z. B. Arsenal, Aston Villa,
  Porto). Die Integration stellt sie unter `/ligatracker_frontend/team-logo/<id>` bereit.
- Die OpenLigaDB-Kürzel sind nicht einheitlich (`ucl`, `uel2026`, …). Die Integration wählt je
  Wettbewerb automatisch das Kürzel mit den meisten Spielen.
