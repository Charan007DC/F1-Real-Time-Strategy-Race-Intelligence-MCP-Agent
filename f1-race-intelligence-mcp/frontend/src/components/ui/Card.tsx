import { cn } from '@/lib/utils'
import { type ReactNode } from 'react'

interface CardProps {
  className?: string
  children: ReactNode
  glow?: boolean
}

export function Card({ className, children, glow }: CardProps) {
  return (
    <div
      className={cn(
        'rounded-lg border border-pitwall-border bg-pitwall-card p-4',
        glow && 'shadow-[0_0_20px_rgba(225,6,0,0.08)]',
        className
      )}
    >
      {children}
    </div>
  )
}

export function CardHeader({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn('mb-3 flex items-center justify-between', className)}>
      {children}
    </div>
  )
}

export function CardTitle({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <h3 className={cn('text-xs font-semibold uppercase tracking-widest text-zinc-400', className)}>
      {children}
    </h3>
  )
}
