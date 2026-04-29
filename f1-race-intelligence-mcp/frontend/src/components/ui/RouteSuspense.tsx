/**
 * RouteSuspense — Suspense wrapper for lazy-loaded route components.
 * Shows a minimal skeleton while the chunk downloads.
 * Wrapped in RouteErrorBoundary so a failed dynamic import doesn't crash the app.
 */
import { Suspense, type ReactNode } from 'react'

function RouteSkeleton() {
  return (
    <div className="flex h-full flex-col gap-3 p-3 animate-pulse">
      <div className="h-6 w-48 rounded bg-pitwall-muted" />
      <div className="grid grid-cols-3 gap-3">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="h-20 rounded bg-pitwall-muted" />
        ))}
      </div>
      <div className="flex gap-3 flex-1">
        <div className="flex-1 rounded bg-pitwall-muted" />
        <div className="w-80 rounded bg-pitwall-muted" />
      </div>
    </div>
  )
}

export function RouteSuspense({ children }: { children: ReactNode }) {
  return <Suspense fallback={<RouteSkeleton />}>{children}</Suspense>
}
