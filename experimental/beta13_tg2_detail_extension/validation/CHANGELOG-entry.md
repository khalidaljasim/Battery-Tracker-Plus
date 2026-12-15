## 2026-12-15 — Battery Tracker Plus TG2 Detail Extension

- Extended only the Honda and Ducati TG2 detail pages with seven MiCasa-styled
  configuration/history/tests/alerts/journey/parking-export/diagnostic disclosures.
  Existing overview cards, core dimensions, graphs, theme and navigation retained.
- Added response-capable draft configuration editors and prerequisite-aware
  local previews. No settings saves, physical tracker actions, reloads or restarts.
- Ducati recorder-backed readings are clearly marked stale; unavailable live
  entities and its underlying Bluetooth problem were left untouched.
- Validation: 232 automated tests; 16 live read/preview controls per motorcycle;
  both native Configure menus; actual desktop/mobile screenshots; HA config valid.
- Integration remains 73/73 identical to commit
  `de5fc7aef8cd50ef81903f9f04a604107169cc1d`.
- Feature details: `www/bm7-console/DETAIL-EXTENSION.md`.
  Report: `www/battery-tracker-beta13-detail-extension-validation.md`.
  New frontend/tests/docs and minimal dashboard changes still need GitHub sync.
