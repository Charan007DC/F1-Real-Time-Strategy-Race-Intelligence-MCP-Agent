import { useQuery } from '@tanstack/react-query'
import { getLaps } from '@/services/openf1'

export function useLaps(sessionKey: number | null, driverNumber?: number) {
  return useQuery({
    queryKey: ['laps', sessionKey, driverNumber],
    queryFn: async () => {
      const { data } = await getLaps(sessionKey!, driverNumber)
      console.debug('[useLaps] session:', sessionKey, 'driver:', driverNumber, 'rows:', data.length)
      return data.sort((a, b) => a.lap_number - b.lap_number)
    },
    enabled: !!sessionKey,
    refetchInterval: 2_000,
    retry: 1,
  })
}

/**
 * Build multi-driver pace chart data.
 * Returns rows shaped as: { lap: number, "1": 91.2, "44": 91.8, ... }
 */
export function useMultiDriverLaps(
  sessionKey: number | null,
  driverNumbers: number[]
) {
  // Stable serialised key so React Query doesn't re-run on every render
  const dnKey = driverNumbers.slice().sort((a, b) => a - b).join(',')

  return useQuery({
    queryKey: ['laps-multi', sessionKey, dnKey],
    queryFn: async () => {
      const results = await Promise.all(
        driverNumbers.map((dn) =>
          getLaps(sessionKey!, dn).then((r) => {
            console.debug('[useMultiDriverLaps] driver:', dn, 'laps:', r.data.length)
            return { dn, laps: r.data }
          })
        )
      )

      const lapMap: Record<number, Record<string, number>> = {}
      for (const { dn, laps } of results) {
        for (const lap of laps) {
          if (lap.lap_duration == null || lap.lap_duration <= 0) continue
          if (!lapMap[lap.lap_number]) lapMap[lap.lap_number] = { lap: lap.lap_number }
          lapMap[lap.lap_number][String(dn)] = lap.lap_duration
        }
      }

      const rows = Object.values(lapMap).sort((a, b) => a.lap - b.lap)
      console.debug('[useMultiDriverLaps] chart rows:', rows.length)
      return rows
    },
    // Only run when we have a session AND at least one driver number
    enabled: !!sessionKey && driverNumbers.length > 0,
    refetchInterval: 2_000,
    retry: 1,
  })
}
