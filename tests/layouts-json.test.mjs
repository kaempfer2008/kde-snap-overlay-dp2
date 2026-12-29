// JSON layouts (Phase 1): parseLayoutsJson / layoutForScreen in main.js.
// Pure functions; the main.qml loading and fallback wiring is Phase 1
// integration, covered by tests/kwin.
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import test from 'node:test'
import assert from 'node:assert/strict'

// KSO_ROOT=/path/to/copy: test another checkout (mutation checks).
const ROOT = process.env.KSO_ROOT || fileURLToPath(new URL('..', import.meta.url))
const Logic = new Function(readFileSync(ROOT + '/contents/code/main.js', 'utf8')
    .replace(/^\s*\.pragma library.*$/m, '') +
    '\nreturn { parseLayoutsJson, layoutForScreen, jsonCardsForScreen }')()

const validJson = JSON.stringify({
    layouts: [
        { id: 'dp1-standard', name: 'Standard', monitors: ['DP-1'],
            zones: [{ kind: 'quick', slot: 'left' }, { kind: 'quick', slot: 'right', icon: 'left' }] },
        { id: 'dp2-rows', name: 'Hochkant 3x1/3', monitors: ['DP-2'],
            zones: [{ kind: 'rect', x: 0, y: 0, w: 100, h: 33, icon: '1' },
                    { kind: 'rect', x: 0, y: 33, w: 100, h: 33, icon: '2' },
                    { kind: 'rect', x: 0, y: 66, w: 100, h: 34, icon: '3' }] },
        { id: 'all', name: 'All screens', monitors: ['*'],
            zones: [{ kind: 'quick', slot: 'topLeft' }] }
    ]
})

const oneLayout = (layout) => JSON.stringify({ layouts: [layout] })
const quick = (slot) => ({ id: 'a', name: 'A', monitors: ['DP-1'], zones: [{ kind: 'quick', slot }] })
const rect = (zone) => ({ id: 'a', name: 'A', monitors: ['DP-1'], zones: [zone] })

test('valid: the FORK-SPEC example parses with no errors and is returned as parsed', () => {
    const result = Logic.parseLayoutsJson(validJson)
    assert.deepEqual(result.errors, [])
    assert.deepEqual(result.layouts, JSON.parse(validJson).layouts)
})

test('valid: all eight quick slots, "*" monitors, and a rect on the 100% boundary', () => {
    const slots = ['left', 'right', 'top', 'bottom', 'topLeft', 'topRight', 'bottomLeft', 'bottomRight']
    const result = Logic.parseLayoutsJson(JSON.stringify({ layouts: [
        { id: 'all-slots', name: 'All', monitors: ['*'],
            zones: slots.map((slot) => ({ kind: 'quick', slot })) },
        { id: 'full', name: 'Full', monitors: ['DP-1'],
            zones: [{ kind: 'rect', x: 0, y: 0, w: 100, h: 100 }] }
    ] }))
    assert.deepEqual(result.errors, [])
    assert.equal(result.layouts.length, 2)
})

test('invalid slot: a quick zone with an unknown slot returns no layouts and an error', () => {
    for (const slot of ['middle', 'center', 'Left', '', 42]) {
        const result = Logic.parseLayoutsJson(oneLayout(quick(slot)))
        assert.deepEqual(result.layouts, [], String(slot))
        assert.ok(result.errors.length > 0, String(slot))
        assert.match(result.errors.join(' '), /slot/, String(slot))
    }
})

test('out-of-range rect: negative origin, non-positive size, and overflow past 100 all fail', () => {
    const bad = [
        { kind: 'rect', x: -1, y: 0, w: 50, h: 50 },
        { kind: 'rect', x: 0, y: -1, w: 50, h: 50 },
        { kind: 'rect', x: 0, y: 0, w: 0, h: 50 },
        { kind: 'rect', x: 0, y: 0, w: 50, h: 0 },
        { kind: 'rect', x: 60, y: 0, w: 41, h: 50 },
        { kind: 'rect', x: 0, y: 60, w: 50, h: 41 },
        { kind: 'rect', x: 0, y: 0, w: '50', h: 50 }
    ]
    for (const zone of bad) {
        const result = Logic.parseLayoutsJson(oneLayout(rect(zone)))
        assert.deepEqual(result.layouts, [], JSON.stringify(zone))
        assert.ok(result.errors.length > 0, JSON.stringify(zone))
    }
    // The boundary itself is valid.
    assert.deepEqual(Logic.parseLayoutsJson(oneLayout(rect({ kind: 'rect', x: 50, y: 50, w: 50, h: 50 }))).errors, [])
})

test('duplicate id: two layouts with the same id fail as a whole', () => {
    const result = Logic.parseLayoutsJson(JSON.stringify({ layouts: [quick('left'), quick('right')] }))
    assert.deepEqual(result.layouts, [])
    assert.ok(result.errors.some((e) => /duplicate/i.test(e)))
})

test('empty zones and empty monitors fail', () => {
    const noZones = Logic.parseLayoutsJson(oneLayout({ id: 'a', name: 'A', monitors: ['DP-1'], zones: [] }))
    assert.deepEqual(noZones.layouts, [])
    assert.ok(noZones.errors.length > 0)
    const noMonitors = Logic.parseLayoutsJson(oneLayout({ id: 'a', name: 'A', monitors: [], zones: [{ kind: 'quick', slot: 'left' }] }))
    assert.deepEqual(noMonitors.layouts, [])
    assert.ok(noMonitors.errors.length > 0)
    const missingZones = Logic.parseLayoutsJson(oneLayout({ id: 'a', name: 'A', monitors: ['DP-1'] }))
    assert.deepEqual(missingZones.layouts, [])
    assert.ok(missingZones.errors.length > 0)
})

test('unknown kind and missing id/name fail', () => {
    const badKind = Logic.parseLayoutsJson(oneLayout({ id: 'a', name: 'A', monitors: ['DP-1'], zones: [{ kind: 'half' }] }))
    assert.deepEqual(badKind.layouts, [])
    assert.ok(badKind.errors.length > 0)
    const noId = Logic.parseLayoutsJson(oneLayout({ name: 'A', monitors: ['DP-1'], zones: [{ kind: 'quick', slot: 'left' }] }))
    assert.deepEqual(noId.layouts, [])
    assert.ok(noId.errors.length > 0)
})

test('fallback behavior: bad JSON returns {layouts: [], errors: [...]} and never throws', () => {
    for (const text of ['{not json', '', '[]', '{}', '{"layouts": []}', '{"layouts": "nope"}', 'null']) {
        const result = Logic.parseLayoutsJson(text)
        assert.deepEqual(result.layouts, [], text)
        assert.ok(result.errors.length > 0, text)
    }
    assert.deepEqual(Logic.parseLayoutsJson(null).layouts, [])
    assert.ok(Logic.parseLayoutsJson(null).errors.length > 0)
    assert.deepEqual(Logic.parseLayoutsJson(undefined).layouts, [])
    // One bad layout poisons the whole file (fallback, not partial use).
    const mixed = Logic.parseLayoutsJson(JSON.stringify({ layouts: [quick('left'), quick('nope')] }))
    assert.deepEqual(mixed.layouts, [])
    assert.ok(mixed.errors.length > 0)
})

test('layoutForScreen: named screens plus "*" layouts, in file order', () => {
    const { layouts } = Logic.parseLayoutsJson(validJson)
    assert.deepEqual(Logic.layoutForScreen(layouts, 'DP-1').map((l) => l.id), ['dp1-standard', 'all'])
    assert.deepEqual(Logic.layoutForScreen(layouts, 'DP-2').map((l) => l.id), ['dp2-rows', 'all'])
    assert.deepEqual(Logic.layoutForScreen(layouts, 'HDMI-A-1').map((l) => l.id), ['all'])
    assert.deepEqual(Logic.layoutForScreen([], 'DP-1'), [])
    assert.deepEqual(Logic.layoutForScreen(null, 'DP-1'), [])
    assert.deepEqual(Logic.layoutForScreen(layouts, undefined).map((l) => l.id), ['all'])
})

test('jsonCardsForScreen: quick and rect layouts become cards', () => {
    const parsed = Logic.parseLayoutsJson(validJson)
    assert.deepEqual(Logic.jsonCardsForScreen(parsed.layouts, 'DP-1'),
        [{ id: 'dp1-standard', zones: [{ id: 'left', kind: 'quick', icon: '' }, { id: 'right', kind: 'quick', icon: 'left' }] },
         { id: 'all', zones: [{ id: 'topLeft', kind: 'quick', icon: '' }] }])
    assert.deepEqual(Logic.jsonCardsForScreen(parsed.layouts, 'DP-2'),
        [{ id: 'dp2-rows', zones: [
            { id: 'rect0', kind: 'rect', frac: { fx: 0, fy: 0, fw: 1, fh: 0.33 }, icon: '1' },
            { id: 'rect1', kind: 'rect', frac: { fx: 0, fy: 0.33, fw: 1, fh: 0.33 }, icon: '2' },
            { id: 'rect2', kind: 'rect', frac: { fx: 0, fy: 0.66, fw: 1, fh: 0.34 }, icon: '3' }] },
         { id: 'all', zones: [{ id: 'topLeft', kind: 'quick', icon: '' }] }])
    assert.deepEqual(Logic.jsonCardsForScreen(parsed.layouts, 'HDMI-A-1'),
        [{ id: 'all', zones: [{ id: 'topLeft', kind: 'quick', icon: '' }] }])
})

test('jsonCardsForScreen: wildcard layouts match every screen', () => {
    const parsed = Logic.parseLayoutsJson(JSON.stringify({ layouts: [
        { id: 'all', name: 'All', monitors: ['*'],
          zones: [{ kind: 'quick', slot: 'left' }, { kind: 'quick', slot: 'right' }] }]}))
    assert.deepEqual(Logic.jsonCardsForScreen(parsed.layouts, 'DP-2'),
        [{ id: 'all', zones: [{ id: 'left', kind: 'quick', icon: '' }, { id: 'right', kind: 'quick', icon: '' }] }])
})
