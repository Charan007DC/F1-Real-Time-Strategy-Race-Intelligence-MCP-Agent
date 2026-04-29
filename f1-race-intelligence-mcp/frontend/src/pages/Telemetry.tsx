import { TelemetryChart } from '@/components/charts/TelemetryChart'
import { Card } from '@/components/ui/Card'
import { useCarData } from '@/hooks/useCarData'
import { useSession } from '@/context/SessionContext'

export function TelemetryPage() {
  const { selectedSession, selectedDriver } = useSession()
  const { data: carData } = useCarData(selectedSession, selectedDriver)
  const latest = carData?.at(-1)

  return (
    <div className="flex h-full flex-col gap-3 overflow-y-auto p-3">
      {latest && (
        <div className="grid grid-cols-5 gap-3">
          {[
            { label: 'Speed', value: `${latest.speed} km/h`, color: '#00d4aa' },
            { label: 'RPM', value: latest.rpm.toLocaleString(), color: '#ffd700' },
            { label: 'Gear', value: String(latest.n_gear), color: '#9b59b6' },
            { label: 'Throttle', value: `${latest.throttle}%`, color: '#00c853' },
            { label: 'Brake', value: latest.brake ? 'ON' : 'OFF', color: latest.brake ? '#ff1744' : '#888' },
          ].map((stat) => (
            <Card key={stat.label}>
              <div className="text-[10px] uppercase tracking-widest text-zinc-500">{stat.label}</div>
              <div className="mt-1 text-2xl font-mono font-bold" style={{ color: stat.color }}>{stat.value}</div>
            </Card>
          ))}
        </div>
      )}
      <TelemetryChart sessionKey={selectedSession} driverNumber={selectedDriver} />
    </div>
  )
}
