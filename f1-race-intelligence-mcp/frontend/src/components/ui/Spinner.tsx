import { cn } from '@/lib/utils'

export function Spinner({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        'h-5 w-5 animate-spin rounded-full border-2 border-pitwall-muted border-t-pitwall-accent',
        className
      )}
    />
  )
}

export function LoadingOverlay({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex h-full min-h-[120px] flex-col items-center justify-center gap-3 text-zinc-500">
      <Spinner className="h-6 w-6" />
      <span className="text-xs">{label}</span>
    </div>
  )
}
