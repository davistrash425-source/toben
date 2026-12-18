// toben: a card above the message box. Route picks a model for the prompt you typed; Auto routes every prompt you send; then every prompt you
// send is routed by the local router (`toben serve-stdio`, one JSON object per line) to the
// cheapest model that can do it, and that turn's requests use the routed model
// (`turn.step`). Picking "toben" as the model (terminal: ANTHROPIC_CUSTOM_MODEL_OPTION=toben)
// works too. Nothing leaves the computer: the router runs as a child process.
import { atom, read, update } from 'claude-code'
import type { Child, Register } from 'claude-code'

import type { Card, Routed } from '../types'

const card = atom({ plugin: 'toben', key: 'card' } as const, {
  enabled: false,
  phase: 'idle',
  note: '',
  last: null,
} as Card)

type Reply = { ok: boolean; result?: Routed; error?: string }
type Message = Reply & { event?: string; text?: string; id?: number }

const PICKER_NAME = 'toben'
const FALLBACK_MODEL = 'sonnet' // used when routing fails, so the turn still runs

// The router child lives for the session, or until this module reloads.
const router = {
  command: 'toben',
  child: null as Child | null,
  ready: null as Promise<void> | null,
  onReady: null as null | ((error?: Error) => void),
  nextId: 1,
  pending: new Map<number, (reply: Reply) => void>(),
  // The model chosen for the turn in progress; applied to each of its requests.
  turnModel: null as string | null,
  // Set by the Route button: the model for the next prompt that is sent.
  pinned: null as string | null,
  warmed: false,
}

async function setCard($: any, patch: Partial<Card>) {
  await update($, card, c => ({ ...c, ...patch }))
}

function settleStart(error?: Error) {
  const done = router.onReady
  router.onReady = null
  if (done) done(error)
}

// One line from the router: a status, ready, fatal, or an answer to a request.
async function onLine($: any, line: string) {
  let msg: Message
  try {
    msg = JSON.parse(line)
  } catch {
    return
  }
  if (msg.event === 'status') await setCard($, { note: msg.text ?? '' })
  else if (msg.event === 'ready') settleStart()
  else if (msg.event === 'fatal') settleStart(new Error(msg.text ?? 'the router failed to start'))
  else if (typeof msg.id === 'number' && router.pending.has(msg.id)) {
    router.pending.get(msg.id)!(msg)
    router.pending.delete(msg.id)
  }
}

// Reads the child's stdout until it exits, splitting it into lines.
async function readLoop($: any, token: Child) {
  let buffer = ''
  while (true) {
    let piece
    try {
      piece = await $.process.read({ token })
    } catch {
      break
    }
    if ('exit' in piece) break
    if (!('text' in piece) || piece.stream !== 'stdout') continue
    buffer += piece.text
    let newline
    while ((newline = buffer.indexOf('\n')) >= 0) {
      const line = buffer.slice(0, newline).trim()
      buffer = buffer.slice(newline + 1)
      if (line) await onLine($, line)
    }
  }
  // The child ended: fail what waits on it, and let the next prompt start a fresh one.
  router.child = null
  router.ready = null
  settleStart(new Error('the router stopped before it was ready'))
  for (const resolve of router.pending.values()) resolve({ ok: false, error: 'the router stopped' })
  router.pending.clear()
}

// Starts `toben serve-stdio` once; resolves when it says "ready".
async function start($: any) {
  if (router.ready) return router.ready
  const ready = new Promise<void>((resolve, reject) => {
    router.onReady = error => (error ? reject(error) : resolve())
  })
  router.ready = ready
  try {
    const opened = await $.process.open({ argv: [router.command, 'serve-stdio'] })
    router.child = opened.token
  } catch {
    router.ready = null
    router.onReady = null
    throw new Error(`could not start "${router.command}". Install it with: pip install toben`)
  }
  void readLoop($, router.child!)
  try {
    await ready
  } catch (e) {
    router.ready = null
    throw e
  }
}

// Warms the router in the background so the first prompt isn't slowed by the model load.
async function warm($: any) {
  await setCard($, { phase: 'starting', note: 'starting the router' })
  try {
    await start($)
    await setCard($, { phase: 'idle', note: '' })
  } catch (e) {
    await setCard($, { phase: 'error', note: e instanceof Error ? e.message : String(e) })
  }
}

async function ask($: any, text: string): Promise<Reply> {
  await start($)
  const id = router.nextId++
  const reply = new Promise<Reply>(resolve => router.pending.set(id, resolve))
  await $.process.send({ token: router.child!, text: JSON.stringify({ id, op: 'route', text }) + '\n' })
  return reply
}

// In a new session, before its first turn, the model may not be known yet and
// `$.session.model()` can fail: that must never keep the card from drawing.
async function isTobenModel($: any) {
  try {
    return String(await $.session.model()).toLowerCase() === PICKER_NAME
  } catch {
    return false
  }
}

// toben routes when the chip is on, or when "toben" is the session's model.
async function isActive($: any) {
  return (await read($, card)).enabled || (await isTobenModel($))
}

async function toggle($: any) {
  const { enabled } = await read($, card)
  router.turnModel = null
  await setCard($, { enabled: !enabled, phase: 'idle', note: '' })
  if (!enabled && !router.warmed) {
    router.warmed = true
    void warm($) // load the router now so the first prompt isn't slowed
  }
}

// Routes one prompt within `budgetMs`; returns the model, or null to keep the current one.
// Set when the router hasn't answered in time: not an error, just still loading.
const STILL_STARTING = 'router starting'

async function routePrompt($: any, text: string, budgetMs: number): Promise<string | null> {
  await setCard($, { phase: 'routing', note: '' })
  const timeout = $.clock
    .sleep(budgetMs)
    .then((): Reply => ({ ok: false, error: STILL_STARTING }))
  try {
    const reply = await Promise.race([ask($, text), timeout])
    if (reply.error === STILL_STARTING) {
      await setCard($, { phase: 'starting', note: 'router starting, press Route again in a moment' })
      return null
    }
    if (!reply.ok || !reply.result) throw new Error(reply.error ?? 'no answer from the router')
    await setCard($, { phase: 'idle', note: '', last: reply.result })
    return reply.result.model
  } catch (e) {
    const message = e instanceof Error ? e.message : String(e)
    await setCard($, { phase: 'error', note: message })
    $.ui.toast(`toben: ${message}; this turn used the current model`)
    return null
  }
}

// The Route button: route what is typed in the prompt box now; the next prompt sent uses it.
async function routeDraft($: any) {
  const { phase } = await read($, card)
  if (phase === 'starting' || phase === 'routing') return
  const { text } = await $.prompt.read()
  if (!text.trim()) {
    await setCard($, { phase: 'idle', note: 'Type a prompt first, then press Route.' })
    return
  }
  router.warmed = true
  // A press may take at most 10 s; the first one also has to start the router.
  const model = await routePrompt($, text, 8000)
  router.pinned = model
  if (model) await setCard($, { note: `routed to ${model}: your next prompt runs on it` })
}

async function toggleDetails($: any) {
  await update($, card, c => ({ ...c, expanded: !c.expanded }))
}

// Colours from the app's theme, so the card follows light and dark mode.
const TIER_COLOR: Record<number, string> = { 1: 'success', 2: 'suggestion', 3: 'warning', 4: 'error' }

// Low scores are easy (green), high ones hard (red).
function scoreColor(score: number) {
  return score < 2.5 ? 'success' : score < 3.5 ? 'warning' : 'error'
}

// A thin bar: `fraction` of `width` drawn as a coloured line, the rest as a faint one.
function Bar(Text: any, fraction: number, width: number, color: string) {
  const filled = Math.max(0, Math.min(width, Math.round(fraction * width)))
  return (
    <Text>
      <Text color={color}>{'━'.repeat(filled)}</Text>
      <Text color="subtle">{'─'.repeat(width - filled)}</Text>
    </Text>
  )
}

// Column widths of the details grid, in character cells.
const LABEL_W = 13
const BAR_W = 10
const FIGURE_W = 5
const COLUMN_W = LABEL_W + BAR_W + 1 + FIGURE_W
const COLUMN_GAP = 3

// One aligned row of the details grid: label, bar, figure, each in a fixed-width column.
function GridRow(Box: any, Text: any, key: string, label: string, bar: any, figure: string, bold = false) {
  return (
    <Box key={key} flexDirection="row">
      <Box width={LABEL_W}>
        <Text dimColor={!bold} bold={bold}>
          {label}
        </Text>
      </Box>
      <Box width={BAR_W + 1}>{bar}</Box>
      <Box width={FIGURE_W} justifyContent="flex-end">
        <Text bold={bold}>{figure}</Text>
      </Box>
    </Box>
  )
}

const LABELS: Record<string, string> = {
  scope: 'scope',
  ambiguity: 'ambiguity',
  investigation: 'investigation',
  reasoning_depth: 'reasoning',
  planning: 'planning',
  context_needed: 'context',
  domain_expertise: 'expertise',
  risk: 'risk',
  hard_to_verify: 'verify',
  scale: 'scale',
  difficulty: 'difficulty',
}

export const register: Register = (on, options) => {
  router.command = String(options?.command || 'toben')

  // Each prompt sent: use the model Route picked, else route it if toben is on.
  on('prompt.submit', async ($, e, next) => {
    try {
      if (!e.command && !e.isMeta && e.text.trim()) {
        if (router.pinned) {
          router.turnModel = router.pinned
          router.pinned = null
          await setCard($, { note: '' })
        } else if (await isActive($)) {
          const remaining = (next as any).budget?.remainingMs ?? 9000
          router.turnModel = await routePrompt($, e.text, Math.max(500, remaining - 1500))
        } else {
          router.turnModel = null
        }
      } else if (!e.isMeta) {
        router.turnModel = null
      }
    } catch {
      router.turnModel = null // never block a prompt because of toben
    }
    return next(e)
  })

  // The main loop's requests use the routed model. A request naming "toben" (the picker
  // entry, which is no real model) always gets a real one, subagents included.
  on('turn.step', async function* ($, e, next) {
    const namesToben = e.model.toLowerCase() === PICKER_NAME
    if (namesToben) return yield* next({ ...e, model: router.turnModel ?? FALLBACK_MODEL })
    if (router.turnModel && !e.agentId) return yield* next({ ...e, model: router.turnModel })
    return yield* next(e)
  })

  // The card above the message box: Route, Auto and Details, the last pick, and its details.
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const { Box, Button, Text } = $.ui.resolve(e)
    const c = await read($, card)
    const auto = c.enabled || (await isTobenModel($))

    // The status: what Route and the router report, whether or not Auto is on.
    let status = auto ? (
      <Text dimColor>Auto routes every prompt you send</Text>
    ) : (
      <Text dimColor>Type a prompt, then Route</Text>
    )
    if (c.phase === 'starting' || c.phase === 'routing') status = <Text color="claude">routing…</Text>
    else if (c.phase === 'error') status = <Text color="error">{c.note}</Text>
    else if (c.note) status = <Text dimColor>{c.note}</Text>
    else if (c.last) {
      status = (
        <Text>
          <Text dimColor>tier {c.last.tier} → </Text>
          <Text bold color={TIER_COLOR[c.last.tier] ?? 'text'}>
            {c.last.model}
          </Text>
          <Text dimColor> · {Math.round(c.last.confidence * 100)}% sure</Text>
        </Text>
      )
    }

    const header = (
      <Box key="header" flexDirection="row" gap={1} alignItems="center">
        <Text bold color="claude">
          toben
        </Text>
        <Box flexGrow={1}>{status}</Box>
        <Button key="route" label="Route" onPress={() => routeDraft($)} />
        <Button key="toggle" label={c.enabled ? 'Auto: on' : 'Auto: off'} onPress={() => toggle($)} />
        {c.last?.fields ? (
          <Button key="details" label={c.expanded ? 'Hide' : 'Details'} onPress={() => toggleDetails($)} />
        ) : null}
      </Box>
    )

    const rows: any[] = [header]
    if (c.expanded && c.last?.fields) {
      const last = c.last
      // As many columns as fit the card's width: the four tier chances in the first, the 11
      // scores spread evenly over the rest (one column under the tiers if only one fits).
      const inner = (e.props.bodyColumns ?? 80) - 4 // border and padding
      const fit = Math.max(1, Math.floor((inner + COLUMN_GAP) / (COLUMN_W + COLUMN_GAP)))
      const tierRows = (last.tier_probs ?? []).map((p, i) =>
        GridRow(
          Box,
          Text,
          `t${i}`,
          `tier ${i + 1}`,
          Bar(Text, p, BAR_W, TIER_COLOR[i + 1] ?? 'text'),
          `${Math.round(p * 100)}%`,
          i + 1 === last.tier,
        ),
      )
      const fieldRows = Object.entries(last.fields!).map(([name, score]) =>
        GridRow(Box, Text, `f-${name}`, LABELS[name] ?? name, Bar(Text, (score - 1) / 4, BAR_W, scoreColor(score)), score.toFixed(1)),
      )
      const columns: any[][] = []
      if (fit === 1) {
        columns.push([...tierRows, ...fieldRows])
      } else {
        columns.push(tierRows)
        const perColumn = Math.ceil(fieldRows.length / (fit - 1))
        for (let i = 0; i < fieldRows.length; i += perColumn) columns.push(fieldRows.slice(i, i + perColumn))
      }
      rows.push(
        <Box key="details" flexDirection="row" columnGap={COLUMN_GAP} marginTop={1}>
          {columns.map((col, i) => (
            <Box key={`c${i}`} flexDirection="column">
              {col}
            </Box>
          ))}
        </Box>,
      )
    }

    return (
      <Box flexDirection="column" borderStyle="round" borderColor="promptBorder" paddingX={1}>
        {rows}
      </Box>
    )
  })
}
