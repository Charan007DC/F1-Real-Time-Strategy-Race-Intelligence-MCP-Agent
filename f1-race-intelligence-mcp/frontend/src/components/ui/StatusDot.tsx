import { cn } from '@/lib/utils'

interface StatusDotProps {
  status: 'online' | 'offline' | 'warning'
  label?: string
  className?: string
}

const colors = {
  online:  'bg-green-500',
  offline: 'bg-red-500',
  warning: 'bg-orange-500',
}

export function StatusDot({ status, label, className }: StatusDotProps) {
  return (
    <span className={cn('flex items-center gap-1.5', className)}>
      <span className={cn('h-2 w-2 rounded-full', colors[status], status === 'online' && 'animate-pulse')} />
      {label && <span className="text-xs text-zinc-400">{label}</span>}
    </span>
  )
}
