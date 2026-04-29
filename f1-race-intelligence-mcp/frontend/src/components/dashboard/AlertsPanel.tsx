import { motion, AnimatePresence } from 'framer-motion'
import { AlertTriangle, Flag, Zap, Shield } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { LoadingOverlay } from '@/components/ui/Spinner'
import { useSession } from '@/context/SessionContext'
import { flagColor } from '@/lib/utils'

function categoryIcon(category: string) {
  if (category?.toLowerCase().includes('flag')) return Flag
  if (category?.toLowerCase().includes('safety')) return AlertTriangle
  if (category?.toLowerCase().includes('drs')) return Zap
  return Shield
}

function categoryVariant(flag: string | null, message: string): 'danger' | 'warning' | 'info' | 'success' | 'muted' {
  const text = (flag ?? message ?? '').toLowerCase()
  if (text.includes('red') || text.includes('collision')) return 'danger'
  if (text.includes('yellow') || text.includes('safety car') || text.includes('incident')) return 'warning'
  if (text.includes('green') || text.includes('clear')) return 'success'
  if (text.includes('drs') || text.includes('pit')) return 'info'
  return 'muted'
}

export function AlertsPanel() {
  const { selectedSession, raceControl, raceControlLoading, loadStage } = useSession()

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Race Control</CardTitle>
        {raceControl.length > 0 && <Badge variant="info">{raceControl.length} msgs</Badge>}
      </CardHeader>

      {!selectedSession ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-600">Select a session</div>
      ) : loadStage < 5 ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-500">Loading earlier data first…</div>
      ) : raceControlLoading ? (
        <LoadingOverlay label="Loading race control…" />
      ) : raceControl.length === 0 ? (
        <div className="flex h-24 items-center justify-center text-xs text-zinc-600">No race control messages</div>
      ) : (
        <div className="space-y-1.5 overflow-y-auto max-h-72">
          <AnimatePresence>
            {raceControl.map((msg, i) => {
              const Icon = categoryIcon(msg.category)
              const variant = categoryVariant(msg.flag, msg.message)
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="flex items-start gap-2 rounded border border-pitwall-border bg-pitwall-surface px-2 py-2"
                >
                  <Icon className="mt-0.5 h-3 w-3 flex-shrink-0" style={{ color: flagColor(msg.flag) }} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1.5 mb-0.5">
                      {msg.flag && <Badge variant={variant}>{msg.flag}</Badge>}
                      {msg.lap_number && <span className="text-[10px] text-zinc-500">L{msg.lap_number}</span>}
                    </div>
                    <p className="text-[11px] text-zinc-300 leading-tight">{msg.message}</p>
                  </div>
                </motion.div>
              )
            })}
          </AnimatePresence>
        </div>
      )}
    </Card>
  )
}
