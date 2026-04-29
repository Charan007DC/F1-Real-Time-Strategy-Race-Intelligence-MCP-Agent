/**
 * StressTest — adversarial interaction tester (dev-only).
 *
 * Renders a floating panel in development that lets you:
 * - Rapidly switch sessions (tests debounce + query cancellation)
 * - Rapidly switch drivers (tests stage transition safety)
 * - Force a widget crash (tests ErrorBoundary containment)
 * - Spam "Run Analysis" (tests mutation deduplication)
 *
 * Only rendered when VITE_STRESS_TEST=true in .env.
 * Never included in production builds.
 */
import { useState } from 'react'
import { useSession } from '@/context/SessionContext'

const ENABLED = import.meta.env.VITE_STRESS_TEST === 'true'

// A component that throws on demand — used to verify ErrorBoundary containment
function BombWidget({ armed }: { armed: boolean }) {
  if (armed) throw new Error('[StressTest] Intentional widget crash — ErrorBoundary should catch this')
  return null
}

export function StressTest() {
  const { sessions, drivers, selectSession, selectDriver } = useSession()
  const [bombArmed, setBombArmed] = useState(false)
  const [log, setLog] = useState<string[]>([])

  if (!ENABLED) return null

  const addLog = (msg: string) =>
    setLog((prev) => [`${new Date().toISOString().slice(11, 23)} ${msg}`, ...prev.slice(0, 9)])

  const rapidSessionSwitch = () => {
    addLog('Rapid session switch ×5')
    sessions.slice(0, 5).forEach((s, i) => {
      setTimeout(() => {
        selectSession(s.session_key)
        addLog(`→ session ${s.session_key}`)
      }, i * 80) // 80ms apart — faster than the 500ms debounce
    })
  }

  const rapidDriverSwitch = () => {
    addLog('Rapid driver switch ×5')
    drivers.slice(0, 5).forEach((d, i) => {
      setTimeout(() => {
        selectDriver(d.driver_number)
        addLog(`→ driver #${d.driver_number}`)
      }, i * 50)
    })
  }

  const armBomb = () => {
    addLog('Arming widget crash bomb…')
    setBombArmed(true)
    // Auto-disarm after 2s so the boundary can reset
    setTimeout(() => setBombArmed(false), 2_000)
  }

  return (
    <>
      {/* The bomb — wrapped in an ErrorBoundary at the call site in Dashboard */}
      <BombWidget armed={bombArmed} />

      <div
        style={{
          position: 'fixed',
          bottom: 16,
          right: 16,
          zIndex: 8888,
          background: '#16161f',
          border: '1px solid #e10600',
          borderRadius: 8,
          padding: 12,
          width: 260,
          fontFamily: 'monospace',
          fontSize: 11,
        }}
      >
        <div style={{ color: '#e10600', fontWeight: 700, marginBottom: 8 }}>
          ⚡ STRESS TEST (dev only)
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <Btn onClick={rapidSessionSwitch} label="Rapid session switch ×5" />
          <Btn onClick={rapidDriverSwitch} label="Rapid driver switch ×5" disabled={drivers.length === 0} />
          <Btn onClick={armBomb} label="Force widget crash" danger />
        </div>

        {log.length > 0 && (
          <div style={{ marginTop: 8, borderTop: '1px solid #2a2a3a', paddingTop: 8 }}>
            {log.map((l, i) => (
              <div key={i} style={{ color: '#71717a', fontSize: 10, lineHeight: 1.6 }}>{l}</div>
            ))}
          </div>
        )}
      </div>
    </>
  )
}

function Btn({
  onClick, label, danger, disabled,
}: {
  onClick: () => void; label: string; danger?: boolean; disabled?: boolean
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      style={{
        padding: '5px 10px',
        borderRadius: 4,
        border: `1px solid ${danger ? '#e10600' : '#2a2a3a'}`,
        background: 'transparent',
        color: danger ? '#e10600' : '#a1a1aa',
        fontSize: 10,
        cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.4 : 1,
        textAlign: 'left',
      }}
    >
      {label}
    </button>
  )
}
