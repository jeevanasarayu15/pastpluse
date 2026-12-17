import {
  Bug, Droplet, Droplets, FlaskConical, HeartPulse, Stethoscope, Syringe, type LucideProps,
} from 'lucide-react'

const ICONS = {
  'kidneys and salts': Droplets,
  'blood and bleeding': Droplet,
  'blood sugar': Syringe,
  infection: Bug,
  'heart and breathing': HeartPulse,
  'liver and nutrition': FlaskConical,
}

export default function SystemIcon({ system, ...props }: { system: string } & LucideProps) {
  const Icon = ICONS[system.trim().toLowerCase() as keyof typeof ICONS] ?? Stethoscope
  return <Icon aria-hidden="true" size={20} strokeWidth={1.9} {...props} />
}
