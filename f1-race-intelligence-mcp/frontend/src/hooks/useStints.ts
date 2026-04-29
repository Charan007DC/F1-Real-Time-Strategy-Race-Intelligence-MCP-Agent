import { useQuery } from '@tanstack/react-query'
import { getStints } from '@/services/openf1'

export function useStints(sessionKey: number | null, driverNumber?: number) {
  return useQuery({
    queryKey: ['stints', sessionKey, driverNumber],
    queryFn: async () => {
      const { data } = await getStints(sessionKey!, driverNumber)
      console.debug('[useStints] session:', sessionKey, 'driver:', driverNumber, 'count:', data.length)
      return data.sort((a, b) => a.stint_number - b.stint_number)
    },
    enabled: !!sessionKey,
    refetchInterval: 4_000,
    retry: 1,
  })
}
