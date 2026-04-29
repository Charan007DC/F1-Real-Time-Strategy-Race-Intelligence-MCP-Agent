import { useState } from 'react'
import { motion } from 'framer-motion'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { GapTable } from '@/components/dashboard/GapTable'
import { useMCPQuery } from '@/hooks/useMCPQuery'
import { useSession } from '@/context/SessionContext'
import { confidenceColor, safeToFixed } from '@/lib/utils'
import type { MCPResponse } from '@/types'

export function OpponentsPage() {
  const { selectedSession, selectedDriver } = useSession()
  const { mutateAsync: query, isPending } = useMCPQuery()
  const [result, setResult] = useState<MCPResponse | null>(null)
  const opponentResult = result?.results?.opponent_intel_agent

  async function runAnalysis() {
    if (!selectedSession) return
    const res = await query({
      query: 'Assess competitor threat levels and predict rival pit strategies',
      session_id: `opponents-${Date.now()}`,
      context: { session_key: selectedSession, driver_number: selectedDriver ?? undefined, year: new Date().getFullYear() },
    })
    setResult(res)
  }

  const threats = (opponentResult?.threat_scores as any[] | undefined) ?? []

  return (
    <div className="flex h-full flex-col gap-3 overflow-y-auto p-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white">Opponent Intelligence</h2>
        <button onClick={runAnalysis} disabled={isPending || !selectedSession}
          className="rounded bg-pitwall-accent px-3 py-1.5 text-xs font-semibold text-white hover:opacity-80 disabled:opacity-40">
          {isPending ? 'Analysing…' : 'Run Analysis'}
        </button>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <GapTable />
        <Card>
          <CardHeader>
            <CardTitle>Threat Scores</CardTitle>
            {threats.length > 0 && <Badge variant="warning">{threats.length} rivals</Badge>}
          </CardHeader>
          {threats.length === 0 ? (
            <div className="flex h-32 items-center justify-center text-xs text-zinc-600">Run analysis to see threat scores</div>
          ) : (
            <div className="space-y-2">
              {threats.map((t: any, i: number) => (
                <motion.div key={t.driver_number} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.05 }}
                  className="flex items-center gap-3 rounded border border-pitwall-border px-3 py-2">
                  <span className="w-8 text-xs font-mono font-bold text-white">#{t.driver_number}</span>
                  <div className="flex-1">
                    <div className="mb-1 h-1.5 rounded-full bg-pitwall-muted overflow-hidden">
                      <div className="h-full rounded-full transition-all"
                        style={{ width: `${t.threat_score * 100}%`, backgroundColor: confidenceColor(1 - t.threat_score) }} />
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] text-zinc-500">Pit prob: {safeToFixed(t.pit_probability * 100, 0)}%</span>
                      <Badge variant={t.threat_level === 'critical' ? 'danger' : t.threat_level === 'high' ? 'warning' : 'muted'}>
                        {t.threat_level}
                      </Badge>
                    </div>
                  </div>
                  <span className="text-sm font-mono font-bold" style={{ color: confidenceColor(1 - t.threat_score) }}>
                    {safeToFixed(t.threat_score * 100, 0)}
                  </span>
                </motion.div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {(opponentResult?.reasoning as any)?.threat_summary && (
        <Card>
          <CardHeader><CardTitle>Intelligence Assessment</CardTitle></CardHeader>
          <p className="text-xs text-zinc-300 leading-relaxed">{(opponentResult!.reasoning as any).threat_summary}</p>
          {(opponentResult!.reasoning as any).defensive_recommendations && (
            <div className="mt-3">
              <div className="mb-1 text-[10px] uppercase tracking-widest text-zinc-500">Defensive Recommendations</div>
              <p className="text-xs text-zinc-400">
                {typeof (opponentResult!.reasoning as any).defensive_recommendations === 'string'
                  ? (opponentResult!.reasoning as any).defensive_recommendations
                  : JSON.stringify((opponentResult!.reasoning as any).defensive_recommendations)}
              </p>
            </div>
          )}
        </Card>
      )}
    </div>
  )
}
