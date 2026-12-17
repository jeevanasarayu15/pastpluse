import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw, X } from 'lucide-react'
import { curve, line } from './curve'
import { capital, list, showDate, useWidth } from './format'
import type { Lesson } from './types'

const PAUSE = 2100 // milliseconds on each step
const TOP = 24
const FLOOR = 92
const SIDE = 34

interface Props {
  steps: Lesson[]
  at: number
  onStep: (at: number) => void
  onClose: () => void
}

// Replays how the agent's memory of this patient grew. The curve counts the past
// problems it knew about after each record.
export default function Replay({ steps, at, onStep, onClose }: Props) {
  const [ref, measured] = useWidth(900)
  const [playing, setPlaying] = useState(true)
  const last = steps.length - 1
  const step = steps[at]
  const width = Math.max(measured, 260)
  const most = Math.max(1, ...steps.map((s) => s.past_events.length))
  const points = steps.map((s, i) => ({
    x: last ? SIDE + (i / last) * (width - 2 * SIDE) : width / 2,
    y: FLOOR - (s.past_events.length / most) * (FLOOR - TOP),
  }))
  const pieces = curve(points)
  const here = points[at]
  const running = playing && at < last

  useEffect(() => {
    if (!running) return
    const timer = setTimeout(() => onStep(at + 1), PAUSE)
    return () => clearTimeout(timer)
  }, [running, at, onStep])

  const jump = (to: number) => {
    setPlaying(false)
    onStep(Math.min(Math.max(to, 0), last))
  }
  const toggle = () => {
    if (at === last) onStep(0)
    setPlaying(!running)
  }
  const PlayIcon = running ? Pause : at === last ? RotateCcw : Play

  return (
    <section className="replay" aria-label="Replay of how the memory grew">
      <header>
        <p><strong>How the memory of this patient grew</strong><br />These results never change. Only what the agent remembers does.</p>
        <div className="controls">
          <button className="icon" aria-label="Previous record" disabled={at === 0} onClick={() => jump(at - 1)}><ChevronLeft size={19} /></button>
          <button className="primary" onClick={toggle}>
            <PlayIcon size={17} />{running ? 'Pause' : at === last ? 'Play again' : 'Play'}
          </button>
          <button className="icon" aria-label="Next record" disabled={at === last} onClick={() => jump(at + 1)}><ChevronRight size={19} /></button>
          <button className="icon ghost" aria-label="Close the replay" onClick={onClose}><X size={19} /></button>
        </div>
      </header>

      <p className="growth-title">Past problems it remembers</p>
      <div className="growth" ref={ref}>
        <svg width={width} height={FLOOR + 14} aria-hidden="true">
          <defs>
            <linearGradient id="growth-fade" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0" className="fade-past" /><stop offset="1" className="fade-none" />
            </linearGradient>
            <clipPath id="growth-known">
              <motion.rect x="0" y="0" height={FLOOR + 14} initial={false} animate={{ width: here.x }}
                transition={{ duration: 0.7, ease: [0.4, 0, 0.2, 1] }} />
            </clipPath>
          </defs>
          <path className="growth-line ahead" d={line(points, pieces)} />
          <g clipPath="url(#growth-known)">
            <path d={`${line(points, pieces)}L${points[last].x},${FLOOR}L${points[0].x},${FLOOR}Z`} fill="url(#growth-fade)" />
            <path className="growth-line" d={line(points, pieces)} />
          </g>
        </svg>
        <ol>
          {steps.map((s, i) => (
            <li key={i} style={{ left: points[i].x }}>
              <button className={`${i <= at ? 'known' : ''} ${i === at ? 'here' : ''}`} style={{ top: points[i].y }}
                aria-current={i === at ? 'step' : undefined} onClick={() => jump(i)}
                aria-label={s.record ? `${showDate(s.record.date)}, ${s.record.kind}` : 'Before any record'}>
                {s.past_events.length}
              </button>
              <span className={i === at ? 'here' : ''}>
                {s.record ? <>{showDate(s.record.date, 'short')}<br />{s.record.date.slice(0, 4)}</> : 'Start'}
              </span>
            </li>
          ))}
        </ol>
      </div>

      <div className="lesson" aria-live="polite">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={at} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -14 }} transition={{ duration: 0.16 }}>
            <p>
              <strong>{step.learned.length
                ? `New in memory: ${list(step.learned)}.`
                : step.record
                  ? step.record.kind === "doctor's decision" ? 'A doctor taught it something.' : 'No past problem in this record.'
                  : 'It knows nothing about this patient.'}</strong>{' '}
              {step.record ? `${capital(step.record.kind)}, ${showDate(step.record.date)}` : 'An ordinary system stays here forever.'}
            </p>
            {step.record && <blockquote>{step.record.text}</blockquote>}
          </motion.div>
        </AnimatePresence>
      </div>
    </section>
  )
}
