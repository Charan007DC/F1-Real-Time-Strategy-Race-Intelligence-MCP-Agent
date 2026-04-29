/**
 * payloadDebug — structured payload logging for data hydration tracing.
 *
 * Only active in development. Each call logs the component name, the
 * data shape received, and whether key fields are present.
 * This makes it trivial to trace: backend → query → state → widget.
 */

const DEV = import.meta.env.DEV

export function debugPayload(component: string, data: unknown): void {
  if (!DEV) return

  if (data == null) {
    console.debug(`[Payload:${component}] null/undefined`)
    return
  }

  if (Array.isArray(data)) {
    console.debug(`[Payload:${component}] array[${data.length}]`, data[0] ?? '(empty)')
    return
  }

  if (typeof data === 'object') {
    const keys = Object.keys(data as object)
    console.debug(`[Payload:${component}] object{${keys.join(', ')}}`, data)
    return
  }

  console.debug(`[Payload:${component}]`, data)
}

export function debugMCPResponse(response: unknown): void {
  if (!DEV) return
  if (!response || typeof response !== 'object') {
    console.debug('[Payload:MCPResponse] invalid response:', response)
    return
  }
  const r = response as Record<string, unknown>
  console.debug('[Payload:MCPResponse]', {
    agents_invoked: r.agents_invoked,
    confidence: r.confidence,
    warnings: r.warnings,
    result_keys: r.results ? Object.keys(r.results as object) : [],
  })
  if (r.results && typeof r.results === 'object') {
    for (const [agent, result] of Object.entries(r.results as Record<string, unknown>)) {
      const res = result as Record<string, unknown>
      console.debug(`[Payload:MCPResponse:${agent}]`, {
        confidence: res?.confidence,
        reasoning_keys: res?.reasoning ? Object.keys(res.reasoning as object) : [],
        top_level_keys: Object.keys(res ?? {}),
      })
    }
  }
}
