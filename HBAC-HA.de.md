# HBAC 1.0.0 – Rezeptquellen in Home Assistant

HBAC übernimmt Rezepte aus Brewfather, Brewer’s Friend und BeerXML. Die Bedienkarte und die Hilfe folgen der Profilsprache von Home Assistant. Sie unterstützen Deutsch, Englisch (USA), Französisch, Spanisch, Italienisch, Portugiesisch, Polnisch und Niederländisch. [Weitere Sprachen hinzufügen](I18N.md)

## Update auf 1.0.0

1. Eine laufende Übertragung abschließen lassen und die HA-Konfiguration sichern.
2. Unter **Einstellungen → Updates** bei **HBAC – Brewfather to Braumeister** das Release **v1.0.0** wählen. Anschließend Home Assistant Core neu starten.
3. Unter **Einstellungen → Dashboards → Ressourcen** die vorhandene JavaScript-Modul-Ressource auf `/hbac/hbac-card.js?v=1.0.0` ändern. Ein Eintrag genügt.
4. Den Browser neu laden und die Zuordnung zum Braumeister sowie die gespeicherte Liste prüfen. Bestehende HBAC-Einträge und Karten bleiben erhalten. Ein Beispiel für Bedienkarte und Hilfe steht in [dashboard/hbac-test.yaml](dashboard/hbac-test.yaml).

## Zwei Arten der Übertragung

- **Klassischer Braumeister** – HBAC überträgt nach Bestätigung eine Liste mit bis zu neun Rezepten über die Bridge. Dabei ersetzt die Liste alle Rezeptplätze auf dem gewählten Gerät.
- **Touchscreen-Upgrade-Kit** – HBAC fügt ein einzelnes geprüftes Rezept hinzu. Die Speidel-Integration muss dazu die Aktion `speidel_braumeister.add_kit_recipe` bereitstellen. Lege für das lokale Upgrade-Kit einen eigenen HBAC-Eintrag an und verwende dessen `entry_id` in der Karte. Nach der Vorschau wählst du **Einzelnes Rezept zum Upgrade-Kit hinzufügen**. Die Rückmeldung zeigt die Anzahl der Rezepte vor und nach der Übertragung.

Ein Import oder eine Vorschau ändert keine Rezepte am Gerät. Bleibt die Bestätigung aus, prüfe zuerst die Rezeptliste am Gerät.

Optional pro Bedien- oder Hilfekarte `language: nl` setzen, um die Profil-Sprache
zu übersteuern. Eigene JSON-Dateien unter `/config/www/hbac/locales/` ergänzen;
Details stehen in [I18N.md](I18N.md).


## Rezeptquellen

In der HBAC-Integration **Neu konfigurieren** öffnen, um den optionalen
Brewer’s-Friend-API-Schlüssel zu ergänzen. Brewfather-Zugangsdaten können bestehen
bleiben. Ohne Cloud-Zugangsdaten ist ein reiner BeerXML-Betrieb möglich.

- **Brewer’s Friend:** Quelle wählen, Liste laden oder numerische Rezept-ID eingeben.
- **BeerXML · Datei hochladen:** XML-Datei auf dem Rechner auswählen, enthaltenes
  Rezept wählen, Vorschau prüfen und zur Upload-Liste hinzufügen.
- **BeerXML · HA-Ordner:** `/config/hbac/import` in HA anlegen und XML-Dateien ablegen.
  Alternativ bei der Neukonfiguration einen anderen absoluten HA-Pfad einstellen.
  Quellenliste laden, Datei wählen und einlesen, danach Rezept auswählen.

Der Ordner wird nicht automatisch überwacht. Dateien werden weder verändert noch
entfernt. Kein Import startet automatisch einen Geräteupload. Bis zu 100 Rezepte
pro Datei (512 KiB), weiterhin maximal neun geprüfte Rezepte pro Upload-Liste.
Weitere Details und Testdateien: [SOURCES.md](SOURCES.md).

## Quellschritte prüfen

Nach dem Abruf je Schritt **Maischerast am Gerät** oder **Manueller Nachguss** wählen.
Bei Schritten namens Sparge/Nachguss ist eine ausdrückliche Auswahl erforderlich.
Dann **Programmvorschau erstellen** drücken. Beim klassischen Braumeister rundet
HBAC Temperaturen kaufmännisch auf ganze °C und zeigt jede Änderung an.
Manuell markierte Schritte werden mit Hinweis ausgelassen. Diese Schritte musst
du separat ausführen. Änderungen an der Auswahl verwerfen die Vorschau.
Die gespeicherte Upload-Liste bleibt erhalten.

## Voraussetzungen für den klassischen Braumeister

- Home Assistant mit Custom-Integration-Unterstützung; Tests mit HA 2026.2.3.
- Speidel-Braumeister-Integration und Bridge mit den drei Aktionen aus
  [PR #30](https://github.com/omphteliba/ha-speidel-braumeister/pull/30):
  `recipe_upload_readiness`, `start_recipe_upload`, `recipe_upload_status`.
  PR #30 ist inzwischen in Upstream-main enthalten. Installierte Integration und
  Bridge müssen diese Aktionen unterstützen; ein Merge allein aktualisiert HA nicht.
- Bridge mit `recipe_write_enabled: true`. Für rein lokalen Betrieb
  `forward_to_cloud: false`; sonst kann die Cloud Rezepte später überschreiben.
- Optionaler Brewfather API-Zugang: User-ID und ein Key mit **recipes.read** und **batches.read**.
  Es werden ausschließlich GET-Anfragen an Brewfather gesendet.

## Installation

### Über den Marketplace

In Home Assistant ab 2026.11 unter **Einstellungen → Marketplace** die Option **Über Link hinzufügen** wählen. Die Adresse `https://github.com/DanielP-1337/Homebrew-as-Code` eintragen und bei Bedarf **Integration** als Typ auswählen. Bei älteren Installationen mit HACS dieselbe Adresse unter **Benutzerdefinierte Repositories** eintragen.

**HBAC – Brewfather to Braumeister v1.0.0** installieren. Bei einer Erstinstallation Home Assistant neu starten, falls das System dazu auffordert. Dann mit Schritt 3 der folgenden Anleitung fortfahren.

### Manuelle ZIP-Installation

1. Das Installations-ZIP im HA-Konfigurationsverzeichnis entpacken. Danach muss
   `/config/custom_components/hbac/manifest.json` existieren.
2. Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → HBAC** öffnen.
   Den eingerichteten Braumeister auswählen und bei Bedarf die Zugangsdaten der Rezeptquelle eingeben.
4. Unter **Einstellungen → Dashboards → Ressourcen** folgende JavaScript-Modul-Ressource
   hinzufügen (ggf. erweiterten Modus im Benutzerprofil einschalten):
   `/hbac/hbac-card.js?v=1.0.0`
5. Dashboard bearbeiten, manuelle Karte hinzufügen:

```yaml
type: custom:hbac-card
```

Bei mehreren HBAC-Einträgen die gewünschte HBAC-Konfigurations-ID angeben:

```yaml
type: custom:hbac-card
entry_id: DEINE_HBAC_KONFIGURATIONS_ID
```

Diese ID steht auch im Attribut `entry_id` des HBAC-Upload-Sensors.
Sie ist **nicht** die Konfigurations-ID der Speidel-Integration.
Zugangsdaten können über das Drei-Punkte-Menü der Integration neu konfiguriert werden.
Die Karte benötigt weder Brewfather-Key noch HA-Zugriffstoken.

## Bedienung am klassischen Braumeister

1. Quelle **Rezepte** oder **Batches** wählen und Liste laden. Alternativ eine
   bekannte Brewfather-ID direkt eingeben. Der Katalog lädt alle Seiten (50 Einträge
   pro Anfrage). Kein regelmäßiges Brewfather-Polling; der Katalog wird fünf Minuten
   zwischengespeichert, der Laden-Knopf aktualisiert ihn ausdrücklich.
2. Einmaischtemperatur leer lassen, um die erste Rast zu verwenden, oder einen
   eigenen ganzzahligen Wert von 20–80 °C eingeben. Kochtemperatur: Geräteparameter
   mit Vorgabe 103 °C, änderbar zwischen 95–105 °C.
3. **Abrufen und Vorschau erstellen**. Die Einzelabfrage holt das vollständige
   Rezept; bei Batches wird ausschließlich `batch.recipe` verwendet. Messwerte
   wie `measuredBoilTime` überschreiben keine geplanten Rezeptparameter.
4. Geräteprogramm und Hinweise prüfen, dann zur Liste hinzufügen. Bis zu neun
   Programme können hinzugefügt, entfernt und umgeordnet werden. Gleichnamige
   Gerätenamen nach Kürzung werden abgelehnt. Den Quellnamen ggf. in Brewfather ändern.
5. Braumeister ins Hauptmenü bringen, Pumpe/Heizung aus. Bereitschaft prüfen,
   Ersetzen aller Plätze bestätigen und Upload auslösen.
6. Auftragsstatus verfolgen. Die Integration fragt den konkreten Auftrag alle
   zwei Sekunden für bis zu drei Minuten ab. Anschließend ist die manuelle
   Statusabfrage weiterhin möglich.

**Beim klassischen Braumeister ersetzt jeder Upload die komplette Geräterezeptliste.** Die Liste kann mit
weniger als neun Rezepten hochgeladen werden; übrige alte Rezepte bleiben nicht erhalten.
Kein Brauprogramm wird automatisch gestartet.

## Konvertierung

- API-Werte sind metrisch: °C und Minuten; Anzeigeeinheiten werden ignoriert.
- 1–5 Rasten, jeweils 20–80 °C und 1–180 Minuten; Kochdauer 1–180 Minuten.
  Ungültige, fehlende, nicht endliche oder gebrochene Gerätewerte werden abgelehnt.
- Temperatur-/Infusionsrasten werden als Temperaturrasten übertragen. Infusionsmengen
  und Rampenzeiten werden ausdrücklich als nicht übertragen ausgewiesen.
  Dekoktion oder abweichende Rast-Endtemperaturen werden abgelehnt.
- Kochhopfen (`use: Boil`) liefert Alarme in Minuten Restkochzeit. Gleiche Zeitpunkte
  werden zusammengefasst, maximal sechs verschiedene Zeitpunkte sind möglich.
- Flameout bei 0 Minuten, Whirlpool/Aroma, Maischehopfen, Vorderwürze und Stopfhopfen
  werden mit einem Hinweis nicht als Kochhopfenalarme übertragen. Diese Arbeitsschritte
  müssen außerhalb des Geräteprogramms beachtet werden.
- Zutatenmengen, Wasser, Gärung, Abfüllung und Mess-/Zielwerte sind keine Gerätefelder.
- Gerätenamen werden auf druckbares ASCII ohne Semikolon und maximal 14 Zeichen
  umgestellt. Die Vorschau zeigt die Änderung.
- Die geprüfte Vorschau wird unverändert übernommen; der Upload lädt das Quellrezept
  nicht erneut. Für Änderungen in Brewfather das Rezept erneut abrufen und prüfen.

## Status und Wiederherstellung

`confirmed` bestätigt nur die **Rezeptanzahl**. Erst `content_verification: matched`
bestätigt den Inhalt anhand einer nachfolgenden Geräte-Rezeptliste. `not_available`
bedeutet, dass diese Inhaltsprüfung noch nicht vorliegt; `mismatch` ist eine Abweichung.

Liste, Quellen-Snapshot und Auftrags-ID liegen persistent in HA `.storage/hbac.*`.
Zugangsdaten liegen im HA-Konfigurationseintrag. HA-Backups entsprechend schützen.
Ein Neustart löst **keinen neuen Upload** aus. Bekannte Aufträge lassen sich erneut
abfragen; die Bridge verliert ihre Auftragshistorie bei Neustart bzw. nach Verdrängung
aus den letzten 32 Aufträgen.

Bei verlorener Startantwort bleibt der Ausgang unbekannt und weiteres Senden gesperrt.
Bei fehlendem Status bleibt der letzte Zustand sichtbar mit Fehlermeldung. Niemals
einen Upload blind wiederholen. Gerät und Bridge prüfen; nur wenn kein Auftrag mehr
läuft, unter **Manuelle Wiederherstellung** die Sperre ausdrücklich aufheben.
Ein unterbrochener Upload kann eine unvollständige Liste hinterlassen. Nach Prüfung
kann die komplette Liste bewusst erneut hochgeladen werden; es gibt kein Rollback.

## HA-Aktionen und Automationen

Alle Aktionen unter `hbac` sind in **Entwicklerwerkzeuge → Aktionen** beschrieben und
unterstützen `response_variable`. Bei mehreren Einträgen `entry_id` angeben.
`preview` liefert `preview_id`; `add`, `remove`, `move`, `clear` und `upload` benötigen
die aktuelle `revision` aus `hbac.state`. Damit kann eine veraltete Ansicht keine
zwischenzeitlich geänderte Liste bestätigen. Indizes bei `move`/`remove`: 0–8.

```yaml
sequence:
  - action: hbac.preview
    data:
      kind: batches
      source_id: DEINE_BATCH_ID
    response_variable: vorschau
  # Vorschau zuerst prüfen. Nicht direkt automatisch zum Gerät senden.
```

Sensor: aktuelles Upload-Ergebnis sowie `job_id`, `written`, `content_verification`
und Anzahl vorgemerkter Rezepte. Vollständige Rezepte und API-Key werden nicht als
Sensorattribute in den Recorder geschrieben.

## Entwicklung und Quellen

- Integration: `custom_components/hbac/`; eigenständiger Konverter ohne HA-Abhängigkeit.
- Vorhandene HBAC-CLI: `src/homebrew_as_code/`; weiterhin separat installierbar.
- Tests: `pytest -c tests_ha/pytest.ini tests_ha` in Linux mit
  `requirements_test_ha.txt` und Python 3.13; Kartentest: `node tests_frontend/card.test.cjs`.
- Die Tests verwenden synthetische Rezepte und simulierte API-/Bridge-Antworten.
  Diese neue HA-Bedienoberfläche wurde noch nicht an deinem realen Gerät abgenommen.
- [Brewfather REST API](https://docs.brewfather.app/api)
- [Brewfather Datenfelder](https://docs.brewfather.app/api/types)
- [HA-Aktionen](https://developers.home-assistant.io/docs/dev_101_services/)

Eine Installation in deinem laufenden HA oder ein Geräteupload ist nicht Teil der
lokalen Erstellung des Installationspakets.
