# Divoom TimeBox BLE für Home Assistant

[English](README.md) · [Vorlage](blueprints/automation/divoom_ble/infotafel.yaml) · [MIT-Lizenz](LICENSE)

Die klassische **Divoom TimeBox mit 11×11 Pixeln** kann Messwerte selbstständig im Wechsel anzeigen. Home Assistant überträgt die Bilder als Animation über einen vorhandenen ESPHome-Bluetooth-Proxy. Danach trennt er die Bluetooth-Verbindung. Der Server braucht dafür keinen eigenen Bluetooth-Adapter.

![Beispielbilder für Temperatur, Luftfeuchtigkeit und Energie](docs/timebox.png)

*Mit dem Bildgenerator der Integration erzeugte Beispiele, keine Gerätedaten oder Fotos.*

## Installation

1. Einen ESPHome-Bluetooth-Proxy mit aktiven Verbindungen in Home Assistant einrichten. Er muss das BLE-Gerät `TimeBox-light` empfangen. Die Divoom-App gegebenenfalls trennen.
2. Die [aktuelle Veröffentlichung](https://github.com/jackpott-tech/home-assistant-divoom-timebox-ble/releases/latest) oder das ZIP unter **Code → Download ZIP** herunterladen und entpacken.
3. `custom_components/divoom_ble` in den Konfigurationsordner von Home Assistant kopieren. Die Datei `/config/custom_components/divoom_ble/manifest.json` muss anschließend vorhanden sein. Keine vorhandenen Konfigurationsordner ersetzen.
4. Für die Infotafel zusätzlich `blueprints/automation/divoom_ble/infotafel.yaml` in denselben relativen Pfad unter `/config` kopieren. Für die Grundfunktionen ist die Vorlage nicht nötig.
5. Home Assistant Core neu starten. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen → Divoom TimeBox BLE** die Box und den gewünschten Proxy auswählen. Die Integration wechselt nicht selbstständig auf einen anderen Adapter.

Getestet mit der klassischen `TimeBox-light`, Core 2026.12.2 und ESPHome 2025.6.3. Für andere Modelle und ältere Versionen liegt kein Kompatibilitätsnachweis vor. Die Integration steuert das Display, nicht den Bluetooth-Audiokanal.

## Eine Automation für die gesamte Anzeige

Unter **Einstellungen → Automationen & Szenen** eine Automation aus der Vorlage **Divoom TimeBox – Infotafel** erstellen. Die Modus-Entität der Box, einen Außensensor in °C und einen Kalender auswählen. Für die Vorlage ist ein Kalender erforderlich; ohne Abholtermine eignet sich ein leerer Kalender.

Für einen sparsamen Betrieb:

- **Messwerte prüfen** auf „Zur vollen Stunde“ stellen.
- **Lokale Endlosschleife** einschalten, **Nach dem letzten Wert zur Uhr zurückschalten** ausschalten.
- Unter **Weitere Messwerte** mindestens einen weiteren Sensor hinzufügen, z. B. Luftfeuchtigkeit mit dem Kürzel `RH`. Kürzel dürfen bis zu drei Zeichen haben.
- Speichern, aktivieren und am Gerät **Anzeige aktualisieren** drücken. Pro Box nur eine Infotafel-Automation aktivieren.

Bei 30 Sekunden pro Wert passen bis zu sechs Anzeigen in zwölf Bilder. Eine einzelne Seite ist ein Standbild. Die tatsächliche Laufzeit hängt von der Firmware ab. Im Schleifenmodus werden unveränderte Bilder nach erfolgreicher Übertragung normalerweise nicht erneut gesendet. Der Zwischenspeicher ist flüchtig. Nach einem Neustart, einer manuellen Änderung oder einer Funkunterbrechung kann ein erneuter Upload nötig sein.

## Bedienelemente

| Entität | Funktion |
| --- | --- |
| Licht | RGB-Farbe und Helligkeit des Lichtmodus. Der Schalter ist in der Uhransicht aus. |
| Modus | Uhr, geräteeigene Temperatur, Licht oder dunkles Display. „Aus“ schaltet nicht den Lautsprecher ab. |
| Anzeige aktualisieren | Überträgt die aktuelle Folge über die aktive Automation, auch bei unveränderten Werten. |
| Status aktualisieren | Fragt den Gerätemodus ab, ohne neue Messwerte zu übertragen. |
| Zeitsynchronisation | Sendet die Ortszeit aus Home Assistant. |

Die native Uhr ist während der Animation nicht sichtbar. Die Box kann trotzdem „Uhr“ melden. Für einen Durchlauf mit anschließender Uhranzeige die lokale Schleife ausschalten und die Rückkehr zur Uhr aktivieren. Wenn die manuelle Pause aktiv ist, pausieren Licht, Temperatur und Aus die geplanten Durchläufe. Zum Fortsetzen Uhr auswählen.

## Daten und Grenzen

- Zahlen bis ±999, höchstens eine Nachkommastelle. Werte ab 100 werden auf ganze Zahlen gerundet. Nicht verfügbare oder zu große Messwerte werden übersprungen.
- Kalender: Titel mit „blau“, „gelb“ oder „schwarz“ lösen ab dem eingestellten Vorlauf bis einschließlich Abholtag die Erinnerungsfarbe aus. Die nächste passende Leerung gewinnt. Während der Schleife werden die Kürzel eingefärbt. Auf aktuelle Kalendereinträge über den Jahreswechsel achten.
- Alarmanlagen sind **nur lesbar**. `AN` = scharf, `AUS` = unscharf, `!!!` = ausgelöst, `---` = Übergang, `?` = unbekannt. Die Anzeige ist eine Momentaufnahme, keine Live-Warnung. Zwischen Aktualisierungen oder ohne Verbindung kann sie veraltet sein. Im Zweifel die Anlage selbst prüfen. Nur Daten anzeigen, die für alle Personen in Sichtweite geeignet sind.

## Fehlersuche

Bei fehlender Verbindung den BLE-Namen, die Empfangsqualität, freie Proxy-Plätze und die Smartphone-App prüfen. Bei ausbleibender Aktualisierung zuerst den Automationsverlauf und die Attribute der Modus-Entität ansehen. Bei einem Proxywechsel die Integration mit der gewünschten Verbindung neu einrichten.

Offline-Tests im Projektordner: `python -m unittest discover -v`. Vor dem Teilen von Diagnosedaten Geräteadressen, persönliche Daten und Zugangsdaten entfernen. Hinweise zum Protokoll und zu den Referenzprojekten stehen im [englischen README](README.md#references).
