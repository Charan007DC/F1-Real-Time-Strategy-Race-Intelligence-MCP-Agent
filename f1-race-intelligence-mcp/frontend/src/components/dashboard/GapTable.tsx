import { motion, AnimatePresence } from 'framer-motion'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingOverlay } from '@/components/ui/Spinner'
import { useSession } from '@/context/SessionContext'
import { formatGap, tireColor, teamColor } from '@/lib/utils'
import { debugPayload } from '@/lib/payloadDebug'

export function GapTable() {
  const {
    selectedSession,
    positions, positionsLoading,
    intervals, drivers, stints,
    loadStage,
  } = useSession()

  const driverMap: Record<number, { acronym: string; color: string; team: string }> = {}
  drivers.forEach((d) => {
    driverMap[d.driver_number] = {
      acronym: d.name_acronym,
      color: teamColor(d.team_colour),
      team: d.team_name,
    }
  })

  debugPayload('GapTable:positions', positions)
  debugPayload('GapTable:intervals', intervals)

  const intervalMap: Record<number, string | null> = {}
  intervals.forEach((i) => { intervalMap[i.driver_number] = i.gap_to_leader })

  // Current compound per driver: highest stint_number wins
  const compoundMap: Record<number, string> = {}
  const byDriver: Record<number, typeof stints[0]> = {}
  for (const s of stints) {
    if (!byDriver[s.driver_number] || s.stint_number > byDriver[s.driver_number].stint_number) {
      byDriver[s.driver_number] = s
    }
  }
  for (const [dn, stint] of Object.entries(byDriver)) {
    compoundMap[Number(dn)] = stint.compound
  }

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Race Order</CardTitle>
        <span className="text-[10px] text-zinc-500 animate-pulse-fast">● LIVE</span>
      </CardHeader>

      {!selectedSession ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-600">
          Select a session
        </div>
      ) : loadStage < 3 ? (
        <LoadingOverlay label="Loading session data…" />
      ) : positionsLoading ? (
        <LoadingOverlay label="Loading positions…" />
      ) : positions.length === 0 ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-600">
          No position data for this session
        </div>
      ) : (
        <div className="space-y-0.5 overflow-y-auto max-h-64">
          <AnimatePresence>
            {positions.map((pos) => {
              const info = driverMap[pos.driver_number]
              const gap = intervalMap[pos.driver_number]
              const compound = compoundMap[pos.driver_number]
              return (
                <motion.div
                  key={pos.driver_number}
                  layout
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="flex items-center gap-2 rounded px-2 py-1.5 hover:bg-pitwall-muted/50 transition-colors"
                >
                  <span className="w-5 text-right text-xs font-mono font-bold text-zinc-400">
                    {pos.position}
                  </span>
                  <span
                    className="h-3 w-1 rounded-full flex-shrink-0"
                    style={{ backgroundColor: info?.color ?? '#888' }}
                  />
                  <span className="w-8 text-xs font-mono font-bold text-white">
                    {info?.acronym ?? `#${pos.driver_number}`}
                  </span>
                  <span className="flex-1 text-[10px] text-zinc-500 truncate">
                    {info?.team ?? ''}
                  </span>
                  {compound && (
                    <span
                      className="rounded px-1 py-0.5 text-[9px] font-bold"
                      style={{
                        backgroundColor: tireColor(compound),
                        color: ['HARD', 'MEDIUM'].includes(compound) ? '#000' : '#fff',
                      }}
                    >
                      {compound[0]}
                    </span>
                  )}
                  <span className="w-16 text-right text-[11px] font-mono text-zinc-400">
                    {pos.position === 1 ? 'LEADER' : formatGap(gap)}
                  </span>
                </motion.div>
              )
            })}
          </AnimatePresence>
        </div>
      )}
    </Card>
  )
}
