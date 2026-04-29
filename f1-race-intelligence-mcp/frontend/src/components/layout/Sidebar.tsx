import { NavLink } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  LayoutDashboard, Activity, TrendingUp, Users,
  AlertTriangle, Radio, BookOpen,
} from 'lucide-react'
import { cn, tireColor, teamColor } from '@/lib/utils'
import { useSession } from '@/context/SessionContext'

const NAV_ITEMS = [
  { to: '/',            icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/telemetry',   icon: Activity,        label: 'Live Telemetry' },
  { to: '/strategy',    icon: TrendingUp,      label: 'Strategy' },
  { to: '/opponents',   icon: Users,           label: 'Opponent Intel' },
  { to: '/events',      icon: AlertTriangle,   label: 'Event Prediction' },
  { to: '/engineer',    icon: Radio,           label: 'Race Engineer' },
  { to: '/regulations', icon: BookOpen,        label: 'Regulations' },
]

export function Sidebar() {
  const {
    sessions, sessionsLoading,
    drivers, driversLoading,
    stints,
    selectedSession, selectedDriver, loadStage,
    selectSession, selectDriver,
  } = useSession()

  const currentStint = stints.at(-1)

  return (
    <aside className="flex h-full w-56 flex-col border-r border-pitwall-border bg-pitwall-surface">
      {/* Logo */}
      <div className="flex items-center gap-2 border-b border-pitwall-border px-4 py-4">
        <div className="flex h-7 w-7 items-center justify-center rounded bg-pitwall-accent">
          <span className="text-xs font-black text-white">PW</span>
        </div>
        <div>
          <div className="text-sm font-bold text-white">PitWallAI</div>
          <div className="text-[10px] text-zinc-500">Strategy Intelligence</div>
        </div>
      </div>

      {/* Session selector */}
      <div className="border-b border-pitwall-border px-3 py-3">
        <label className="mb-1 block text-[10px] uppercase tracking-widest text-zinc-500">
          Session
        </label>
        {sessionsLoading ? (
          <div className="h-8 animate-pulse rounded bg-pitwall-muted" />
        ) : (
          <select
            className="w-full rounded border border-pitwall-border bg-pitwall-card px-2 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-pitwall-accent"
            value={selectedSession ?? ''}
            onChange={(e) => selectSession(Number(e.target.value) || null)}
          >
            <option value="">Select session…</option>
            {sessions.map((s) => (
              <option key={s.session_key} value={s.session_key}>
                {s.country_name} — R{s.round_number} {s.year}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Driver selector — only shown after session loads */}
      <div className="border-b border-pitwall-border px-3 py-3">
        <label className="mb-1 block text-[10px] uppercase tracking-widest text-zinc-500">
          Driver
        </label>
        {driversLoading ? (
          <div className="h-8 animate-pulse rounded bg-pitwall-muted" />
        ) : (
          <select
            className="w-full rounded border border-pitwall-border bg-pitwall-card px-2 py-1.5 text-xs text-white focus:outline-none focus:ring-1 focus:ring-pitwall-accent disabled:opacity-40"
            value={selectedDriver ?? ''}
            onChange={(e) => selectDriver(Number(e.target.value) || null)}
            disabled={!selectedSession || loadStage < 2}
          >
            <option value="">Select driver…</option>
            {drivers.map((d) => (
              <option key={d.driver_number} value={d.driver_number}>
                #{d.driver_number} {d.name_acronym} — {d.team_name}
              </option>
            ))}
          </select>
        )}
      </div>

      {/* Current stint — only shown when driver selected and stints loaded */}
      {currentStint && selectedDriver && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className="border-b border-pitwall-border px-3 py-3"
        >
          <div className="mb-2 text-[10px] uppercase tracking-widest text-zinc-500">
            Current Stint
          </div>
          <div className="flex items-center gap-2">
            <span
              className="rounded px-2 py-0.5 text-xs font-bold"
              style={{
                backgroundColor: tireColor(currentStint.compound),
                color: ['HARD', 'MEDIUM'].includes(currentStint.compound) ? '#000' : '#fff',
              }}
            >
              {currentStint.compound}
            </span>
            <span className="text-xs text-zinc-300">Stint {currentStint.stint_number}</span>
          </div>
          <div className="mt-1 text-[11px] text-zinc-400">
            Lap {currentStint.lap_start}
            {currentStint.lap_end ? ` → ${currentStint.lap_end}` : ' → now'}
          </div>
        </motion.div>
      )}

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto px-2 py-3">
        <div className="mb-1 px-2 text-[10px] uppercase tracking-widest text-zinc-600">
          Navigation
        </div>
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              cn(
                'mb-0.5 flex items-center gap-2.5 rounded px-2 py-2 text-xs transition-colors',
                isActive
                  ? 'bg-pitwall-accent/10 text-pitwall-accent'
                  : 'text-zinc-400 hover:bg-pitwall-muted hover:text-white'
              )
            }
          >
            <Icon className="h-3.5 w-3.5 flex-shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Driver quick-select — only when drivers are loaded */}
      {drivers.length > 0 && (
        <div className="border-t border-pitwall-border px-3 py-3">
          <div className="mb-2 text-[10px] uppercase tracking-widest text-zinc-500">Field</div>
          <div className="max-h-32 space-y-0.5 overflow-y-auto">
            {drivers.slice(0, 10).map((d) => (
              <button
                key={d.driver_number}
                onClick={() => selectDriver(d.driver_number)}
                className={cn(
                  'flex w-full items-center gap-2 rounded px-1.5 py-1 text-left text-[11px] transition-colors',
                  selectedDriver === d.driver_number
                    ? 'bg-pitwall-muted text-white'
                    : 'text-zinc-400 hover:text-white'
                )}
              >
                <span
                  className="h-2 w-2 flex-shrink-0 rounded-full"
                  style={{ backgroundColor: teamColor(d.team_colour) }}
                />
                <span className="font-mono font-bold">{d.name_acronym}</span>
                <span className="text-zinc-600">#{d.driver_number}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Load stage indicator */}
      {selectedSession && (
        <div className="border-t border-pitwall-border px-3 py-2">
          <div className="flex items-center gap-1.5">
            {[1, 2, 3, 4, 5].map((s) => (
              <div
                key={s}
                className={cn(
                  'h-1 flex-1 rounded-full transition-colors',
                  loadStage >= s ? 'bg-pitwall-teal' : 'bg-pitwall-muted'
                )}
              />
            ))}
          </div>
          <div className="mt-1 text-[9px] text-zinc-600">
            {loadStage === 1 && 'Session loaded'}
            {loadStage === 2 && 'Drivers loaded'}
            {loadStage === 3 && 'Loading laps & stints…'}
            {loadStage === 4 && 'Loading positions…'}
            {loadStage === 5 && 'All data loaded'}
          </div>
        </div>
      )}
    </aside>
  )
}
