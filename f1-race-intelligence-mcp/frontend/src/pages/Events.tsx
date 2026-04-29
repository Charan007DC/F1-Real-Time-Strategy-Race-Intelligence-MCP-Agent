import { useState } from 'react'
import { AlertTriangle, CloudRain, Flag } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { AlertsPanel } from '@/components/dashboard/AlertsPanel'
import { WeatherPanel } from '@/components/charts/WeatherPanel'
import { useMCPQuery } from '@/hooks/useMCPQuery'
import { useSession } from '@/context/SessionContext'
import { confidenceColor, safeNum } from '@/lib/utils'
import type { MCPResponse } from '@/types'

export function EventsPage() {
  const { selectedSession, circuit, currentLap, totalLaps } = useSession()
  const { mutateAsync: query, isPending } = useMCPQuery()
  const [result, setResult] = useState<MCPResponse | null>(null)
  const eventResult = result?.results?.event_prediction_agent

  async function runAnalysis() {
    if (!selectedSession) return
    const res = await query({
      query: 'Predict safety car probability, incident risk, and weather strategy impact',
      session_id: `events-${Date.now()}`,
      context: { session_key: selectedSession, circuit, current_lap: currentLap, total_laps: totalLaps },
    })
    setResult(res)
  }

  return (
    <div className="flex h-full flex-col gap-3 overflow-y-auto p-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white">Event Prediction</h2>
        <button onClick={runAnalysis} disabled={isPending || !selectedSession}
          className="rounded bg-pitwall-accent px-3 py-1.5 text-xs font-semibold text-white hover:opacity-80 disabled:opacity-40">
          {isPending ? 'Analysing…' : 'Run Prediction'}
        </button>
      </div>

      {eventResult && (
        <div className="grid grid-cols-3 gap-3">
          <RiskGauge icon={AlertTriangle} label="Safety Car" probability={eventResult.sc_risk?.sc_probability} level={eventResult.sc_risk?.risk_level} />
          <RiskGauge icon={Flag} label="Incident Risk" probability={eventResult.incident_risk?.incident_risk} level={eventResult.incident_risk?.risk_level} />
          <RiskGauge icon={CloudRain} label="Weather Risk"
            probability={eventResult.weather_risk?.risk_level === 'high' ? 0.8 : eventResult.weather_risk?.risk_level === 'medium' ? 0.5 : 0.2}
            level={eventResult.weather_risk?.risk_level} />
        </div>
      )}

      <div className="grid grid-cols-2 gap-3">
        <AlertsPanel />
        <WeatherPanel />
      </div>

      {(eventResult?.reasoning as any)?.event_summary && (
        <Card>
          <CardHeader><CardTitle>Event Assessment</CardTitle></CardHeader>
          <p className="text-xs text-zinc-300 leading-relaxed">{(eventResult!.reasoning as any).event_summary}</p>
          {(eventResult!.reasoning as any).recommended_actions && (
            <div className="mt-3">
              <div className="mb-1 text-[10px] uppercase tracking-widest text-zinc-500">Recommended Actions</div>
              <p className="text-xs text-zinc-400">
                {typeof (eventResult!.reasoning as any).recommended_actions === 'string'
                  ? (eventResult!.reasoning as any).recommended_actions
                  : JSON.stringify((eventResult!.reasoning as any).recommended_actions)}
              </p>
            </div>
          )}
        </Card>
      )}
    </div>
  )
}

function RiskGauge({ icon: Icon, label, probability, level }: {
  icon: React.ElementType; label: string; probability?: number; level?: string
}) {
  const pct = probability != null ? Math.round(safeNum(probability) * 100) : null
  const color = probability != null ? confidenceColor(1 - safeNum(probability)) : '#888'
  return (
    <Card>
      <div className="flex items-center gap-2 mb-3">
        <Icon className="h-4 w-4" style={{ color }} />
        <span className="text-xs font-semibold text-zinc-300">{label}</span>
      </div>
      <div className="text-3xl font-mono font-bold" style={{ color }}>{pct != null ? `${pct}%` : '—'}</div>
      {level && (
        <Badge className="mt-2" variant={level === 'high' ? 'danger' : level === 'medium' ? 'warning' : 'success'}>{level}</Badge>
      )}
    </Card>
  )
}
