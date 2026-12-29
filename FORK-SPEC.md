# Fork-Spec: kde-snap-overlay-dp2

Base: upstream `IamAndelib/kde-snap-overlay` v2.6.0 (native quick-tile drops,
`slotWindowQuickTile*`, Meta+T card via `rootTile`, KZones-derived popup/overlay).
One source of truth: native quick tiles + `rootTile`. No JSON-zone engine in
parallel. KZones and FancyKZones stay disabled.

## Grundfeatures (Phase 1, in dieser Reihenfolge)

1. **Pro-Monitor unabhängige Layouts**
   - `layoutSlot1..7` sind upstream global. Fork: per-Output-Sets
     (z. B. `DP-1`: columns/rows/quadrants; `DP-2`: rows + Full/Maximieren).
   - Gate nach `dragScreen.name` in `Logic.slotLayouts` / `main.qml`.
   - Meta+T-Karte bleibt pro Output + Virtual-Desktop (upstream-Verhalten).

2. **Kanten-/Ecken-Markierung in Systemfarbe (testweise)**
   - Bei aktiv gedraggtem Fenster, wenn Cursor nahe einer Kante/Ecke:
     Kante/Eckenbereich in Systemfarbe kennzeichnen
     (`Kirigami.Theme.highlightColor`, wie `outline/Frame.qml`: fill 0.5,
     border 0.85). Kein hardcodiertes Schwarz.
   - Aufbauend: erst Markierung, dann (Phase 2) Drop-Verhalten prüfen.
   - Toggle + Trigger-Distanz in den Einstellungen.

3. **Pro Tile ein mittiges Icon (KZones-Style)**
   - Jede Zone/Tile bekommt ein Icon in der Mitte.
   - Hover-Erkennung wie Kanten-Erkennung: über Icon → Zone aktiv;
     loslassen → snap in diese Zone (`slotWindowQuickTile*` / `Tile.manage()`).
   - Icon-Bedeutung: offen (Layout-Name / Zonen-Index / Icon-Theme-Icon).
     Default: Zonen-Index + Layout-Name, Icon-Theme via `Kirigami.Icon`.

4. **Top-Popup wie upstream, unverändert**
   - Layouts kommen von oben herunter, Auswahl per Hover, Drop = nativer
     Quick-Tile. Reveal (retracted → peek → voll), `activationDistance` /
     `showDistance` wie upstream.

5. **Einstellungen-Tab wie midscroll**
   - Nicht nur KWin-Scripts-Configure-Dropdowns: eigener Settings-Tab
     (wie `midscroll-settings` / `/etc/midscroll.conf`): Abschnitte
     pro Monitor, Kanten-Markierung, Icons, Popup, Meta+T-Karte.
   - Persistenz über `main.xml` (KConfigXT), keine separate Config-Datei
     als zweite Wahrheitsquelle.

## Nicht in Phase 1

- Mehrere benannte Meta+T-Layouts pro Output (Root-Rebuild).
- Snap Assist / Snap Groups / Auto-Swap für Meta+T-Tiles.
- KZones-Features: Adoption/Switch-Schwellen, App-Regeln.
- Quick-Tiling-Veto: `ElectricBorderTiling`/`ElectricBorderMaximize`
  sind global aus; das Popup ist der einzige Top-Handler.

## Offene Entscheidungen (vor Code)

- Icon-Bedeutung (Index vs. Layout-Name vs. Icon-Theme-Icon)?
- Kanten-Markierung: nur Seiten/Ecken oder auch oben (Popup-Band)?
- Einstellungen-Tab: erweitertes `config.ui` (KWin-Scripts) oder eigenes
  QML-Dialog wie midscroll-settings?
