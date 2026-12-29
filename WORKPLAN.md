# Arbeitsplan: kde-snap-overlay-dp2 (verbindlich)

> **VRAM-Regel (hart):** Ich (muse-glimmer) und Qwen4 laufen **nie parallel**.
> Qwen4 arbeitet allein mit Subagents (`-np 4`). Ich reviewe erst, wenn
> Qwen4 eine Phase fertig meldet. User schaltet zwischen den Modellen um.

## Ziel

Fork von `IamAndelib/kde-snap-overlay` v2.6.0: natives Quick-Tiling
(`slotWindowQuickTile*`) + Meta+T-`rootTile` als Engine, KZones-ähnliche
UI (Top-Popup, Overlay, Icons), **pro-Monitor unabhängige Layouts**,
**ohne Meta+T-Editor als Layout-Quelle**. Code generisch, Setup in
`layouts.json` (kein hardcodiertes `DP-2`, `1920x1080`, Akzentfarbe).

## Nicht-Ziele (Phase 1–5)

- Kein JSON-Zonen-Engine parallel zu Quick-Tiles/`rootTile` (eine
  Wahrheitsquelle).
- Kein Meta+T-Editor als Layout-Definition (nur optionaler `customCard`).
- Kein KZones/FancyKZones parallel aktiv (beide deaktiviert).
- Keine Änderung an `ElectricBorderTiling`/`ElectricBorderMaximize`
  (global aus, bleibt aus).

## Grundregeln

- Farben: nur `Kirigami.Theme` / `PlasmaCore.Theme`, kein Hex.
  Icons: `Kirigami.Icon` / Icon-Theme.
- Monitore: per Name (`monitors`) oder Geometrie (Hochkant = Höhe > Breite).
- Upstream: `upstream`-Remote behalten, Feature-Flags mit Upstream-Defaults.
- Jede Phase: Implementieren → Tests → Commit → **Review-Gate** (ich
  reviewe Diff + Live-Test) → erst dann nächste Phase.

## Phasen

### Phase 0 — Vorbereitung (Qwen, kein Code)
- `FORK-SPEC.md` und diese Datei lesen.
- `git status` sauber, `upstream` fetch, Baseline-Tests laufen lassen
  (`tests/*.test.mjs`).
- Live-Baseline prüfen: `isScriptLoaded kde-snap-overlay` (realer Bus
  `/run/user/1000/bus`), `kzones` aus, `ElectricBorder*` aus.

### Phase 1 — JSON-Layout-Loader (Fundament)
- Subagent A: Parser in `contents/code/main.js` (pure Logik, keine KWin-
  Zugriffe) + Node-Tests. Schema aus `FORK-SPEC.md`:
  `id`, `name`, `monitors`, `zones` (`quick` mit `slot` oder `rect`
  mit `x/y/w/h`), `icon` pro Zone.
- Subagent B (nur lesen): KZones-Icon-/Edge-Code auditieren
  (`Selector.qml`/`Zones.qml` in `~/.local/share/kwin/scripts/kzones`).
- Qwen (Parent): Integration in `main.qml` — JSON laden
  (`~/.config/kde-snap-overlay/layouts.json`), Fallback auf Upstream-
  `layoutSlot1..7` wenn Datei fehlt/ungültig.
- Akzeptanz: Parser-Tests grün, ungültige JSON → Fallback, keine
  Änderung am Drag-Verhalten ohne JSON.

### Phase 2 — Pro-Monitor-Gate
- `Logic.slotLayouts` / `main.qml`: nur Layouts mit `dragScreen.name`
  in `monitors` (oder `["*"]`) zeigen. DP-2-Default-JSON als Beispiel
  im Repo (`layouts.example.json`), nicht im Code.
- Akzeptanz: DP-1 zeigt Standard-Sets, DP-2 nur seine Sets; Drag auf
  anderem Monitor unverändert.

### Phase 3 — Pro-Tile-Icons
- Jede Zone/Tile: mittiges Icon (`Kirigami.Icon`, Fallback Zonen-Index).
- Hover-Erkennung wie Kanten-Erkennung; loslassen → snap
  (`slotWindowQuickTile*` für `quick`, `Tile.manage()`/Split für `rect`).
- Akzeptanz: Icon sichtbar, Hover markiert Zone, Drop landet exakt in
  der Zone, auf beiden Monitoren.

### Phase 4 — Kanten-/Ecken-Markierung (testweise)
- Bei aktiv gedraggtem Fenster, Cursor nahe Kante/Ecke: Markierung in
  Systemfarbe (`Kirigami.Theme.highlightColor`, fill 0.5 / border 0.85,
  wie `outline/Frame.qml`). Toggle + Distanz in `main.xml`.
- Akzeptanz: Markierung nur bei Drag + Nähe, keine hardcodierte Farbe,
  Top-Band bleibt Popup.

### Phase 5 — Settings-Tab / Custom-Overlay
- Eigenes Settings-UI (wie `midscroll-settings`), schreibt die
  `layouts.json`. `main.xml` nur für Verhalten (Markierung, Icons,
  Popup, `customCard`).
- Akzeptanz: Layout hinzufügen/löschen/ändern ohne Code-Change,
  Reload per `reconfigure`, keine zweite Wahrheitsquelle.

### Phase 6 (optional, erst nach Review)
- Meta+T-Karte (`customCard`) für `rect`-Layouts, Snap Assist/Groups
  für `rect`, KZones-Features (Adoption/Switch, App-Regeln).

## Live-Verifikation (pro Phase, von mir — nicht von Qwen allein)

- `DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus qdbus6
  org.kde.KWin /Scripting isScriptLoaded kde-snap-overlay` → `true`
- `journalctl --user -b | grep -i snap-overlay` → keine Fehler
- Drag-Test auf DP-1 **und** DP-2 (Popup, Icon, Markierung, Drop)
- `git diff` Review: keine hardcodierten Farben/Monitor-Namen im Code,
  keine stillen Upstream-Änderungen

## Rollback

- `git revert` / `git reset --hard upstream/main` + `install.sh install`
- `kwinrc`-Backups: `~/.config/kwinrc.pre-snap-overlay-20261229.bak`,
  `~/.config/kwinrc.pre-quicktiling-off-20261229.bak`
- KZones-Dateien bleiben vorhanden (nur `kzonesEnabled=false`)
