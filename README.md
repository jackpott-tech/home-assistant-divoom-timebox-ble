# Divoom TimeBox BLE for Home Assistant

[Deutsche Anleitung](README.de.md) · [Automation blueprint](blueprints/automation/divoom_ble/infotafel.yaml) · [MIT license](LICENSE)

Use a classic **11×11 Divoom TimeBox** as a local Home Assistant display. Send an animation through an existing **ESPHome Bluetooth proxy** and let the TimeBox cycle through readings after Bluetooth disconnects. No always-on BLE connection, vendor account or Bluetooth adapter on the Home Assistant server is needed.

![Three illustrative 11×11 frames: temperature, humidity and energy](docs/timebox.png)

*Sample frames rendered by the integration, not photos or real household data.*

## What works

- Set an RGB light color and brightness, select the native clock or device temperature, or darken the display.
- Sync the device clock to Home Assistant's local time and request a display status update.
- Use **one editable automation** for outdoor temperature, extra numeric sensors, calendar-based colors and optional alarm snapshots.
- Choose native looping, a single pass or a return to the clock. In loop mode, an unchanged rendered sequence can skip the next transfer. A button can force a refresh.

**Compatibility:** tested with a device advertising as `TimeBox-light`, Home Assistant Core 2026.12.2 and ESPHome 2025.6.3. The integration uses Home Assistant's registered remote scanner connector. Earlier releases and other Divoom models have not been verified. This is a BLE display integration, not a Bluetooth Classic audio controller. The interface and blueprint are primarily in German; the setup dialog is available in English and German.

## Install

1. Set up an ESPHome Bluetooth proxy in Home Assistant with active connections enabled. Check that the proxy sees `TimeBox-light`. Disconnect the Divoom phone app if it occupies the display connection.
2. Download the [latest release](https://github.com/jackpott-tech/home-assistant-divoom-timebox-ble/releases/latest) or use **Code → Download ZIP**. Extract it locally. Copy the `custom_components/divoom_ble` directory into your Home Assistant configuration directory. The resulting path should be `/config/custom_components/divoom_ble/manifest.json`.
3. For the information display, also copy `blueprints/automation/divoom_ble/infotafel.yaml` into the corresponding path under `/config`. Merge directories; do not replace your existing configuration.
4. Restart Home Assistant Core. Open **Settings → Devices & services → Add integration → Divoom TimeBox BLE**. Select the TimeBox and the intended proxy. There is deliberately no fallback to another adapter.
5. Test the mode selector or RGB light first. The blueprint is optional for basic controls.

## Build a local sensor carousel

Create an automation from **Divoom TimeBox – Infotafel**. Select the TimeBox mode entity, an outdoor temperature sensor in °C and a calendar. This blueprint requires a calendar; an empty one works if you do not need reminders.

| German setting | What to choose |
| --- | --- |
| **Messwerte prüfen** | `Zur vollen Stunde` to check at the top of each hour |
| **Abstand zwischen den Messwerten** | The target display time per panel, in seconds |
| **Lokale Endlosschleife** | Enable to let the box rotate panels locally |
| **Nach dem letzten Wert zur Uhr zurückschalten** | Disable for the local loop. Enabling this takes precedence over looping. |
| **Weitere Messwerte** | Add numeric sensors or an alarm panel, each with a short label and color |

Save and enable the automation, then press **Anzeige aktualisieren** on the TimeBox device to send your first sequence. This button fires the matching enabled blueprint even if the image has not changed. **Status aktualisieren** only reads the device status. Keep one active blueprint instance per display.

### Display limits and behavior

- At 30 seconds per panel, each panel uses two animation frames. The integration supports up to 12 frames, or six such panels. Add a second valid panel to see a loop; a single reading is a static image. Exact timing depends on firmware.
- Numbers are limited to ±999, with at most one decimal place. Labels are limited to three characters. Unavailable numeric readings are skipped.
- The native clock does **not** run as a visible panel inside the animation. In single-pass mode, the last image can remain visible. The device may report clock mode even with a custom image on screen.
- Waste reminders match calendar event titles containing `blau`, `gelb` or `schwarz`, including the collection day. During a local loop the reminder color is applied to panel labels. Manual light, off or temperature selection can pause scheduled updates.
- A proxy reconnection or Home Assistant restart may require a new upload. The cache is in memory. A successful GATT write is not optical confirmation of the displayed pixels.

> **Alarm snapshots are not live safety indicators.** `AN` = armed, `AUS` = disarmed, `!!!` = triggered, `---` = transition, `?` = unavailable or unknown. The panel is read only when the automation samples it or a refresh is requested. The display can remain stale while offline. Use the alarm system itself to verify its state. Only select data suitable for anyone who can see the display.

## Troubleshooting and development

If setup offers no route, verify the exact BLE name, free proxy slots and radio coverage. If a sequence does not change, check the automation trace, the mode selector attributes and whether manual mode is pausing the schedule. Re-add the integration to choose a different proxy.

Run `python -m unittest discover -v` from the repository root for offline protocol, rendering, frame replay and packaging tests. These do not replace testing on a physical box. Please remove device addresses, credentials and personal information before posting diagnostics.

### References

Independent community project, not affiliated with Divoom, Home Assistant or ESPHome. Thanks to the documentation and examples in [TimeBox protocol notes](https://github.com/MarcG046/timebox/blob/master/doc/protocol.md), [hass-divoom](https://github.com/d03n3rfr1tz3/hass-divoom) and [AgentDeck's BLE writer](https://github.com/leonj1/agentdeck/blob/master/bridge/src/timebox/sync_ble.py). See also [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy/).
