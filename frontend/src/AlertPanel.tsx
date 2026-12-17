import { Check, ChevronRight, FileText, RotateCcw, TriangleAlert } from 'lucide-react'
import CompareChart from './CompareChart'
import SystemIcon from './SystemIcon'
import { capital, isRising, list, showDate } from './format'
import type { Alert } from './types'

// A past trend is only compared when its first days really went the same way.
const comparable = (alert: Alert) =>
  alert.trends.find((t) => t.past.length >= 3 && isRising(t.past.slice(0, 3)) === isRising(t.now))

export function headline(alert: Alert): string {
  const event = alert.past_event
  if (!event) return `${capital(list(alert.tests))} ${alert.tests.length > 1 ? 'are' : 'is'} out of range.`
  const same = comparable(alert)
  const trend = same ?? alert.trends[0]
  const many = /s$/.test(trend.test) // platelets, white cells
  const opening = `${capital(trend.test)} ${many ? 'are' : 'is'} ${isRising(trend.now) ? 'rising' : 'falling'}`
  const ending = `${event.what_happened} on ${showDate(event.date)}.`
  return same ? `${opening}, as ${many ? 'they' : 'it'} did before the ${ending}` : `${opening}. Remember the ${ending}`
}

interface Props {
  alert: Alert
  outOfRange?: string // what is out of range in this body system, if anything
  onClear?: () => void // missing during a replay, when nothing can be changed
}

export default function AlertPanel({ alert, outOfRange, onClear }: Props) {
  const event = alert.past_event
  const trend = comparable(alert)
  const others = alert.trends.filter((t) => t !== trend)
  // The record that names the event's own date comes first. The rest can be opened.
  const found = new Map(alert.evidence.flatMap((e) => (e.record ? [[e.record.text, e.record]] : [])))
  const namesEvent = (text: string) => Number(event !== null && text.includes(showDate(event.date)))
  const [main, ...more] = [...found.values()].sort((a, b) => namesEvent(b.text) - namesEvent(a.text))

  return (
    <section className={`alert ${outOfRange ? 'out_of_range' : ''}`} aria-label={`Review ${alert.system}`}>
      <div className="alert-top">
        <span className="badge">
          {outOfRange ? <TriangleAlert size={20} aria-hidden="true" /> : <SystemIcon system={alert.system} />}
        </span>
        <p><strong>{capital(alert.system)}</strong><br />{outOfRange
          ? `Out of range: ${outOfRange}${event ? '. It also matches the past' : ''}`
          : 'In range, but it matches the past'}</p>
        {onClear && <button className="primary" onClick={onClear}><Check size={18} />Clear alert</button>}
      </div>
      {event && (
        <div className="alert-body">
          {trend ? <CompareChart trend={trend} event={event} /> : <p className="lead">{alert.message}</p>}
          <div className="why">
            <h3><RotateCcw size={17} />Present then, and again now</h3>
            <ul className="causes">{event.present_again.map((cause) => <li key={cause}>{cause}</li>)}</ul>
            {trend && others.length > 0 && (
              <>
                <h3>Also moving</h3>
                <ul className="others">
                  {others.map((t) => (
                    <li key={t.test}>{capital(t.test)} <strong>{t.now.map((r) => r.value).join(' → ')}</strong></li>
                  ))}
                </ul>
              </>
            )}
            <h3><FileText size={17} />From the original record</h3>
            {main
              ? <blockquote>{main.text}<footer>Written {showDate(main.date)}</footer></blockquote>
              : <p className="caution"><TriangleAlert size={16} aria-hidden="true" />No original record supports this. Please read the full file.</p>}
            {more.length > 0 && (
              <details>
                <summary><ChevronRight size={17} />{more.length} more</summary>
                {more.map((record) => (
                  <blockquote key={record.text}>{record.text}<footer>Written {showDate(record.date)}</footer></blockquote>
                ))}
              </details>
            )}
          </div>
        </div>
      )}
    </section>
  )
}
