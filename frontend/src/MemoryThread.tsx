import { type CSSProperties, useEffect, useState } from 'react'
import { motion } from 'motion/react'
import { Activity, Ban, TriangleAlert, Undo2 } from 'lucide-react'
import SystemIcon from './SystemIcon'
import { capital, dayLabel, eventKey, list, showDate, useWidth } from './format'
import type { Alert, Correction, RememberedEvent } from './types'

const STEP = 132 // smallest space for one event
const NODE = 23 // half the size of an event button

interface Props {
  events: RememberedEvent[]
  alerts: Alert[]
  reviewed: boolean // a doctor has already cleared a match with the past
  onWrong: (event: RememberedEvent) => void
  onUndo: (correction: Correction) => void
  known?: Set<string> // during a replay: the events learned so far
  latest?: string // the date of the newest results
}

// The patient's past in order, with a thread from each event that matters today.
export default function MemoryThread({ events, alerts, reviewed, onWrong, onUndo, known, latest }: Props) {
  const [ref, width] = useWidth(900)
  const ordered = [...events].reverse() // the backend sends the newest first
  const threads = alerts.filter((alert) => alert.past_event)
  const matched = new Set(threads.map((alert) => eventKey(alert.past_event!)))
  const [picked, setPicked] = useState('')
  const visible = known ? ordered.filter((e) => known.has(eventKey(e))) : ordered
  const open = visible.find((e) => eventKey(e) === picked)
    ?? visible.find((e) => matched.has(eventKey(e)))

  const line = threads.length || known ? 100 : 26 // leave room above only for a thread
  const full = Math.max(width, (ordered.length + 1) * STEP)
  const step = full / (ordered.length + 1)
  const x = (index: number) => step * (index + 0.5)
  const end = x(ordered.length)

  // On a small screen, start at today. Older events are a swipe away.
  useEffect(() => { ref.current!.scrollLeft = full }, [ref, full, width])

  return (
    <section className="thread" aria-label="What memory holds about this patient">
      <div className="thread-scroll" ref={ref}>
        <div className="thread-canvas" style={{ width: full, height: line + 100 }}>
          <svg width={full} height={line + 30} aria-hidden="true">
            <line className="time" x1={x(0)} x2={end} y1={line} y2={line} />
            {threads.map((alert) => {
              const index = ordered.findIndex((e) => eventKey(e) === eventKey(alert.past_event!))
              if (index < 0) return null
              const from = x(index)
              const lift = Math.min(62 + (ordered.length - index) * 12, 98)
              const path = `M${from},${line - NODE} C${from},${line - NODE - lift} `
                + `${end},${line - NODE - lift} ${end},${line - NODE}`
              return (
                <g key={alert.system}>
                  <motion.path className="arc" d={path} initial={{ pathLength: 0 }}
                    animate={{ pathLength: 1 }} transition={{ duration: 1, delay: 0.45, ease: 'easeInOut' }} />
                  <path className="arc-light" d={path} pathLength={1} />
                </g>
              )
            })}
          </svg>
          {ordered.map((event, index) => {
            const key = eventKey(event)
            if (known && !known.has(key)) {
              return (
                <div key={key} className="node unknown" style={{ left: x(index), top: line - NODE, width: step - 10 }}>
                  <span className="dot" />
                </div>
              )
            }
            const state = event.correction ? 'wrong' : matched.has(key) ? 'matched' : ''
            return (
              <button key={key} className={`node ${state}`}
                style={{ left: x(index), top: line - NODE, width: step - 10, '--order': index } as CSSProperties}
                aria-pressed={open === event} onClick={() => setPicked(key)}>
                <span className="dot"><SystemIcon system={event.body_system} /></span>
                <time>{showDate(event.date, 'short')} {event.date.slice(0, 4)}</time>
                <strong>{capital(event.what_happened)}</strong>
              </button>
            )
          })}
          <div className={`node now ${threads.length ? 'matched' : ''}`} style={{ left: end, top: line - NODE, width: step - 10 }}>
            <span className="dot"><Activity size={20} strokeWidth={2.1} aria-hidden="true" /></span>
            <time>{latest ? dayLabel(latest) : 'Today'}</time>
            <strong>{threads.length
              ? `${capital(list([...new Set(threads.flatMap((a) => a.past_event!.present_again))]))} again`
              : reviewed ? 'Reviewed by a doctor' : 'No match with the past'}</strong>
          </div>
        </div>
      </div>
      {open && (
        <div className="thread-detail">
          <p>
            <strong>{capital(open.what_happened)}, {showDate(open.date)}.</strong>{' '}
            {open.correction
              ? `${open.correction.doctor} marked this as wrong: ${open.correction.note}`
              : /^none\.?$/i.test(open.effect) ? '' : `${capital(open.effect)}.`}
            {!open.correction && !open.date_confirmed && (
              <span className="caution">
                <TriangleAlert size={16} aria-hidden="true" />
                {open.record_id
                  ? 'The date could not be confirmed in the original record.'
                  : 'This could not be found in the original records. Please check the file.'}
              </span>
            )}
          </p>
          {known ? null : open.correction ? (
            <button className="ghost" onClick={() => onUndo(open.correction!)}><Undo2 size={17} />Undo</button>
          ) : (
            <button className="ghost" onClick={() => onWrong(open)}><Ban size={17} />This is wrong</button>
          )}
        </div>
      )}
    </section>
  )
}
