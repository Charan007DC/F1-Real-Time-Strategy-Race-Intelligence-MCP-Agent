import { motion } from 'framer-motion'
import { WidgetErrorBoundary } from '@/components/ui/ErrorBoundary'
import { StressTest } from '@/components/ui/StressTest'
import { StrategyCards } from '@/components/dashboard/StrategyCards'
import { TrackMap } from '@/components/dashboard/TrackMap'
import { GapTable } from '@/components/dashboard/GapTable'
import { PaceChart } from '@/components/charts/PaceChart'
import { TireDegradationChart } from '@/components/charts/TireDegradationChart'
import { WeatherPanel } from '@/components/charts/WeatherPanel'
import { AlertsPanel } from '@/components/dashboard/AlertsPanel'
import { EngineerChat } from '@/components/dashboard/EngineerChat'
import { AgentInsights } from '@/components/dashboard/AgentInsights'
import type { MCPResponse } from '@/types'

interface DashboardProps {
  mcpData: MCPResponse | null
  onMcpData: (data: MCPResponse) => void
}

export function Dashboard({ mcpData, onMcpData: _onMcpData }: DashboardProps) {
  return (
    <div className="flex h-full gap-3 overflow-hidden p-3">
      {/* CENTER */}
      <div className="flex flex-1 flex-col gap-3 overflow-y-auto min-w-0">
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          <WidgetErrorBoundary name="StrategyCards" fallback="Strategy overview unavailable">
            <StrategyCards mcpData={mcpData} isLoading={false} />
          </WidgetErrorBoundary>
        </motion.div>

        <div className="grid grid-cols-2 gap-3">
          <WidgetErrorBoundary name="TrackMap" fallback="Track telemetry unavailable">
            <TrackMap />
          </WidgetErrorBoundary>
          <WidgetErrorBoundary name="GapTable" fallback="Race order unavailable">
            <GapTable />
          </WidgetErrorBoundary>
        </div>

        <WidgetErrorBoundary name="PaceChart" fallback="Pace chart unavailable">
          <PaceChart />
        </WidgetErrorBoundary>

        <div className="grid grid-cols-2 gap-3">
          <WidgetErrorBoundary name="TireDegradation" fallback="Tire degradation chart unavailable">
            <TireDegradationChart />
          </WidgetErrorBoundary>
          <WidgetErrorBoundary name="WeatherPanel" fallback="Weather data unavailable">
            <WeatherPanel />
          </WidgetErrorBoundary>
        </div>

        <WidgetErrorBoundary name="AlertsPanel" fallback="Race control unavailable">
          <AlertsPanel />
        </WidgetErrorBoundary>
      </div>

      {/* RIGHT PANEL */}
      <div className="flex w-80 flex-shrink-0 flex-col gap-3 overflow-y-auto">
        <div className="flex-1 min-h-0" style={{ minHeight: 400 }}>
          <WidgetErrorBoundary name="EngineerChat" fallback="AI Race Engineer temporarily unavailable">
            <EngineerChat onResponse={_onMcpData} />
          </WidgetErrorBoundary>
        </div>
        <WidgetErrorBoundary name="AgentInsights" fallback="Agent insights unavailable">
          <AgentInsights mcpData={mcpData} />
        </WidgetErrorBoundary>
      </div>

      {/* Dev-only stress test panel — bomb widget is inside a boundary */}
      <WidgetErrorBoundary name="StressTestBomb" fallback="Widget crash contained ✓" silent={false}>
        <StressTest />
      </WidgetErrorBoundary>
    </div>
  )
}
