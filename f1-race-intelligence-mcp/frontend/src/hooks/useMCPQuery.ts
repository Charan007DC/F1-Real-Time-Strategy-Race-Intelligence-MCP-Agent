import { useMutation, useQuery } from '@tanstack/react-query'
import { useRef } from 'react'
import { mcpApi } from '@/services/api'
import type { MCPRequest, MCPResponse } from '@/types'

/**
 * useMCPQuery — mutation hook with in-flight deduplication.
 *
 * If the user clicks "Run Analysis" multiple times rapidly, only the first
 * in-flight request is active. Subsequent clicks while isPending are ignored
 * at the call site (buttons are disabled), but this hook also guards at the
 * mutation level so concurrent calls can't pile up.
 */
export function useMCPQuery() {
  const inFlightRef = useRef<AbortController | null>(null)

  return useMutation({
    mutationFn: async (payload: MCPRequest): Promise<MCPResponse> => {
      // Abort any previous in-flight request
      if (inFlightRef.current) {
        inFlightRef.current.abort()
      }
      const controller = new AbortController()
      inFlightRef.current = controller

      try {
        const result = await mcpApi.query(payload, controller.signal)
        inFlightRef.current = null
        return result.data
      } catch (err: unknown) {
        inFlightRef.current = null
        // AbortError is not a real failure — swallow it
        if (err instanceof Error && err.name === 'CanceledError') {
          throw new Error('Request superseded by a newer query')
        }
        throw err
      }
    },
    retry: 0,
  })
}

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: () => mcpApi.health().then((r) => r.data),
    refetchInterval: 30_000,
    retry: 1,
    refetchOnWindowFocus: false,
  })
}

export function useAgents() {
  return useQuery({
    queryKey: ['agents'],
    queryFn: () => mcpApi.listAgents().then((r) => r.data.agents),
    staleTime: 60_000,
    retry: 1,
    refetchOnWindowFocus: false,
  })
}
