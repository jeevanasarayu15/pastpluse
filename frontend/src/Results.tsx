import type { CSSProperties } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import {
  ArrowDownRight, ArrowUpRight, CircleCheck, History, OctagonAlert, TriangleAlert,
} from 'lucide-react'
import { line } from './curve'
import SystemIcon from './SystemIcon'
import { capital, daysBetween, isRising, number, showDate } from './format'
import type { Alert, Result } from './types'

const W = 104
const H = 36

export type Level = 'good' | 'watch' | 'bad'

// The colour always comes with an icon and a word, for anyone who cannot tell
// green, orange and red apart.
function signal(row: Result, matched: Set<string>): { level: Level; text: string; Icon: typeof CircleCheck } {
  const value = row.readings.at(-1)!.value
  if (!row.in_range) return { level: 'bad', text: value > row.high ? 'High' : 'Low', Icon: OctagonAlert }
  if (matched.has(row.name)) return { level: 'watch', text: 'Like last time', Icon: History }
  if (row.near_limit) return { level: 'watch', text: 'Near limit', Icon: TriangleAlert }
  return { level: 'good', text: 'In range', Icon: CircleCheck }
}

const LEVELS: { level: Level; text: string; Icon: typeof CircleCheck }[] = [
  { level: 'bad', text: 'out of range', Icon: OctagonAlert },
  { level: 'watch', text: 'to watch', Icon: TriangleAlert },
  { level: 'good', text: 'in range', Icon: CircleCheck },
]

// A small trace of this stay, between two thin lines that mark the normal range.
function Trace({ row, order }: { row: Result; order: number }) {
  const last = row.readings.at(-1)!
  const recent = row.readings.filter((r) => daysBetween(r.date, last.date) <= 14)
  const values = [...recent.map((r) => r.value), row.low, row.high]
  const bottom = Math.min(...values)
  const size = Math.max(...values) - bottom
  const y = (v: number) => 5 + (1 - (v - bottom) / size) * (H - 10)
  const points = recent.map((r, i) => ({
    x: recent.length === 1 ? W - 8 : 2 + (i / (recent.length - 1)) * (W - 10), y: y(r.value),
  }))
  const end = { cx: points.at(-1)!.x, cy: points.at(-1)!.y }
  const path = line(points)
  const delay = 0.15 + order * 0.03
  return (
    <svg className="trace" width={W} height={H} viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
      <defs>
        <linearGradient id={`trace-${order}`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="currentColor" stopOpacity="0.28" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path className="edge" d={`M0,${y(row.high)}H${W}M0,${y(row.low)}H${W}`} />
      <motion.path key={`area ${recent.length} ${last.value}`} d={`${path}L${end.cx},${H}L${points[0].x},${H}Z`}
        fill={`url(#trace-${order})`} initial={{ opacity: 0 }} animate={{ opacity: 1 }}
        transition={{ duration: 0.5, delay: delay + 0.3 }} />
      <motion.path key={`line ${recent.length} ${last.value}`} className="stroke" d={path}
        initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.6, delay, ease: 'easeOut' }} />
      <circle className="pulse" {...end} r="4" />
      <motion.circle className="tip-dot" {...end} r="4" initial={{ scale: 0 }} animate={{ scale: 1 }}
        transition={{ type: 'spring', duration: 0.4, bounce: 0.4, delay: delay + 0.45 }} />
    </svg>
  )
}

// Gives every result its colour. Pass no alerts to see it without memory.
export function readSignals(results: Result[], alerts: Alert[]) {
  const matched = new Set(alerts.filter((a) => a.kind === 'memory').flatMap((a) => a.tests))
  return results.map((row, order) => ({ row, order, ...signal(row, matched) }))
}

type Signals = ReturnType<typeof readSignals>

// The three lights. Choosing one highlights its results below.
export function Lights({ signals, only, onOnly }: {
  signals: Signals; only: Level | null; onOnly: (level: Level | null) => void
}) {
  return (
    <div className="lights" role="group" aria-label="Highlight results">
      {LEVELS.map(({ level, text, Icon }) => {
        const count = signals.filter((r) => r.level === level).length
        return (
          <button key={level} className={`light ${level}`} disabled={!count} aria-pressed={only === level}
            onClick={() => {
              onOnly(only === level ? null : level)
              if (only !== level) document.getElementById('results')?.scrollIntoView({ block: 'nearest' })
            }}>
            <Icon size={20} aria-hidden="true" />
            <span className="count">
              <AnimatePresence mode="popLayout" initial={false}>
                <motion.strong key={count} initial={{ y: 14, opacity: 0 }} animate={{ y: 0, opacity: 1 }}
                  exit={{ y: -14, opacity: 0 }} transition={{ duration: 0.25 }}>{count}</motion.strong>
              </AnimatePresence>
            </span>
            {text}
          </button>
        )
      })}
    </div>
  )
}

// Every result as one light, in the same order as the cards below. When memory is
// switched on, the new colours run along it like a wave.
export function Strip({ signals, only }: { signals: Signals; only: Level | null }) {
  return (
    <div className="strip" aria-hidden="true">
      {signals.map(({ row, level, text }, i) => (
        <span key={row.name} title={`${capital(row.name)}: ${text.toLowerCase()}`}
          className={`${level} ${only && only !== level ? 'dim' : ''} ${i && signals[i - 1].row.system !== row.system ? 'gap' : ''}`}
          style={{ '--order': i } as CSSProperties} />
      ))}
    </div>
  )
}

export default function Results({ signals, only }: { signals: Signals; only: Level | null }) {
  if (!signals.length) return <p className="empty">No results yet. Add today’s to begin.</p>
  const systems = [...new Set(signals.map(({ row }) => row.system))]
  return (
    <section id="results" className="results" aria-label="Results">
      {systems.map((system) => (
        <div key={system} className="card">
          <h3><SystemIcon system={system} size={18} />{capital(system)}</h3>
          <table aria-label={capital(system)}>
          <tbody>
            {signals.filter(({ row }) => row.system === system).map(({ row, order, level, text, Icon }) => {
              const last = row.readings.at(-1)!
              const Arrow = row.drift.length ? (isRising(row.drift) ? ArrowUpRight : ArrowDownRight) : null
              return (
                <tr key={row.name} className={`${level} ${only && only !== level ? 'dim' : ''}`}
                  title={`Latest reading ${showDate(last.date)}`}>
                  <th scope="row">
                    {capital(row.name)}
                    <small>{number(row.low)} to {number(row.high)} {row.unit}</small>
                  </th>
                  <td className="trace-cell"><Trace row={row} order={order} /></td>
                  <td className="value">
                    <strong>{number(last.value)}</strong>
                    {Arrow && <Arrow size={18} aria-label={isRising(row.drift) ? 'Rising' : 'Falling'} />}
                  </td>
                  <td className="state-cell"><span><Icon size={16} aria-hidden="true" />{text}</span></td>
                </tr>
              )
            })}
          </tbody>
          </table>
        </div>
      ))}
    </section>
  )
}
