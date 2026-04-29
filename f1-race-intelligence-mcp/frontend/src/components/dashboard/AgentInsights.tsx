import { motion } from 'framer-motion'
import { Activity, TrendingUp, Users, AlertTriangle, Radio } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { confidenceColor } from '@/lib/utils'
import { debugPayload } from '@/lib/payloadDebug'
import type { MCPResponse } from '@/types'

interface AgentInsightsProps {
  mcpData: MCPResponse | null
}

const AGENT_META = [
  { key: 'telemetry_agent',        label: 'Telemetry', icon: Activity,      color: '#00d4aa' },
  { key: 'strategy_agent',         label: 'Strategy',  icon: TrendingUp,    color: '#0066ff' },
  { key: 'opponent_intel_agent',   label: 'Opponents', icon: Users,         color: '#ff8c00' },
  { key: 'event_prediction_agent', label: 'Events',    icon: AlertTriangle, color: '#ffd700' },
  { key: 'race_engineer_agent',    label: 'Engineer',  icon: Radio,         color: '#e10600' },
]

/** Safely extract a string from an unknown value */
function safeStr(v: unknown): string | null {
  if (typeof v === 'string' && v.trim()) return v.trim()
  return null
}

/** Safely extract a string array from an unknown value */
function safeStrArr(v: unknown): string[] {
  if (!Array.isArray(v)) return []
  return v.filter((x): x is string => typeof x === 'string')
}

/** Safely extract a 0-1 confidence float */
function safeConf(v: unknown): number | null {
  const n = Number(v)
  if (!isFinite(n)) return null
  return Math.max(0, Math.min(1, n))
}

export function AgentInsights({ mcpData }: AgentInsightsProps) {
  const agentsInvoked = Array.isArray(mcpData?.agents_invoked)
    ? mcpData!.agents_invoked
    : []

  debugPayload('AgentInsights:mcpData', mcpData)

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Agent Insights</CardTitle>
        {agentsInvoked.length > 0 && (
          <Badge variant="success">{agentsInvoked.length} active</Badge>
        )}
      </CardHeader>

      <div className="space-y-2">
        {AGENT_META.map(({ key, label, icon: Icon, color }) => {
          const result = mcpData?.results?.[key]
          const reasoning = result?.reasoning ?? {}
          const invoked = agentsInvoked.includes(key)

          const summary = safeStr(reasoning?.summary)
          const findings = safeStrArr(reasoning?.key_findings)
          const confidence = safeConf(result?.confidence)
          const provider = safeStr(reasoning?.provider)

          return (
            <motion.div
              key={key}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="rounded border border-pitwall-border bg-pitwall-surface px-3 py-2"
            >
              <div className="flex items-center justify-between mb-1">
                <div className="flex items-center gap-2">
                  <Icon className="h-3 w-3" style={{ color }} />
                  <span className="text-xs font-semibold text-zinc-300">{label}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  {invoked && <Badge variant="success">RAN</Badge>}
                  {provider && (
                    <span className="text-[9px] text-zinc-600 font-mono">{provider}</span>
                  )}
                  {confidence != null && (
                    <span
                      className="text-[10px] font-mono font-bold"
                      style={{ color: confidenceColor(confidence) }}
                    >
                      {(confidence * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
              </div>

              {summary ? (
                <p className="text-[11px] text-zinc-400 leading-relaxed line-clamp-2">
                  {summary}
                </p>
              ) : (
                <p className="text-[11px] text-zinc-600 italic">
                  {invoked ? 'No summary available' : 'Not yet invoked'}
                </p>
              )}

              {findings.length > 0 && (
                <ul className="mt-1.5 space-y-0.5">
                  {findings.slice(0, 2).map((f, i) => (
                    <li key={i} className="flex items-start gap-1 text-[10px] text-zinc-500">
                      <span style={{ color }} className="mt-0.5 flex-shrink-0">›</span>
                      {f}
                    </li>
                  ))}
                </ul>
              )}
            </motion.div>
          )
        })}
      </div>
    </Card>
  )
}
