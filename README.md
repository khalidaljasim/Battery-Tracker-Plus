# Battery Tracker Plus for Home Assistant

[![License](https://img.shields.io/github/license/khalidaljasim/Battery-Tracker-Plus)](LICENSE)
[![Core tests](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions/workflows/antigravity-tests.yml/badge.svg?branch=feature%2Fantigravity-support)](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions)
[![Experimental tests](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions/workflows/experimental-candidate.yml/badge.svg?branch=feature%2Fantigravity-support)](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions)

A Home Assistant integration project for the **Antigravity Batteries Battery Tracker Plus**, a Bluetooth Low Energy battery monitoring device. Based on the original [BM7 integration](https://github.com/derekpurdy/BM7).

> **Development preview — read before installing:** The main branch retains the original upstream integration code; Antigravity support is not yet merged. All validation results below refer to the development branch, not main.
>
> The Antigravity implementation is available on the `feature/antigravity-support` branch. This fork is not yet a published stable HACS release. Advanced features are experimental and are not battery-health certifications.

## Features and validation

| Feature | Status |
| --- | --- |
| Live voltage, temperature and device-reported charge percentage | Validated on two Antigravity trackers |
| Multiple trackers, discovery and automatic polling | Hardware tested |
| Bluetooth retry handling and session cleanup | Hardware tested |
| Last successful poll and persistent communication counters | Runtime tested, including entry reload |
| Firmware response retrieval | Experimental; raw response obtained |
| Stored history and cranking retrieval | Experimental; empty responses observed |
| Charging diagnostics and trip reconstruction | Experimental; not hardware validated |
| Legacy BM7 / BM300 Pro support | Inherited from upstream; not comprehensively retested in this fork |

The consolidated development candidate was tested on Home Assistant 2026.12.2 with two motorcycle trackers and the local Bluetooth adapter. Core and experimental suites passed 15 and 38 tests respectively. These results do not establish long-term reliability, calibrated measurement accuracy or compatibility with every hardware variant.

## Installation

### Development installation

1. Back up Home Assistant and any existing `custom_components/bm7` directory.
2. Download a pinned revision of the [development branch](https://github.com/khalidaljasim/Battery-Tracker-Plus/tree/feature/antigravity-support).
3. Copy its `custom_components/bm7` directory into Home Assistant's `custom_components` directory. Do not combine files from different revisions.
4. Validate configuration, restart Home Assistant and open **Settings → Devices & services**.
5. Add the discovered Battery Tracker Plus / BM7 integration, or retain existing BM7 entries when upgrading.

The integration domain remains `bm7`. Do not delete existing entries simply to upgrade. The default branch does not necessarily include these development changes.

HACS distribution is pending repository validation and release packaging. Do not assume that adding this repository in HACS installs the experimental overlay.

### Configuration

For Antigravity trackers, select **By Device** to use the reported battery percentage. A 300-second polling interval was used during hardware validation. Voltage and temperature offsets and temperature units are configurable. The inherited local chemistry metadata may default to AGM when By Device is selected; this does not change the physical tracker's chemistry.

The upstream integration also provides local percentage/state algorithms and battery profiles for several chemistries. These are not independently calibrated for Antigravity hardware. See the upstream documentation for additional details.

## Entities

- Voltage, temperature, battery percentage and reported state.
- Diagnostic RSSI, scanner, device-reported percentage and state.
- Last successful poll: timestamp of the most recent successful fresh telemetry operation.
- Poll outcome: most recent completed polling result, with successful/failed totals, consecutive failures, success rate, last completed attempt and duration.

Communication counters include startup and reload operations, not individual Bluetooth retries. They persist in Home Assistant storage. A failed poll must not advance the last-success timestamp. Reported state is an inherited mapping, not a confirmed diagnosis of battery health.

## Experimental advanced candidate

The separate [advanced candidate](experimental/advanced_candidate/README.md) contains the protocol toolkit, guarded overlay, build script and tests. Copying the normal integration alone does not enable these services.

Advanced captures require explicit administrator opt-in. Experimental sensors are disabled by default. Active charging stages require separate approval and appropriate physical operating conditions. History timestamps and non-empty records still require hardware verification; automatic synchronization and recorder backfill are not implemented. No clock synchronization, chemistry changes, resets, erase or firmware-update operations are included in the candidate.

## Troubleshooting

- Close or disconnect the official mobile app before testing Home Assistant Bluetooth communication.
- Weak reception can cause intermittent polling failures; advertisement reception alone does not guarantee a successful connection.
- Use the last successful poll and polling outcome to distinguish unavailable or stale data from a depleted battery.
- Review Bluetooth diagnostics and Home Assistant logs before changing polling intervals or purchasing hardware.
- When reporting a defect, include the pinned commit, HA version, tracker model, sanitized logs and reproduction steps. Remove addresses, credentials and unrelated private data.

## Development and testing

Run the core tests from the repository root:

```sh
python -m pip install pycryptodome
python -m unittest discover -s tests -v
```

For the experimental suite:

```sh
cd experimental/advanced_candidate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Use Python 3.13 for the offline suites. Passing offline tests does not replace physical tracker or Home Assistant runtime validation.

See [GitHub Actions](https://github.com/khalidaljasim/Battery-Tracker-Plus/actions) and the [development pull request](https://github.com/khalidaljasim/Battery-Tracker-Plus/pull/1).

## Acknowledgements and license

This project builds on the original [BM7 integration by derekpurdy](https://github.com/derekpurdy/BM7) and its contributors. The upstream license is retained. This is an independent community project, not an official Antigravity integration.

# Thanks

This project is inspired and based on the hard work of other people and their publications:

- [Reverse Engineering the BM7 BLE Battery Monitor](https://www.tarball.ca/posts/reverse-engineering-the-bm6-ble-battery-monitor/)
- [bm6-battery-monitor](https://github.com/jeffwdh/bm6-battery-monitor)
- [bm2-battery-monitor](https://github.com/KrystianD/bm2-battery-monitor/blob/master/.docs/reverse_engineering.md)
- [BM2: Reversing the BLE Protocol of the BM2 Battery Monitor](https://doubleagent.net/bm2-reversing-the-ble-protocol-of-the-bm2-battery-monitor/)
- [BM6 fork with en translation fixes from bsrotten](https://github.com/bsrotten/BM6)
- [BM7 Keys from slydiman](https://github.com/slydiman/bm7-battery-monitor)


