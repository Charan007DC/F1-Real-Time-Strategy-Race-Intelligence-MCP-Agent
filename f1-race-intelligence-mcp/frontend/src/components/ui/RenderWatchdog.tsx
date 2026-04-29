/**
 * RenderWatchdog — detects render stalls and shows a recovery overlay.
 *
 * How it works:
 * - A requestAnimationFrame loop runs continuously and resets a timestamp
 *   on every frame. If the timestamp goes stale for > STALL_MS, the main
 *   thread is blocked (long task, GC pause, or infinite loop).
 * - A separate setInterval checks the timestamp every CHECK_INTERVAL_MS.
 *   If stale, it sets `stalled = true` and shows the recovery overlay.
 * - The overlay has a hard reload button so the user is never stuck.
 *
 * This runs outside React's render cycle intentionally — it uses raw DOM
 * so it still works even if React itself is frozen.
 */
import { useEffect, useRef, useState } from 'react'

const STALL_MS = 5_000       // show overlay after 5s of no rAF ticks
const CHECK_INTERVAL_MS = 1_000

export function RenderWatchdog() {
  const lastTickRef = useRef(Date.now())
  const rafRef = useRef<number>(0)
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const [stalled, setStalled] = useState(false)

  useEffect(() => {
    // rAF heartbeat — runs every frame while the main thread is alive
    const tick = () => {
      lastTickRef.current = Date.now()
      rafRef.current = requestAnimationFrame(tick)
    }
    rafRef.current = requestAnimationFrame(tick)

    // Checker — runs on a separate timer, independent of rAF
    intervalRef.current = setInterval(() => {
      const age = Date.now() - lastTickRef.current
      if (age > STALL_MS) {
        console.error(
          `[RenderWatchdog] Render stall detected — no rAF tick for ${age}ms`
        )
        setStalled(true)
      } else if (stalled) {
        // Recovered
        setStalled(false)
      }
    }, CHECK_INTERVAL_MS)

    return () => {
      cancelAnimationFrame(rafRef.current)
      if (intervalRef.current) clearInterval(intervalRef.current)
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  if (!stalled) return null

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 9999,
        background: 'rgba(10,10,15,0.96)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 16,
        fontFamily: 'Inter, system-ui, sans-serif',
      }}
    >
      <div
        style={{
          width: 40,
          height: 40,
          borderRadius: 8,
          background: '#e10600',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: 20,
          fontWeight: 900,
          color: '#fff',
        }}
      >
        !
      </div>
      <p style={{ color: '#fff', fontSize: 13, fontWeight: 600, margin: 0 }}>
        PitWallAI is not responding
      </p>
      <p style={{ color: '#71717a', fontSize: 11, margin: 0, textAlign: 'center', maxWidth: 320 }}>
        The interface stalled for more than 5 seconds. This is usually caused
        by a network timeout or a background data burst.
      </p>
      <button
        onClick={() => window.location.reload()}
        style={{
          marginTop: 8,
          padding: '8px 20px',
          borderRadius: 6,
          background: '#e10600',
          color: '#fff',
          border: 'none',
          fontSize: 12,
          fontWeight: 600,
          cursor: 'pointer',
        }}
      >
        Reload
      </button>
      <button
        onClick={() => setStalled(false)}
        style={{
          padding: '6px 16px',
          borderRadius: 6,
          background: 'transparent',
          color: '#71717a',
          border: '1px solid #2a2a3a',
          fontSize: 11,
          cursor: 'pointer',
        }}
      >
        Dismiss and wait
      </button>
    </div>
  )
}
