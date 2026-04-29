import { useState } from 'react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { PaceChart } from '@/components/charts/PaceChart'
import { TireDegradationChart } from '@/components/charts/TireDegradationChart'
import { useMCPQuery } from '@/hooks/useMCPQuery'
import { useSession } from '@/context/SessionContext'
import { tireColor, safeToFixed } from '@/lib/utils'
import type { MCPResponse } from '@/types'

interface StrategyPageProps { mcpData: MCPResponse | null }

export function StrategyPage({ mcpData }: StrategyPageProps) {
  const { selectedSession, selectedDriver, totalLaps, circuit } = useSession()
  const { mutateAsync: query, isPending } = useMCPQuery()
  const [result, setResult] = useState<MCPResponse | null>(mcpData)
  const strategyResult = result?.results?.strategy_agent

  async function runStrategyAnalysis() {
    if (!selectedSession) return
    const res = await query({
      query: 'Analyze pit window, undercut opportunity, and recommend optimal strategy',
      session_id: `strategy-${Date.now()}`,
      context: { session_key: selectedSession, driver_number: selectedDriver ?? undefined, total_laps: totalLaps, circuit },
    })
    setResult(res)
  }

  return (
    <div className="flex h-full flex-col gap-3 overflow-y-auto p-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white">Strategy Analysis</h2>
        <button onClick={runStrategyAnalysis} disabled={isPending || !selectedSession}
          className="rounded bg-pitwall-accent px-3 py-1.5 text-xs font-semibold text-white hover:opacity-80 disabled:opacity-40">
          {isPending ? 'Analysing…' : 'Run Analysis'}
        </button>
      </div>

      {strategyResult?.monte_carlo_top_strategies?.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Monte Carlo Strategy Rankings</CardTitle>
            <Badge variant="info">{(strategyResult!.monte_carlo_top_strategies as any[]).length} strategies</Badge>
          </CardHeader>
          <div className="space-y-2">
            {((strategyResult!.monte_carlo_top_strategies) as any[]).map((s: any, i: number) => (
              <div key={i} className="flex items-center gap-3 rounded border border-pitwall-border px-3 py-2">
                <span className="text-lg font-mono font-bold text-zinc-500">#{i + 1}</span>
                <div className="flex gap-1.5">
                  {s.compounds?.map((c: string, j: number) => (
                    <span key={j} className="rounded px-1.5 py-0.5 text-[10px] font-bold"
                      style={{ backgroundColor: tireColor(c), color: ['HARD', 'MEDIUM'].includes(c) ? '#000' : '#fff' }}>
                      {c}
                    </span>
                  ))}
                </div>
                <div className="flex-1 text-xs text-zinc-400">Stops: L{s.stop_laps?.join(', L')}</div>
                <div className="text-right">
                  <div className="text-xs font-mono text-white">{safeToFixed(s.mean_race_time_s / 60, 1)} min</div>
                  <div className="text-[10px] text-zinc-500">{safeToFixed(s.win_probability * 100, 1)}% win prob</div>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {strategyResult?.pit_window && (
        <Card>
          <CardHeader><CardTitle>Pit Window</CardTitle></CardHeader>
          <div className="grid grid-cols-3 gap-4">
            {[
              { label: 'Optimal Lap', value: strategyResult.pit_window.optimal_pit_lap },
              { label: 'Window Open', value: strategyResult.pit_window.pit_window_open },
              { label: 'Window Close', value: strategyResult.pit_window.pit_window_close },
            ].map((item) => (
              <div key={item.label}>
                <div className="text-[10px] text-zinc-500">{item.label}</div>
                <div className="text-xl font-mono font-bold text-white">{item.value != null ? `L${item.value}` : '—'}</div>
              </div>
            ))}
          </div>
        </Card>
      )}

      <div className="grid grid-cols-2 gap-3">
        <PaceChart />
        <TireDegradationChart />
      </div>

      {strategyResult?.reasoning?.summary && (
        <Card>
          <CardHeader><CardTitle>AI Strategy Assessment</CardTitle></CardHeader>
          <p className="text-xs text-zinc-300 leading-relaxed">{strategyResult.reasoning.summary}</p>
          {strategyResult.reasoning.key_findings?.length > 0 && (
            <div className="mt-3">
              <div className="mb-1 text-[10px] uppercase tracking-widest text-zinc-500">Key Findings</div>
              <ul className="space-y-1">
                {(strategyResult.reasoning.key_findings as string[]).map((r, i) => (
                  <li key={i} className="flex items-start gap-1.5 text-xs text-zinc-400">
                    <span className="text-orange-400 mt-0.5">›</span>{r}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      )}
    </div>
  )
}
