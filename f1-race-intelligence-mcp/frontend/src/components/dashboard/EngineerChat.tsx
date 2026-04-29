import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Bot, User } from 'lucide-react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Spinner } from '@/components/ui/Spinner'
import { confidenceColor } from '@/lib/utils'
import { debugMCPResponse } from '@/lib/payloadDebug'
import { useMCPQuery } from '@/hooks/useMCPQuery'
import { useSession } from '@/context/SessionContext'
import type { ChatMessage, MCPResponse } from '@/types'

const QUICK_QUERIES = [
  'Analyze tire degradation and recommend pit window',
  'Should we undercut the car ahead?',
  'What is the safety car risk?',
  'Assess competitor threat levels',
  'Generate race engineer command',
]

interface EngineerChatProps {
  /** Called with every MCP response so parent can update strategy cards */
  onResponse?: (response: MCPResponse) => void
}

export function EngineerChat({ onResponse }: EngineerChatProps) {
  const { selectedSession, selectedDriver, totalLaps, circuit, currentLap } = useSession()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)
  const { mutateAsync: query, isPending } = useMCPQuery()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function sendMessage(text: string) {
    if (!text.trim() || isPending) return

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: text.trim(),
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, userMsg])
    setInput('')

    try {
      const response = await query({
        query: text.trim(),
        session_id: `chat-${Date.now()}`,
        context: {
          session_key: selectedSession ?? undefined,
          driver_number: selectedDriver ?? undefined,
          total_laps: totalLaps,
          circuit,
          current_lap: currentLap,
        },
      })

      const summaries: string[] = []
      for (const [agentName, result] of Object.entries(response.results)) {
        const reasoning = result?.reasoning
        if (reasoning?.summary) {
          summaries.push(`**${agentName.replace(/_/g, ' ')}**: ${reasoning.summary}`)
        }
      }

      const content = summaries.length
        ? summaries.join('\n\n')
        : response.warnings?.length
        ? `Warnings: ${response.warnings.join('; ')}`
        : 'Analysis complete — no summary available.'

      // Propagate full response to parent so StrategyCards + AgentInsights update
      onResponse?.(response)
      debugMCPResponse(response)

      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: 'assistant',
          content,
          timestamp: new Date(),
          agentsInvoked: response.agents_invoked,
          confidence: response.confidence,
        },
      ])
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err)
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: 'assistant', content: `Error: ${msg}`, timestamp: new Date() },
      ])
    }
  }

  return (
    <Card className="flex h-full flex-col">
      <CardHeader>
        <div className="flex items-center gap-2">
          <Bot className="h-4 w-4 text-pitwall-accent" />
          <CardTitle>AI Race Engineer</CardTitle>
        </div>
        <Badge variant={selectedSession ? 'success' : 'muted'}>
          {selectedSession ? 'LIVE' : 'NO SESSION'}
        </Badge>
      </CardHeader>

      <div className="mb-3 flex flex-wrap gap-1.5">
        {QUICK_QUERIES.map((q) => (
          <button
            key={q}
            onClick={() => sendMessage(q)}
            disabled={isPending}
            className="rounded border border-pitwall-border px-2 py-1 text-[10px] text-zinc-400 hover:border-pitwall-accent hover:text-white transition-colors disabled:opacity-40"
          >
            {q}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-y-auto space-y-3 min-h-0 pr-1">
        {messages.length === 0 && (
          <div className="flex h-24 items-center justify-center text-xs text-zinc-600">
            Ask the AI race engineer anything about the current session
          </div>
        )}
        <AnimatePresence>
          {messages.map((msg) => (
            <motion.div
              key={msg.id}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex gap-2 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}
            >
              <div className={`flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full ${msg.role === 'user' ? 'bg-pitwall-accent' : 'bg-pitwall-muted'}`}>
                {msg.role === 'user' ? <User className="h-3 w-3 text-white" /> : <Bot className="h-3 w-3 text-pitwall-teal" />}
              </div>
              <div className={`max-w-[85%] ${msg.role === 'user' ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
                <div className={`rounded-lg px-3 py-2 text-xs leading-relaxed ${msg.role === 'user' ? 'bg-pitwall-accent/20 text-white' : 'bg-pitwall-surface border border-pitwall-border text-zinc-300'}`}>
                  {msg.content.split('\n\n').map((para, i) => (
                    <p key={i} className={i > 0 ? 'mt-2' : ''}>
                      {para.startsWith('**') ? (
                        <>
                          <span className="font-semibold text-white">{para.match(/\*\*(.*?)\*\*/)?.[1]}</span>
                          {para.replace(/\*\*(.*?)\*\*:/, ':')}
                        </>
                      ) : para}
                    </p>
                  ))}
                </div>
                {msg.agentsInvoked && msg.agentsInvoked.length > 0 && (
                  <div className="flex flex-wrap gap-1">
                    {msg.agentsInvoked.map((a) => (
                      <Badge key={a} variant="info">{a.replace('_agent', '').replace(/_/g, ' ')}</Badge>
                    ))}
                    {msg.confidence != null && (
                      <span className="text-[10px] font-mono" style={{ color: confidenceColor(msg.confidence) }}>
                        {(msg.confidence * 100).toFixed(0)}% conf
                      </span>
                    )}
                  </div>
                )}
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {isPending && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-2 text-xs text-zinc-500">
            <Spinner className="h-3 w-3" />
            Agents reasoning…
          </motion.div>
        )}
        <div ref={bottomRef} />
      </div>

      <div className="mt-3 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && sendMessage(input)}
          placeholder="Ask the race engineer…"
          disabled={isPending}
          className="flex-1 rounded border border-pitwall-border bg-pitwall-surface px-3 py-2 text-xs text-white placeholder-zinc-600 focus:border-pitwall-accent focus:outline-none disabled:opacity-50"
        />
        <button
          onClick={() => sendMessage(input)}
          disabled={isPending || !input.trim()}
          className="flex h-8 w-8 items-center justify-center rounded bg-pitwall-accent text-white transition-opacity hover:opacity-80 disabled:opacity-40"
        >
          <Send className="h-3.5 w-3.5" />
        </button>
      </div>
    </Card>
  )
}
