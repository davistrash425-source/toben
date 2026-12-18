import { expect, test } from 'claude-code/testing'

const ABOVE = {
  plugin: 'toben',
  component: 'AbovePrompt',
  requestId: 'above',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 12,
    bodyColumns: 80,
    scroll: { offset: 0, bodyRows: 20 },
    view: {},
  },
} as const

test('the card has Route and Auto buttons, on both surfaces', async ($, on) => {
  // No router in the test: starting it fails, which the card shows as an error.
  on('prompt.read', () => ({ value: { text: '', cursor: 0 } }))
  on('session.model', () => ({ value: 'claude-opus-5-5' }))
  on('process.open', () => {
    throw new Error('no router in tests')
  })

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...ABOVE, requestId: `above-${surface}`, surface })
    expect(await ui.find({ type: 'Text', text: /then (press )?Route/ })).toBeDefined() // the card state carries over between surfaces

    await ui.press({ plugin: 'toben', key: 'toggle' })
    expect(await ui.find({ type: 'Text', text: /Auto routes|routing|could not start/ })).toBeDefined()

    await ui.press({ plugin: 'toben', key: 'toggle' })
    // Route with an empty prompt box asks for a prompt first.
    await ui.press({ plugin: 'toben', key: 'route' })
    expect(await ui.find({ type: 'Text', text: /Type a prompt first/ })).toBeDefined()
    await ui.unmount()
  }
})

test('after a route, Details expands the card with tier chances and scores', async ($, on) => {
  on('session.model', () => ({ value: 'claude-opus-5-5' }))
  // A tiny state store standing in for the engine's, seeded with a finished route.
  let stored: any = {
    enabled: false,
    phase: 'idle',
    note: '',
    last: {
      tier: 1,
      model: 'haiku',
      confidence: 0.96,
      tier_probs: [0.96, 0.04, 0, 0],
      fields: { scope: 1.2, risk: 1.1, difficulty: 1.4 },
    },
  }
  let version = 1
  on('state.get', () => ({ value: { value: stored, version } }))
  on('state.set', (_: any, e: any) => {
    stored = e.value
    version += 1
    return { value: { isSet: true as const, version } }
  })
  const ui = await $.ui.mount({ ...ABOVE, requestId: 'above-details', surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /^tier 1$/ })).toBeUndefined()
  await ui.press({ plugin: 'toben', key: 'details' })
  await ui.redraw() // the stand-in store above does not signal a redraw itself
  expect(await ui.find({ type: 'Text', text: /^tier 1$/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /96%/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /scope/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /^1\.2$/ })).toBeDefined()
  // Every column fits the card: at 80 columns, the tiers and one column of scores.
  const columns = (await ui.findAll({ type: 'Box' })).filter((b: any) => String(b.key ?? '').match(/^c\d$/))
  expect(columns.length).toBe(2)
  // Hide collapses it again.
  await ui.press({ plugin: 'toben', key: 'details' })
  await ui.redraw()
  expect(await ui.find({ type: 'Text', text: /^tier 1$/ })).toBeUndefined()
  await ui.unmount()
})

test('a new session draws the card before its first message', async ($, on) => {
  // Before the first turn the session's model may not be known yet.
  on('session.model', () => {
    throw new Error('no model before the first turn')
  })
  const ui = await $.ui.mount({ ...ABOVE, requestId: 'above-new', surface: 'desktop' })
  expect(await ui.find({ type: 'Button', label: 'Route' })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /then Route/ })).toBeDefined()
  await ui.unmount()
})
