import { EngineerChat } from '@/components/dashboard/EngineerChat'
import { AgentInsights } from '@/components/dashboard/AgentInsights'
import type { MCPResponse } from '@/types'

interface EngineerPageProps { mcpData: MCPResponse | null }

export function EngineerPage({ mcpData }: EngineerPageProps) {
  return (
    <div className="flex h-full gap-3 overflow-hidden p-3">
      <div className="flex flex-1 flex-col min-h-0">
        <EngineerChat />
      </div>
      <div className="w-80 flex-shrink-0 overflow-y-auto">
        <AgentInsights mcpData={mcpData} />
      </div>
    </div>
  )
}
