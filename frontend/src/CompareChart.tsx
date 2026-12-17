import { type KeyboardEvent, type PointerEvent, useState } from 'react'
import { motion } from 'motion/react'
import { curve, line } from './curve'
import { capital, dayLabel, daysBetween, isRising, number, showDate, useWidth } from './format'
import type { PastEvent, Reading, Trend } from './types'

const HEIGHT = 350
const PAD = { top: 40, right: 26, bottom: 36, left: 46 }

const byDay = (readings: Reading[]) =>
  readings.map((r) => ({ ...r, day: daysBetween(readings[0].date, r.date) }))

// Today's readings over the ones that led to the past event. Both lines start on
// their own first day, so the same day of each stay sits at the same place. Up to
// today the past line is faint. After today it shows what happened next.
export default function CompareChart({ trend, event }: { trend: Trend; event: PastEvent }) {
  const [ref, measured] = useWidth(600)
  const [day, setDay] = useState<number | null>(null)
  const width = Math.max(measured, 260)
  const { low, high, unit, test } = trend
  const now = byDay(trend.now)
  const past = byDay(trend.past)

  const all = [...now, ...past]
  const lastDay = Math.max(...all.map((p) => p.day))
  const values = [...all.map((p) => p.value), low, high]
  const space = (Math.max(...values) - Math.min(...values)) * 0.14
  const bottom = Math.min(...values) - space
  const top = Math.max(...values) + space
  const right = width - PAD.right
  const floor = HEIGHT - PAD.bottom
  const x = (d: number) => PAD.left + 14 + (d / lastDay) * (right - PAD.left - 28)
  const y = (v: number) => PAD.top + ((top - v) / (top - bottom)) * (floor - PAD.top)
  const place = (p: { day: number; value: number }) => ({ x: x(p.day), y: y(p.value) })

  const nowPoints = now.map(place)
  const pastPoints = past.map(place)
  const pastPieces = curve(pastPoints)
  const today = now.at(-1)!
  // Where the past line leaves today behind. Zero means it never does.
  const split = past.findLastIndex((p) => p.day <= today.day)
  const goesOn = split >= 0 && split < past.length - 1
  const marked = past.find((p) => p.date === event.date) ?? past.at(-1)!
  const worse = marked.value > today.value // the past went up from here, not down
  const rising = isRising(trend.now)
  const room = x(marked.day) - x(today.day)
  const label = marked.date === event.date ? capital(event.what_happened) : 'Last time'
  const zoneAtEnd = right - x(today.day) < 200 // no room for its title on the right
  // If the past line has already left today's, today's number goes on the other side.
  const [from, to] = [past[split], past[split + 1]]
  const pastToday = goesOn
    ? from.value + ((to.value - from.value) * (today.day - from.day)) / (to.day - from.day) : today.value
  const apart = Math.abs(y(pastToday) - y(today.value)) > 8
  const below = apart ? pastToday > today.value : !rising
  const nowLine = line(nowPoints)

  const known = [...new Set(all.map((p) => p.day))].sort((a, b) => a - b)
  const move = (e: PointerEvent<SVGSVGElement>) => {
    const at = e.clientX - e.currentTarget.getBoundingClientRect().left
    setDay(known.reduce((a, b) => (Math.abs(x(b) - at) < Math.abs(x(a) - at) ? b : a)))
  }
  const press = (e: KeyboardEvent) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]
    if (!step) return
    e.preventDefault()
    const at = day === null ? (step > 0 ? 0 : known.length - 1) : known.indexOf(day) + step
    setDay(known[Math.min(Math.max(at, 0), known.length - 1)])
  }

  return (
    <figure className="compare">
      <figcaption>{capital(test)} <span>{unit}</span></figcaption>
      <ul className="legend">
        <li><i className="key now" />This stay, from {showDate(trend.now[0].date)}</li>
        <li><i className="key past" />Last time, from {showDate(trend.past[0].date)}</li>
      </ul>
      <div className="plot" ref={ref}>
        <svg width={width} height={HEIGHT} tabIndex={0} role="img"
          aria-label={`${test}. This stay: ${now.map((r) => r.value).join(', ')}. `
            + `Last time: ${past.map((r) => r.value).join(', ')}, ending in ${event.what_happened}. `
            + 'Use the arrow keys to read each day.'}
          onPointerMove={move} onPointerLeave={() => setDay(null)}
          onKeyDown={press} onBlur={() => setDay(null)}>
          <defs>
            <linearGradient id="now-fade" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0" className="fade-now" /><stop offset="1" className="fade-none" />
            </linearGradient>
            <linearGradient id="next-fade" x1="0" x2="1" y1="0" y2="0">
              <stop offset="0" className="fade-past" /><stop offset="1" className="fade-none" />
            </linearGradient>
          </defs>

          {goesOn && (
            <motion.g initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.75, duration: 0.5 }}>
              <rect x={x(today.day)} y={PAD.top} width={right - x(today.day)} height={floor - PAD.top} fill="url(#next-fade)" />
              <text className="zone" x={zoneAtEnd ? right : x(today.day) + 12} y={PAD.top - 14}
                textAnchor={zoneAtEnd ? 'end' : 'start'}>What happened next last time</text>
            </motion.g>
          )}
          <rect className="range" x={PAD.left} width={right - PAD.left} y={y(high)} height={y(low) - y(high)} rx="3" />
          {[high, low].map((limit) => (
            <g key={limit}>
              <line className="limit-line" x1={PAD.left} x2={right} y1={y(limit)} y2={y(limit)} />
              <text className="tick" x={PAD.left - 9} y={y(limit) + 4.5} textAnchor="end">{number(limit)}</text>
            </g>
          ))}
          <text className="tick" x={PAD.left + 10} y={rising ? y(high) + 19 : y(low) - 10}>
            Normal range
          </text>
          {Array.from({ length: lastDay + 1 }, (_, d) => (
            <text key={d} className={`tick ${d === today.day ? 'strong' : ''}`} x={x(d)} y={HEIGHT - 10} textAnchor="middle">
              {d === today.day ? dayLabel(today.date) : `Day ${d}`}
            </text>
          ))}
          <line className="today" x1={x(today.day)} x2={x(today.day)} y1={PAD.top} y2={floor} />
          {day !== null && <line className="cross" x1={x(day)} x2={x(day)} y1={PAD.top} y2={floor} />}

          <path className="past-line faint" d={line(pastPoints, pastPieces.slice(0, goesOn ? split : undefined))} />
          {goesOn && (
            <motion.path className="past-line" d={line(pastPoints, pastPieces, split)}
              initial={{ pathLength: 0 }} animate={{ pathLength: 1 }}
              transition={{ duration: 0.9, delay: 0.85, ease: [0.5, 0, 0.2, 1] }} />
          )}
          <motion.path d={`${nowLine}L${nowPoints.at(-1)!.x},${floor}L${nowPoints[0].x},${floor}Z`} fill="url(#now-fade)"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.6, delay: 0.5 }} />
          <motion.path className="now-line" d={nowLine} initial={{ pathLength: 0 }} animate={{ pathLength: 1 }}
            transition={{ duration: 0.7, delay: 0.1, ease: 'easeInOut' }} />

          {now.map((p) => <circle key={p.day} className="now-dot" cx={x(p.day)} cy={y(p.value)} r={p === today ? 6.5 : 3.5} />)}
          <text className="end" x={x(today.day) - 12} y={y(today.value) + (below ? 32 : -16)} textAnchor="end">
            {number(today.value)}
          </text>
          <motion.g initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }}
            transition={{ type: 'spring', duration: 0.5, bounce: 0.35, delay: 1.65 }}>
            <circle className="past-halo" cx={x(marked.day)} cy={y(marked.value)} r="13" />
            <circle className="past-dot" cx={x(marked.day)} cy={y(marked.value)} r="6.5" />
            <text className="end" x={x(marked.day) - 22} y={y(marked.value) + (worse ? 8 : 11)} textAnchor="end">
              {number(marked.value)}
            </text>
            {room > label.length * 6.9 + 30 && (
              <text className="event-name" x={x(marked.day) - 22} y={y(marked.value) + (worse ? -18 : 30)} textAnchor="end">
                {label}
              </text>
            )}
          </motion.g>
        </svg>
        {day !== null && (
          <div className="tip" style={{ left: Math.min(Math.max(x(day), 80), width - 80) }}>
            <span>Day {day}</span>
            {[{ key: 'now', points: now }, { key: 'past', points: past }].map(({ key, points }) => {
              const p = points.find((point) => point.day === day)
              return p && (
                <div key={key}>
                  <i className={`key ${key}`} /><strong>{number(p.value)}</strong> {showDate(p.date, 'short')}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </figure>
  )
}
