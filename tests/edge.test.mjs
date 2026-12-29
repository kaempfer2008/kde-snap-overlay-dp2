// Phase 4: edgeProximity / edgeRect in main.js.
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import test from 'node:test'
import assert from 'node:assert/strict'

const ROOT = process.env.KSO_ROOT || fileURLToPath(new URL('..', import.meta.url))
const Logic = new Function(readFileSync(ROOT + '/contents/code/main.js', 'utf8')
    .replace(/^\s*\.pragma library.*$/m, '') +
    '\nreturn { edgeProximity, edgeRect }')()

const area = { x: 0, y: 0, width: 1920, height: 1080 }

test('edges: left/right/bottom, corner precedence, top never returned', () => {
    assert.equal(Logic.edgeProximity({ x: 10, y: 500 }, area, 20), 'left')
    assert.equal(Logic.edgeProximity({ x: 1910, y: 500 }, area, 20), 'right')
    assert.equal(Logic.edgeProximity({ x: 960, y: 1070 }, area, 20), 'bottom')
    assert.equal(Logic.edgeProximity({ x: 10, y: 10 }, area, 20), 'topLeft')
    assert.equal(Logic.edgeProximity({ x: 1910, y: 10 }, area, 20), 'topRight')
    assert.equal(Logic.edgeProximity({ x: 10, y: 1070 }, area, 20), 'bottomLeft')
    assert.equal(Logic.edgeProximity({ x: 1910, y: 1070 }, area, 20), 'bottomRight')
    assert.equal(Logic.edgeProximity({ x: 960, y: 10 }, area, 20), '')
    assert.equal(Logic.edgeProximity({ x: 960, y: 540 }, area, 20), '')
    assert.equal(Logic.edgeProximity({ x: 10, y: 500 }, area, 0), '')
})

test('edgeRect: half for edges, quarter for corners, null for empty', () => {
    assert.deepEqual(Logic.edgeRect('left', area), { x: 0, y: 0, width: 960, height: 1080 })
    assert.deepEqual(Logic.edgeRect('right', area), { x: 960, y: 0, width: 960, height: 1080 })
    assert.deepEqual(Logic.edgeRect('bottom', area), { x: 0, y: 540, width: 1920, height: 540 })
    assert.deepEqual(Logic.edgeRect('topLeft', area), { x: 0, y: 0, width: 960, height: 540 })
    assert.deepEqual(Logic.edgeRect('bottomRight', area), { x: 960, y: 540, width: 960, height: 540 })
    assert.equal(Logic.edgeRect('', area), null)
    assert.equal(Logic.edgeRect('top', area), null)
})
