import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer,
} from 'recharts'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingOverlay } from '@/components/ui/Spinner'
import { useSession } from '@/context/SessionContext'
import { formatLapTime, tireColor } from '@/lib/utils'

export function TireDegradationChart() {
  const { selectedSession, selectedDriver, laps, stints, lapsLoading, stintsLoading, loadStage } = useSession()

  const isLoading = lapsLoading || stintsLoading

  const stintData = stints
    .map((stint) => {
      const points = laps
        .filter(
          (l) =>
            l.driver_number === (selectedDriver ?? l.driver_number) &&
            l.lap_number >= stint.lap_start &&
            (stint.lap_end == null || l.lap_number <= stint.lap_end) &&
            l.lap_duration != null &&
            l.lap_duration > 0
        )
        .map((l) => ({
          tireAge: l.lap_number - stint.lap_start,
          lapTime: l.lap_duration!,
          lap: l.lap_number,
        }))
      return { stint, points }
    })
    .filter((s) => s.points.length > 0)

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Tire Degradation</CardTitle>
        <div className="flex gap-1.5 flex-wrap">
          {stints.map((s) => (
            <span
              key={s.stint_number}
              className="rounded px-1.5 py-0.5 text-[10px] font-bold"
              style={{
                backgroundColor: tireColor(s.compound),
                color: ['HARD', 'MEDIUM'].includes(s.compound) ? '#000' : '#fff',
              }}
            >
              S{s.stint_number} {s.compound}
            </span>
          ))}
        </div>
      </CardHeader>

      {!selectedSession ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-600">Select a session</div>
      ) : !selectedDriver ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-600">Select a driver</div>
      ) : loadStage < 3 ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-500">Loading…</div>
      ) : isLoading ? (
        <LoadingOverlay label="Loading stint data…" />
      ) : stintData.length === 0 ? (
        <div className="flex h-48 items-center justify-center text-xs text-zinc-600">No stint data available</div>
      ) : (
        <ResponsiveContainer width="100%" height={220}>
          <ScatterChart margin={{ top: 4, right: 8, left: 0, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
            <XAxis dataKey="tireAge" type="number" name="Tire Age" tick={{ fill: '#71717a', fontSize: 10 }} label={{ value: 'Laps on tire', position: 'insideBottom', offset: -2, fill: '#52525b', fontSize: 10 }} />
            <YAxis dataKey="lapTime" type="number" name="Lap Time" tickFormatter={(v) => formatLapTime(v)} tick={{ fill: '#71717a', fontSize: 9 }} width={52} domain={['auto', 'auto']} />
            <Tooltip
              contentStyle={{ background: '#16161f', border: '1px solid #1e1e2e', borderRadius: 6 }}
              formatter={(value: number, name: string) =>
                name === 'Lap Time' ? [formatLapTime(value), name] : [value, name]
              }
            />
            {stintData.map(({ stint, points }) => (
              <Scatter key={stint.stint_number} name={`S${stint.stint_number} ${stint.compound}`} data={points} fill={tireColor(stint.compound)} opacity={0.85} />
            ))}
          </ScatterChart>
        </ResponsiveContainer>
      )}
    </Card>
  )
}
