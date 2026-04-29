import { motion } from 'framer-motion'
import { TrendingUp, Shield, AlertTriangle, Target, Clock, Zap } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { confidenceColor } from '@/lib/utils'
import { debugPayload } from '@/lib/payloadDebug'
import type { MCPResponse } from '@/types'

interface StrategyCardsProps {
  mcpData: MCPResponse | null
  isLoading: boolean
}

/** Safely extract a nested value with fallback */
function safe<T>(obj: unknown, path: string[], fallback: T): T {
  try {
    let val: any = obj
    for (const key of path) {
      if (val == null || typeof val !== 'object') return fallback
      val = val[key]
    }
    return val ?? fallback
  } catch {
    return fallback
  }
}

export function StrategyCards({ mcpData, isLoading }: StrategyCardsProps) {
  const strategy = mcpData?.results?.strategy_agent
  const event = mcpData?.results?.event_prediction_agent
  const opponent = mcpData?.results?.opponent_intel_agent

  // Debug: trace what data is actually arriving
  debugPayload('StrategyCards:strategy', strategy)
  debugPayload('StrategyCards:event', event)
  debugPayload('StrategyCards:opponent', opponent)

  const cards = [
    {
      icon: Clock,
      title: 'Pit Window',
      value: safe(strategy, ['pit_window', 'optimal_pit_lap'], null) != null
        ? `Lap ${safe(strategy, ['pit_window', 'optimal_pit_lap'], '?')}`
        : '—',
      sub: safe(strategy, ['pit_window', 'pit_window_open'], null) != null
        ? `Window: L${safe(strategy, ['pit_window', 'pit_window_open'], '?')}–L${safe(strategy, ['pit_window', 'pit_window_close'], '?')}`
        : 'Run a strategy query',
      color: '#00d4aa',
    },
    {
      icon: TrendingUp,
      title: 'Undercut',
      value: safe(strategy, ['undercut_analysis', 'undercut_viable'], null) === true
        ? 'VIABLE'
        : safe(strategy, ['undercut_analysis', 'undercut_viable'], null) === false
        ? 'NOT VIABLE'
        : '—',
      sub: safe(strategy, ['undercut_analysis', 'current_gap_s'], null) != null
        ? `Gap: ${Number(safe(strategy, ['undercut_analysis', 'current_gap_s'], 0)).toFixed(2)}s`
        : 'No gap data',
      color: safe(strategy, ['undercut_analysis', 'undercut_viable'], false) ? '#00c853' : '#888',
    },
    {
      icon: AlertTriangle,
      title: 'Safety Car Risk',
      value: safe(event, ['sc_risk', 'sc_probability'], null) != null
        ? `${(Number(safe(event, ['sc_risk', 'sc_probability'], 0)) * 100).toFixed(0)}%`
        : '—',
      sub: safe(event, ['sc_risk', 'risk_level'], null)
        ? `Risk: ${String(safe(event, ['sc_risk', 'risk_level'], '')).toUpperCase()}`
        : 'No event data',
      color: String(safe(event, ['sc_risk', 'risk_level'], '')) === 'high' ? '#ff1744' : '#ff8c00',
    },
    {
      icon: Shield,
      title: 'Top Threat',
      value: Array.isArray(opponent?.threat_scores) && opponent.threat_scores.length > 0
        ? `#${opponent.threat_scores[0].driver_number}`
        : '—',
      sub: Array.isArray(opponent?.threat_scores) && opponent.threat_scores.length > 0
        ? `Score: ${(opponent.threat_scores[0].threat_score * 100).toFixed(0)}% — ${opponent.threat_scores[0].threat_level}`
        : 'No opponent data',
      color: '#ff8c00',
    },
    {
      icon: Target,
      title: 'Recommended Strategy',
      value: safe(strategy, ['reasoning', 'recommended_strategy'], null)
        ? String(safe(strategy, ['reasoning', 'recommended_strategy'], '')).slice(0, 20)
        : '—',
      sub: Array.isArray(strategy?.monte_carlo_top_strategies) && strategy.monte_carlo_top_strategies.length > 0
        ? `${(strategy.monte_carlo_top_strategies[0] as any).compounds?.join(' → ') ?? ''}`
        : 'Run a strategy query',
      color: '#0066ff',
    },
    {
      icon: Zap,
      title: 'Confidence',
      value: typeof mcpData?.confidence === 'number'
        ? `${(mcpData.confidence * 100).toFixed(0)}%`
        : '—',
      sub: Array.isArray(mcpData?.agents_invoked) && mcpData.agents_invoked.length > 0
        ? `${mcpData.agents_invoked.length} agents`
        : 'No query yet',
      color: typeof mcpData?.confidence === 'number'
        ? confidenceColor(mcpData.confidence)
        : '#888',
    },
  ]

  return (
    <div className="grid grid-cols-3 gap-3">
      {cards.map((card, i) => (
        <motion.div
          key={card.title}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.05 }}
        >
          <Card className="relative overflow-hidden">
            <div className="absolute inset-x-0 top-0 h-0.5" style={{ backgroundColor: card.color }} />
            <div className="flex items-start justify-between">
              <div>
                <div className="mb-1 text-[10px] uppercase tracking-widest text-zinc-500">
                  {card.title}
                </div>
                {isLoading ? (
                  <div className="h-6 w-20 animate-pulse rounded bg-pitwall-muted" />
                ) : (
                  <div className="text-xl font-bold text-white font-mono">{card.value}</div>
                )}
                <div className="mt-1 text-[11px] text-zinc-500">{card.sub}</div>
              </div>
              <card.icon className="h-4 w-4 flex-shrink-0 text-zinc-600" />
            </div>
          </Card>
        </motion.div>
      ))}
    </div>
  )
}
