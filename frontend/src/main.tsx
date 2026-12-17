import { createRoot } from 'react-dom/client'
import { MotionConfig } from 'motion/react'
import '@fontsource-variable/instrument-sans/standard.css'
import './styles.css'
import App from './App'
import { NAME } from './brand'
import Crash from './Crash'

document.title = NAME

createRoot(document.getElementById('root')!).render(
  <MotionConfig reducedMotion="user">
    <Crash><App /></Crash>
  </MotionConfig>,
)
