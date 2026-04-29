import { useState, lazy } from 'react'
import { Routes, Route } from 'react-router-dom'
import { Sidebar } from '@/components/layout/Sidebar'
import { StatusDot } from '@/components/ui/StatusDot'
import { RouteErrorBoundary, WidgetErrorBoundary } from '@/components/ui/ErrorBoundary'
import { RouteSuspense } from '@/components/ui/RouteSuspense'
import { RenderWatchdog } from '@/components/ui/RenderWatchdog'
import { useHealth } from '@/hooks/useMCPQuery'
import { useSession } from '@/context/SessionContext'
import type { MCPResponse } from '@/types'

// ── Eager: Dashboard is the landing page — load immediately ──────────────────
import { Dashboard } from '@/pages/Dashboard'

// ── Lazy: heavy routes — split into separate chunks ──────────────────────────
const TelemetryPage   = lazy(() => import('@/pages/Telemetry').then((m) => ({ default: m.TelemetryPage })))
const StrategyPage    = lazy(() => import('@/pages/Strategy').then((m) => ({ default: m.StrategyPage })))
const OpponentsPage   = lazy(() => import('@/pages/Opponents').then((m) => ({ default: m.OpponentsPage })))
const EventsPage      = lazy(() => import('@/pages/Events').then((m) => ({ default: m.EventsPage })))
const EngineerPage    = lazy(() => import('@/pages/Engineer').then((m) => ({ default: m.EngineerPage })))
const RegulationsPage = lazy(() => import('@/pages/Regulations').then((m) => ({ default: m.RegulationsPage })))

export default function App() {
  const { selectedSession, loadStage } = useSession()
  const [mcpData, setMcpData] = useState<MCPResponse | null>(null)
  const { data: health } = useHealth()

  return (
    <>
      {/* Watchdog sits outside the main tree so it survives any subtree crash */}
      <RenderWatchdog />

      <div className="flex h-screen flex-col overflow-hidden bg-pitwall-bg text-white">
        <header className="flex h-9 flex-shrink-0 items-center justify-between border-b border-pitwall-border bg-pitwall-surface px-4">
          <div className="flex items-center gap-3">
            <span className="text-xs font-bold uppercase tracking-widest text-pitwall-accent">
              PitWallAI
            </span>
            <span className="text-[10px] text-zinc-600">F1 Strategy Intelligence</span>
          </div>
          <div className="flex items-center gap-4">
            {selectedSession && (
              <span className="text-[10px] font-mono text-zinc-500">
                Session {selectedSession} · Stage {loadStage}/5
              </span>
            )}
            <StatusDot
              status={health?.status === 'ok' ? 'online' : 'offline'}
              label={health?.status === 'ok' ? 'MCP Online' : 'MCP Offline'}
            />
          </div>
        </header>

        <div className="flex flex-1 overflow-hidden">
          <WidgetErrorBoundary name="Sidebar" fallback="Navigation unavailable" silent>
            <Sidebar />
          </WidgetErrorBoundary>

          <main className="flex-1 overflow-hidden">
            <Routes>
              {/* Dashboard — eager, no Suspense needed */}
              <Route path="/" element={
                <RouteErrorBoundary routeName="Dashboard">
                  <Dashboard mcpData={mcpData} onMcpData={setMcpData} />
                </RouteErrorBoundary>
              } />

              {/* Lazy routes — each wrapped in Suspense + ErrorBoundary */}
              <Route path="/telemetry" element={
                <RouteErrorBoundary routeName="Telemetry">
                  <RouteSuspense>
                    <TelemetryPage />
                  </RouteSuspense>
                </RouteErrorBoundary>
              } />

              <Route path="/strategy" element={
                <RouteErrorBoundary routeName="Strategy">
                  <RouteSuspense>
                    <StrategyPage mcpData={mcpData} />
                  </RouteSuspense>
                </RouteErrorBoundary>
              } />

              <Route path="/opponents" element={
                <RouteErrorBoundary routeName="Opponents">
                  <RouteSuspense>
                    <OpponentsPage />
                  </RouteSuspense>
                </RouteErrorBoundary>
              } />

              <Route path="/events" element={
                <RouteErrorBoundary routeName="Events">
                  <RouteSuspense>
                    <EventsPage />
                  </RouteSuspense>
                </RouteErrorBoundary>
              } />

              <Route path="/engineer" element={
                <RouteErrorBoundary routeName="Engineer">
                  <RouteSuspense>
                    <EngineerPage mcpData={mcpData} />
                  </RouteSuspense>
                </RouteErrorBoundary>
              } />

              <Route path="/regulations" element={
                <RouteErrorBoundary routeName="Regulations">
                  <RouteSuspense>
                    <RegulationsPage />
                  </RouteSuspense>
                </RouteErrorBoundary>
              } />
            </Routes>
          </main>
        </div>
      </div>
    </>
  )
}
