import { cn } from '@/lib/utils'
import { type ReactNode } from 'react'

interface BadgeProps {
  children: ReactNode
  variant?: 'default' | 'success' | 'warning' | 'danger' | 'info' | 'muted'
  className?: string
}

const variants = {
  default:  'bg-pitwall-muted text-zinc-300',
  success:  'bg-green-900/40 text-green-400 border border-green-800',
  warning:  'bg-orange-900/40 text-orange-400 border border-orange-800',
  danger:   'bg-red-900/40 text-red-400 border border-red-800',
  info:     'bg-blue-900/40 text-blue-400 border border-blue-800',
  muted:    'bg-zinc-800 text-zinc-500',
}

export function Badge({ children, variant = 'default', className }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
        variants[variant],
        className
      )}
    >
      {children}
    </span>
  )
}
