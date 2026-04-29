import { Droplets, Thermometer, Wind, Eye } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { LoadingOverlay } from '@/components/ui/Spinner'
import { useSession } from '@/context/SessionContext'

export function WeatherPanel() {
  const { selectedSession, weather, weatherLoading, loadStage } = useSession()

  const tireImplication = weather == null ? null
    : weather.rainfall > 2 ? { label: 'WET / INTER', variant: 'info' as const }
    : weather.rainfall > 0.5 ? { label: 'INTERMEDIATE', variant: 'warning' as const }
    : weather.track_temperature > 45 ? { label: 'HIGH DEG — HARD', variant: 'danger' as const }
    : weather.track_temperature < 25 ? { label: 'LOW DEG — SOFT OK', variant: 'success' as const }
    : { label: 'SLICK — NORMAL', variant: 'success' as const }

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Weather</CardTitle>
        {tireImplication && <Badge variant={tireImplication.variant}>{tireImplication.label}</Badge>}
      </CardHeader>

      {!selectedSession ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-600">Select a session</div>
      ) : loadStage < 5 ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-500">Loading earlier data first…</div>
      ) : weatherLoading ? (
        <LoadingOverlay label="Loading weather…" />
      ) : weather == null ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-600">No weather data</div>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          <WeatherStat icon={Thermometer} label="Air Temp" value={`${weather.air_temperature?.toFixed(1) ?? '—'}°C`} />
          <WeatherStat icon={Thermometer} label="Track Temp" value={`${weather.track_temperature?.toFixed(1) ?? '—'}°C`} highlight={weather.track_temperature > 45} />
          <WeatherStat icon={Droplets} label="Rainfall" value={`${weather.rainfall?.toFixed(1) ?? '—'} mm`} highlight={weather.rainfall > 0.5} />
          <WeatherStat icon={Droplets} label="Humidity" value={`${weather.humidity?.toFixed(0) ?? '—'}%`} />
          <WeatherStat icon={Wind} label="Wind" value={`${weather.wind_speed?.toFixed(1) ?? '—'} m/s`} />
          <WeatherStat icon={Eye} label="Pressure" value={`${weather.pressure?.toFixed(0) ?? '—'} hPa`} />
        </div>
      )}
    </Card>
  )
}

function WeatherStat({ icon: Icon, label, value, highlight }: {
  icon: React.ElementType; label: string; value: string; highlight?: boolean
}) {
  return (
    <div className="flex items-center gap-2">
      <Icon className={`h-3.5 w-3.5 flex-shrink-0 ${highlight ? 'text-orange-400' : 'text-zinc-500'}`} />
      <div>
        <div className="text-[10px] text-zinc-500">{label}</div>
        <div className={`text-sm font-mono font-semibold ${highlight ? 'text-orange-400' : 'text-white'}`}>{value}</div>
      </div>
    </div>
  )
}
