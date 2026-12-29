# Fork-Spec: kde-snap-overlay-dp2

Base: upstream `IamAndelib/kde-snap-overlay` v2.6.0 (native quick-tile drops,
`slotWindowQuickTile*`, Meta+T card via `rootTile`, KZones-derived popup/overlay).
One source of truth: native quick tiles + `rootTile`. No JSON-zone engine in
parallel. KZones and FancyKZones stay disabled.

## Grundfeatures (Phase 1, in dieser Reihenfolge)

1. **Pro-Monitor unabhängige Layouts — JSON, variabel**
   - Keine fixe Anzahl: Layouts liegen in einer editierbaren JSON-Datei
     (z. B. `~/.config/kde-snap-overlay/layouts.json`), anfangs per Hand
     editiert, Reload per `reconfigure`. Custom-Overlay-Editor erst später.
   - Schema (Entwurf):
     ```json
     { "layouts": [
       { "id": "dp1-standard", "name": "Standard", "monitors": ["DP-1"],
         "zones": [ {"kind": "quick", "slot": "left"}, {"kind": "quick", "slot": "right"} ] },
       { "id": "dp2-rows", "name": "Hochkant 3×1/3", "monitors": ["DP-2"],
         "zones": [ {"kind": "rect", "x": 0, "y": 0, "w": 100, "h": 33, "icon": "1"},
                     {"kind": "rect", "x": 0, "y": 33, "w": 100, "h": 33, "icon": "2"},
                     {"kind": "rect", "x": 0, "y": 66, "w": 100, "h": 34, "icon": "3"} ] }
     ] }
     ```
     - `monitors`: `["*"]` = alle, sonst nur die genannten Outputs.
     - `kind: "quick"` = natives Quick-Tile (`slotWindowQuickTile*`, 8 Slots).
     - `kind: "rect"` = Prozent-Zone, Drop per Script-gebautem Tile-Baum
       (`Tile.manage()` / Split), **nicht** Meta+T-Editor.
     - `icon`: Icon-Theme-Name oder Zonen-Index (Fallback), pro Zone.
   - Hinzufügen/Löschen/Ändern = JSON editieren. Gate nach
     `dragScreen.name` in `Logic.slotLayouts` / `main.qml`.
   - Meta+T-Karte bleibt optional (`customCard`), pro Output + Virtual-Desktop.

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

5. **Einstellungen-Tab wie midscroll (später Custom-Overlay)**
   - Anfänglich: Layouts per JSON editieren (siehe Punkt 1), Einstellungen
     per `main.xml` / KWin-Scripts-Configure.
   - Später: eigener Settings-Tab / Custom-Overlay-Editor (wie
     `midscroll-settings` / `/etc/midscroll.conf`), der die JSON schreibt.
   - Keine zweite Wahrheitsquelle: JSON ist die Layout-Quelle, `main.xml`
     nur für Verhalten (Markierung, Icons, Popup).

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
