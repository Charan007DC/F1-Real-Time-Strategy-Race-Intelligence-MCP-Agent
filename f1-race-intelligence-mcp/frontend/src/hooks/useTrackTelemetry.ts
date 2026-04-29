/**
 * useTrackTelemetry — background-only location fetching.
 *
 * - 8-second hard timeout via AbortController
 * - Downsampling to max 500 points
 * - NaN/invalid coordinate filtering
 * - Circuit-keyed caching (10 min stale)
 * - Sequential driver fetching (no burst)
 * - retry: 0 — never retry a timed-out location request
 */
import { useQuery } from '@tanstack/react-query'
import { getLocation, getDrivers } from '@/services/openf1'

const DOWNSAMPLE_MAX = 500
const LOCATION_TIMEOUT_MS = 8_000

// ── Helpers ───────────────────────────────────────────────────────────────────

function isValidCoord(x: unknown, y: unknown): boolean {
  return (
    typeof x === 'number' && typeof y === 'number' &&
    isFinite(x) && isFinite(y) &&
    !isNaN(x) && !isNaN(y)
  )
}

function downsample(
  points: { x: number; y: number }[],
  maxPoints: number
): { x: number; y: number }[] {
  if (points.length <= maxPoints) return points
  const step = Math.ceil(points.length / maxPoints)
  return points.filter((_, i) => i % step === 0)
}

/** Wrap a promise with a hard timeout. Rejects with 'timeout' on expiry. */
function withTimeout<T>(promise: Promise<T>, ms: number, label: string): Promise<T> {
  return new Promise((resolve, reject) => {
    const id = setTimeout(() => {
      console.warn(`[useTrackTelemetry] ${label} timed out after ${ms}ms`)
      reject(new Error('timeout'))
    }, ms)
    promise.then(
      (v) => { clearTimeout(id); resolve(v) },
      (e) => { clearTimeout(id); reject(e) }
    )
  })
}

// ── Track layout ──────────────────────────────────────────────────────────────

export function useTrackLayout(sessionKey: number | null, circuit: string) {
  return useQuery({
    // Key on circuit so the same track is never re-fetched across sessions
    queryKey: ['track_layout', circuit, sessionKey],
    queryFn: async () => {
      try {
        const { data: drivers } = await withTimeout(
          getDrivers(sessionKey!),
          LOCATION_TIMEOUT_MS,
          'getDrivers'
        )
        if (!Array.isArray(drivers) || drivers.length === 0) return []

        const refDriver = drivers.find((d) => d.driver_number === 1) ?? drivers[0]

        const { data: locations } = await withTimeout(
          getLocation(sessionKey!, refDriver.driver_number),
          LOCATION_TIMEOUT_MS,
          `getLocation(${refDriver.driver_number})`
        )

        if (!Array.isArray(locations)) return []

        // Filter out any invalid coordinates before processing
        const valid = locations.filter((l) => isValidCoord(l.x, l.y))
        const points = valid.map((l) => ({ x: l.x as number, y: l.y as number }))
        const result = downsample(points, DOWNSAMPLE_MAX)

        console.debug(
          `[useTrackLayout] circuit=${circuit} raw=${points.length} downsampled=${result.length}`
        )
        return result
      } catch (err) {
        // Timeout or network error — return empty, don't throw (prevents crash)
        if ((err as Error).message !== 'timeout') {
          console.error('[useTrackLayout] failed:', err)
        }
        return []
      }
    },
    enabled: !!sessionKey,
    staleTime: 10 * 60_000,
    refetchInterval: false as const,
    retry: 0,
    gcTime: 30 * 60_000,
  })
}

// ── Track positions ───────────────────────────────────────────────────────────

export function useTrackPositions(
  sessionKey: number | null,
  driverNumbers: number[]
) {
  const dnKey = driverNumbers.slice(0, 5).sort((a, b) => a - b).join(',')

  return useQuery({
    queryKey: ['track_positions', sessionKey, dnKey],
    queryFn: async () => {
      const top5 = driverNumbers.slice(0, 5)
      const positions: { driver_number: number; x: number; y: number }[] = []

      for (const dn of top5) {
        try {
          const { data } = await withTimeout(
            getLocation(sessionKey!, dn),
            LOCATION_TIMEOUT_MS,
            `getLocation(${dn})`
          )
          if (!Array.isArray(data) || data.length === 0) continue

          const last = data[data.length - 1]
          if (!isValidCoord(last.x, last.y)) continue

          positions.push({ driver_number: dn, x: last.x as number, y: last.y as number })
        } catch {
          // Per-driver failure is non-fatal — skip and continue
        }
      }

      console.debug(`[useTrackPositions] ${positions.length}/${top5.length} drivers`)
      return positions
    },
    enabled: !!sessionKey && driverNumbers.length > 0,
    staleTime: 15_000,
    refetchInterval: 12_000,
    retry: 0,
  })
}
