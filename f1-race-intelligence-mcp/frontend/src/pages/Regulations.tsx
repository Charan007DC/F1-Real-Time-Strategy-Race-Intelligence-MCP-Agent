import { useState } from 'react'
import { Search, BookOpen } from 'lucide-react'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Spinner } from '@/components/ui/Spinner'
import { useMCPQuery } from '@/hooks/useMCPQuery'

interface RegResult {
  text: string
  metadata: { source?: string; page?: number }
  score: number
}

export function RegulationsPage(_: { state?: unknown }) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<RegResult[]>([])
  const { mutateAsync: runQuery, isPending } = useMCPQuery()

  async function search() {
    if (!query.trim()) return
    const res = await runQuery({
      query: `Regulations query: ${query}`,
      session_id: `regs-${Date.now()}`,
      context: {},
    })
    const engineerResult = res.results?.race_engineer_agent
    const passages: RegResult[] = engineerResult?.regulation_passages ?? []
    setResults(passages)
  }

  return (
    <div className="flex h-full flex-col gap-3 overflow-y-auto p-3">
      <div className="flex items-center gap-2">
        <BookOpen className="h-4 w-4 text-pitwall-accent" />
        <h2 className="text-sm font-semibold text-white">FIA Regulations RAG</h2>
      </div>

      <div className="flex gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
          <input type="text" value={query} onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && search()}
            placeholder="Search FIA regulations… e.g. 'mandatory pit stop rules'"
            className="w-full rounded border border-pitwall-border bg-pitwall-surface py-2 pl-9 pr-3 text-xs text-white placeholder-zinc-600 focus:border-pitwall-accent focus:outline-none" />
        </div>
        <button onClick={search} disabled={isPending || !query.trim()}
          className="rounded bg-pitwall-accent px-4 py-2 text-xs font-semibold text-white hover:opacity-80 disabled:opacity-40">
          {isPending ? <Spinner className="h-3.5 w-3.5" /> : 'Search'}
        </button>
      </div>

      {results.length === 0 && !isPending && (
        <div className="flex h-48 flex-col items-center justify-center gap-2 text-zinc-600">
          <BookOpen className="h-8 w-8 opacity-30" />
          <p className="text-xs">{query ? 'No results — ensure FIA PDFs are ingested' : 'Enter a query to search regulations'}</p>
          <p className="text-[10px] text-zinc-700">Run: python -m rag.ingestion --docs-dir ./data/regulations</p>
        </div>
      )}

      <div className="space-y-3">
        {results.map((r, i) => (
          <Card key={i}>
            <div className="mb-2 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Badge variant="info">#{i + 1}</Badge>
                {r.metadata?.source && <span className="text-[10px] text-zinc-500">{r.metadata.source}</span>}
                {r.metadata?.page && <span className="text-[10px] text-zinc-600">p.{r.metadata.page}</span>}
              </div>
              <span className="text-[10px] font-mono text-zinc-500">{(r.score * 100).toFixed(0)}% match</span>
            </div>
            <p className="text-xs text-zinc-300 leading-relaxed">{r.text}</p>
          </Card>
        ))}
      </div>
    </div>
  )
}
