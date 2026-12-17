import { useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Check, ChevronDown, LoaderCircle, TriangleAlert } from 'lucide-react'
import type { Trace } from './types'

// One heartbeat. It runs while memory is being read and rests when it is done.
function Pulse({ running }: { running: boolean }) {
  return (
    <svg className={`beat ${running ? 'running' : ''}`} width="96" height="22" viewBox="0 0 120 24" aria-hidden="true">
      <path className="beat-rail" d="M0 12H22L28 12L33 3L40 21L46 12H66L70 12L74 7L78 12H120" pathLength="1" />
      <path className="beat-line" d="M0 12H22L28 12L33 3L40 21L46 12H66L70 12L74 7L78 12H120" pathLength="1" />
    </svg>
  )
}

// Who did each step. Hindsight remembers and reports. Our own code checks and decides.
const WHO = { retain: 'Hindsight retain', reflect: 'Hindsight reflect', code: 'Our code', sample: 'Practice data' }

interface Props { trace: Trace; name: string; fresh: boolean }

// Shows what really happened when memory was read: which records were saved, how
// many questions Hindsight was asked, and how every answer was checked afterwards.
export default function ReadTrace({ trace, name, fresh }: Props) {
  const [chosen, setChosen] = useState<boolean | null>(null)
  const failed = trace.steps.some((s) => s.state === 'failed')
  const open = chosen ?? (fresh || trace.running || failed)
  const timed = trace.seconds >= 0.5 // the free practice mode is too quick to be worth timing
  const took = timed ? ` in ${trace.seconds} s` : ''
  const title = trace.running ? `Reading ${name}’s memory`
    : failed ? 'Memory could not be read'
    : fresh ? `Read ${name}’s memory${took}`
    : `Last memory read${took}`
  return (
    <section className={`trace-panel ${failed ? 'failed' : ''}`} aria-label="What the memory read did">
      <button className="trace-head" aria-expanded={open} onClick={() => setChosen(!open)}>
        <Pulse running={trace.running} />
        <strong>{title}</strong>
        {trace.running && <LoaderCircle className="spin" size={17} aria-hidden="true" />}
        <ChevronDown className="chev" size={18} aria-hidden="true" />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.ol className="trace-steps" initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.28, ease: [0.3, 0, 0.1, 1] }}>
            {trace.steps.map((step) => (
              <motion.li key={step.key} className={step.state} layout="position"
                initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.25 }}>
                <span className="tdot" aria-hidden="true">
                  {step.state === 'done' && <Check size={14} strokeWidth={3} />}
                  {step.state === 'failed' && <TriangleAlert size={13} strokeWidth={2.6} />}
                </span>
                <span className="trace-what">
                  <strong>{step.label}{step.source && ' '}{step.source && <em className={`who-${step.source}`}>{WHO[step.source]}</em>}</strong>
                  {step.detail && <small>{step.detail}</small>}
                </span>
                <time>{step.state === 'doing' ? '…' : timed ? `${step.at.toFixed(1)} s` : ''}</time>
              </motion.li>
            ))}
          </motion.ol>
        )}
      </AnimatePresence>
    </section>
  )
}
