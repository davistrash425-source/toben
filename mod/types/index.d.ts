export type Phase = 'idle' | 'starting' | 'routing' | 'error'

export type Routed = {
  tier: number
  model: string
  confidence: number
  /** P(tier 1..4), from the router. */
  tier_probs?: number[]
  /** Field name -> expected score, 1.0 to 5.0. */
  fields?: Record<string, number>
}

export type Card = {
  /** Auto: route every prompt sent. */
  enabled: boolean
  phase: Phase
  /** A short line on the card: progress or an error. */
  note: string
  last: Routed | null
  /** The card shows the last route's details. */
  expanded?: boolean
}

declare module 'claude-code' {
  interface PluginState {
    toben: { card: Card }
  }
}
