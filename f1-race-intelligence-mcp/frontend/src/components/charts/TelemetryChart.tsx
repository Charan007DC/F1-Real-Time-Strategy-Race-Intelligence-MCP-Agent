import {
  AreaChart, Area, LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { LoadingOverlay } from '@/components/ui/Spinner'
import { useCarData } from '@/hooks/useCarData'

interface TelemetryChartProps {
  sessionKey: number | null
  driverNumber: number | null
}

export function TelemetryChart({ sessionKey, driverNumber }: TelemetryChartProps) {
  const { data: carData, isLoading } = useCarData(sessionKey, driverNumber)

  const chartData = carData?.map((d, i) => ({
    t: i,
    speed: d.speed,
    throttle: d.throttle,
    brake: d.brake * 100,
    rpm: d.rpm,
    gear: d.n_gear,
    drs: d.drs > 8 ? 100 : 0,
  })) ?? []

  return (
    <div className="space-y-3">
      {/* Speed + DRS */}
      <Card>
        <CardHeader>
          <CardTitle>Speed & DRS</CardTitle>
          <span className="text-[10px] text-zinc-500 animate-pulse">● 2s refresh</span>
        </CardHeader>
        {isLoading || !sessionKey ? (
          <LoadingOverlay label={sessionKey ? 'Loading telemetry…' : 'Select a session'} />
        ) : !chartData.length ? (
          <div className="flex h-32 items-center justify-center text-xs text-zinc-600">
            {driverNumber ? 'No car data available' : 'Select a driver'}
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={160}>
            <AreaChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="speedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00d4aa" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#00d4aa" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="drsGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0066ff" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#0066ff" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
              <XAxis dataKey="t" hide />
              <YAxis tick={{ fill: '#71717a', fontSize: 9 }} width={36} />
              <Tooltip
                contentStyle={{ background: '#16161f', border: '1px solid #1e1e2e', borderRadius: 6 }}
                labelStyle={{ display: 'none' }}
              />
              <Area type="monotone" dataKey="speed" stroke="#00d4aa" fill="url(#speedGrad)" strokeWidth={1.5} dot={false} name="Speed (km/h)" />
              <Area type="monotone" dataKey="drs" stroke="#0066ff" fill="url(#drsGrad)" strokeWidth={1} dot={false} name="DRS" />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </Card>

      {/* Throttle / Brake */}
      <Card>
        <CardHeader>
          <CardTitle>Throttle & Brake</CardTitle>
        </CardHeader>
        {chartData.length > 0 && (
          <ResponsiveContainer width="100%" height={120}>
            <AreaChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="throttleGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#00c853" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#00c853" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="brakeGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ff1744" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#ff1744" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
              <XAxis dataKey="t" hide />
              <YAxis domain={[0, 100]} tick={{ fill: '#71717a', fontSize: 9 }} width={28} />
              <Tooltip
                contentStyle={{ background: '#16161f', border: '1px solid #1e1e2e', borderRadius: 6 }}
                labelStyle={{ display: 'none' }}
              />
              <Area type="monotone" dataKey="throttle" stroke="#00c853" fill="url(#throttleGrad)" strokeWidth={1.5} dot={false} name="Throttle %" />
              <Area type="monotone" dataKey="brake" stroke="#ff1744" fill="url(#brakeGrad)" strokeWidth={1.5} dot={false} name="Brake %" />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </Card>

      {/* RPM + Gear */}
      <Card>
        <CardHeader>
          <CardTitle>RPM & Gear</CardTitle>
        </CardHeader>
        {chartData.length > 0 && (
          <ResponsiveContainer width="100%" height={120}>
            <LineChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e1e2e" />
              <XAxis dataKey="t" hide />
              <YAxis yAxisId="rpm" tick={{ fill: '#71717a', fontSize: 9 }} width={44} />
              <YAxis yAxisId="gear" orientation="right" domain={[0, 8]} tick={{ fill: '#71717a', fontSize: 9 }} width={20} />
              <Tooltip
                contentStyle={{ background: '#16161f', border: '1px solid #1e1e2e', borderRadius: 6 }}
                labelStyle={{ display: 'none' }}
              />
              <Line yAxisId="rpm" type="monotone" dataKey="rpm" stroke="#ffd700" strokeWidth={1.5} dot={false} name="RPM" />
              <Line yAxisId="gear" type="stepAfter" dataKey="gear" stroke="#9b59b6" strokeWidth={1.5} dot={false} name="Gear" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </Card>
    </div>
  )
}
