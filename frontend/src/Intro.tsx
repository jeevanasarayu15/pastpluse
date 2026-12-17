import { useEffect } from 'react'
import { motion } from 'motion/react'
import { NAME } from './brand'

// Plays on every page load. The heartbeat is today. The blue one under it is the past
// echoing it, which is the whole idea of the app. A click or any key skips it.
const BEAT = 'M0 60H170L190 60L212 28L240 102L266 60H340L360 51L380 60H452L472 60L498 18L530 106L558 60H640'
const LENGTH = 3.0 // seconds in all

export function shouldPlayIntro(): boolean {
  if (typeof window === 'undefined') return false
  if (new URLSearchParams(location.search).has('intro')) return true
  if (navigator.webdriver) return false // browser tests must not wait for it
  return !window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

export default function Intro({ onDone }: { onDone: () => void }) {
  useEffect(() => {
    const timer = setTimeout(onDone, LENGTH * 1000)
    const skip = () => onDone()
    window.addEventListener('keydown', skip)
    return () => { clearTimeout(timer); window.removeEventListener('keydown', skip) }
  }, [onDone])
  return (
    <motion.div className="intro" role="presentation" onClick={onDone}
      initial={{ opacity: 1 }} exit={{ opacity: 0, scale: 1.04 }} transition={{ duration: 0.55, ease: [0.4, 0, 0.2, 1] }}>
      <div className="intro-inner">
        <svg viewBox="0 0 640 130" aria-hidden="true">
          <motion.path className="intro-past" d={BEAT} transform="translate(0 14)"
            initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }}
            transition={{ duration: 1.5, delay: 0.55, ease: 'easeInOut' }} />
          <motion.path className="intro-now" d={BEAT}
            initial={{ pathLength: 0 }} animate={{ pathLength: 1 }}
            transition={{ duration: 1.5, ease: 'easeInOut' }} />
        </svg>
        <motion.h1 initial={{ opacity: 0, filter: 'blur(10px)', y: 8 }}
          animate={{ opacity: 1, filter: 'blur(0px)', y: 0 }} transition={{ duration: 0.7, delay: 1.35 }}>
          {NAME}
        </motion.h1>
        <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.6, delay: 1.85 }}>
          Every patient’s past, alive in today’s results.
        </motion.p>
      </div>
    </motion.div>
  )
}
