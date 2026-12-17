# EUC Planet Trip Viewer

[![License: MIT](https://img.shields.io/github/license/eried/eucviewer)](LICENSE)
[![EUC Viewer](https://img.shields.io/badge/Live-eucviewer.ried.no-39d98a)](https://eucviewer.ried.no)
[![EUC Planet](https://img.shields.io/badge/App-EUC_Planet-3DDC84?logo=googleplay&logoColor=white)](https://github.com/eried/eucplanet)
[![EUC Stats](https://img.shields.io/badge/Web-Stats-39d98a)](https://github.com/eried/eucstats)
[![Telegram](https://img.shields.io/badge/Telegram-EUCPlanetApp-26A5E4?logo=telegram&logoColor=white)](https://t.me/EUCPlanetApp)
[![Donate](https://img.shields.io/badge/Donate-PayPal-00457C?logo=paypal&logoColor=white)](https://www.paypal.com/donate/?hosted_button_id=AEB2RPZHNRTKG)

Drag-and-drop web viewer for trip logs: a 3D map, playback, and charts. No backend, no uploads. Your files, in your browser.

Works best with [EUC Planet](https://github.com/eried/eucplanet)

| | |
|---|---|
| [![Trips on the map](docs/screenshots/map.jpg)](https://eucviewer.ried.no) | [![Trip inspector with 3D terrain](docs/screenshots/inspector.jpg)](https://eucviewer.ried.no) |
| **Map and library** | **Trip inspector** |
| [![Wheel forensics](docs/screenshots/forensics.jpg)](https://eucviewer.ried.no) | [![Start screen](docs/screenshots/start.jpg)](https://eucviewer.ried.no) |
| **Wheel forensics** | **Start screen** |

## Why?

I want my own rides without cloud, or a montly subscription

## Features

* **Map and library.** Drop a file, or several
* **Trip inspector.** A terrain map with playback, a live dashboard, etc
* **Wheel forensics.** Whole-history analysis: estimated range from battery delta, Wh/km, and other metrics
* **Dropbox sync.** Optional
* **Video Overlay Studio.** Makes overlay videos from your rides
* **Languages and units.** Every page speaks many languages and units

## Structure

External libraries (all from CDN, pinned):
- Leaflet 1.9.4 (main map)
- MapLibre GL 4.7.1 (inspector 3D map with terrain)
- JSZip 3.10.1 (in the worker, unpacks `.dbb` zip archives)
- SheetJS (xlsx) 0.18.5 (lazy-loaded in the worker on the first `.xlsx`)
- mp4-muxer 5.2.1 (video studio export)
- AWS terrarium DEM tiles (elevation): `s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`

## Track data shape

Each track object:
```
{
  name, date, dateStart, dateEnd,
  points:     [[lat, lon, speed, alt, volt, temp, battery, pwm, current, power,
                gpsSpeed, torque, phaseCurrent], ...],          // GPS-bearing rows
  timeseries: [[sec, speed, voltage, temp, battery, altitude, lat, lon, mileageKm,
                pwm, current, power, gpsSpeed, gForce, gForceX, gForceY,
                torque, phaseCurrent], ...],                    // downsampled to <= 500
  stats: { points, rows, distanceKm, maxSpeed, avgSpeed, maxAlt, minAlt,
           maxVoltage, minVoltage, maxTemp }
}
```

## Programmatic integration

The viewer can be embedded in any app (Android, iOS, Electron, iframe). A JavaScript
API (`window.loadFileFromBase64`) accepts base64-encoded `.dbb` or `.csv` data and
displays it on the map without manual upload. Add `?embedded` to the URL to hide the
upload UI on load. See [INTEGRATION.md](INTEGRATION.md) for details and code examples.

## Local development

```
serve.cmd            # or: python -m http.server 8000
# then open http://localhost:8000/
```
Web Workers and IndexedDB require `http://`, not `file://`.

Add `?lang=de` or `?units=mi-c-m` to force a language or units while testing.
