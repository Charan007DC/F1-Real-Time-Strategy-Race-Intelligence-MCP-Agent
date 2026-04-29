import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import { useMemo } from 'react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingOverlay } from '@/components/ui/Spinner'
import { useSession } from '@/context/SessionContext'
import { formatLapTime, teamColor } from '@/lib/utils'

const FALLBACK_COLORS = [
  '#e10600', '#0066ff', '#00d4aa', '#ffd700',
  '#ff8c00', '#9b59b6', '#1abc9c', '#e74c3c',
]

export function PaceChart() {
  const { selectedSession, laps, lapsLoading, drivers, loadStage } = useSession()

  // Build multi-driver pace chart from the already-loaded laps array
  const { chartData, driverNumbers } = useMemo(() => {
    if (!laps.length) return { chartData: [], driverNumbers: [] }

    const lapMap: Record<number, Record<string, number>> = {}
    const dnSet = new Set<number>()

    for (const lap of laps) {
      if (lap.lap_duration == null || lap.lap_duration <= 0) continue
      dnSet.add(lap.driver_number)
      if (!lapMap[lap.lap_number]) lapMap[lap.lap_number] = { lap: lap.lap_number }
      lapMap[lap.lap_number][String(lap.driver_number)] = lap.lap_duration
    }

    return {
      chartData: Object.values(lapMap).sort((a, b) => a.lap - b.lap),
      driverNumbers: [...dnSet],
    }
  }, [laps])

  const driverMap: Record<number, { acronym: string; color: string }> = {}
  drivers.forEach((d, i) => {
    driverMap[d.driver_number] = {
      acronym: d.name_acronym,
      color: teamColor(d.team_colour) || FALLBACK_COLORS[i % FALLBACK_COLORS.length],
    }
  })

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Pace Comparison</CardTitle>
        <span className="text-[10px] text-zinc-500">
          {chartData.length > 0 ? `${chartData.length} laps` : 'Lap times'}
        </span>
      </CardHeader>

      {!selectedSession ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-600">Select a session</div>
      ) : loadStage < 3 ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-500">Waiting for driver selection…</div>
      ) : lapsLoading ? (
        <LoadingOverlay label="Loading lap times…" />
      ) : chartData.length === 0 ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-600">No lap data for this session</div>
      ) : (
        <ResponsiveContainer width="100%" height={220}>
          <LineChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
            <XAxis dataKey="lap" tick={{ fill: '#71717a', fontSize: 10 }} />
            <YAxis tickFormatter={(v) => formatLapTime(v)} tick={{ fill: '#71717a', fontSize: 9 }} width={52} domain={['auto', 'auto']} />
            <Tooltip
              contentStyle={{ background: '#16161f', border: '1px solid #1e1e2e', borderRadius: 6 }}
              labelStyle={{ color: '#a1a1aa', fontSize: 11 }}
              formatter={(value: number, name: string) => [
                formatLapTime(value),
                driverMap[Number(name)]?.acronym ?? `#${name}`,
              ]}
            />
            <Legend formatter={(v) => driverMap[Number(v)]?.acronym ?? `#${v}`} wrapperStyle={{ fontSize: 10, color: '#71717a' }} />
            {driverNumbers.map((dn, i) => (
              <Line
                key={dn}
                type="monotone"
                dataKey={String(dn)}
                stroke={driverMap[dn]?.color ?? FALLBACK_COLORS[i % FALLBACK_COLORS.length]}
                dot={false}
                strokeWidth={1.5}
                connectNulls={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      )}
    </Card>
  )
}
