import { useEffect, useRef, useState } from 'react'
import type { Card, PastEvent, Reading } from './types'

const DAY = 24 * 60 * 60 * 1000

const asTime = (date: string) => Date.parse(`${date}T00:00:00Z`)

export function showDate(date: string, style: 'long' | 'short' = 'long'): string {
  const time = asTime(date)
  if (Number.isNaN(time)) return date || 'date not known'
  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric', month: style, year: style === 'long' ? 'numeric' : undefined, timeZone: 'UTC',
  }).format(time)
}

export const showTime = (at: string) =>
  new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })
    .format(new Date(at))

export const daysBetween = (first: string, second: string) =>
  Math.round((asTime(second) - asTime(first)) / DAY)

export function today(): string {
  const now = new Date()
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}

// Keeps a date such as "13 December 2026" on one line.
export const tieDates = (text: string) =>
  text.replace(/\b(\d{1,2}) ([A-Z][a-z]{2,8}) (\d{4})\b/g, '$1\u00a0$2\u00a0$3')

// "Today" only when it is today. A demo run a few days later must not claim it.
export function dayLabel(date: string): string {
  const gap = daysBetween(date, today())
  return gap === 0 ? 'Today' : gap === 1 ? 'Yesterday' : showDate(date, 'short')
}

export const capital = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

export const number = (value: number) => String(Number(value.toFixed(2)))

export const dollars = (value: number) => `$${value.toFixed(2)}`

export function list(items: string[]): string {
  if (items.length < 2) return items.join('')
  return `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`
}

export const isRising = (readings: Reading[]) => readings.at(-1)!.value > readings[0].value

export const inRange = (card: Card) => !/out of range/.test(card.without_memory)

// Matches event_key in the backend: one event per body system and date.
export const eventKey = (event: PastEvent) => `${event.body_system.trim().toLowerCase()} ${event.date}`

export function useWidth(start: number) {
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(start)
  useEffect(() => {
    const watcher = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width))
    watcher.observe(ref.current!)
    return () => watcher.disconnect()
  }, [])
  return [ref, width] as const
}
