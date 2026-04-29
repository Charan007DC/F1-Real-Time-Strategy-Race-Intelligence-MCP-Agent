/**
 * FastAPI MCP backend client.
 * All calls go through the Vite proxy at /api → http://127.0.0.1:8000
 */
import axios from 'axios'
import type { MCPRequest, MCPResponse } from '@/types'

const mcpClient = axios.create({
  baseURL: '/api',
  timeout: 60_000,
  headers: { 'Content-Type': 'application/json' },
})

mcpClient.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg = err.response?.data?.detail ?? err.message
    return Promise.reject(new Error(msg))
  }
)

export const mcpApi = {
  health: () =>
    mcpClient.get<{ status: string; agents: string[]; tools: string[] }>('/health'),

  listAgents: () =>
    mcpClient.get<{ agents: string[] }>('/mcp/agents'),

  listTools: () =>
    mcpClient.get<{ tools: string[] }>('/mcp/tools'),

  query: (payload: MCPRequest, signal?: AbortSignal) =>
    mcpClient.post<MCPResponse>('/mcp/query', payload, { signal }),
}
