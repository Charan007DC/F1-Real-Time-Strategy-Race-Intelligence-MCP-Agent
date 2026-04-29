import { useQuery } from '@tanstack/react-query'
import { getCarData } from '@/services/openf1'

export function useCarData(sessionKey: number | null, driverNumber: number | null) {
  return useQuery({
    queryKey: ['car_data', sessionKey, driverNumber],
    queryFn: async () => {
      const { data } = await getCarData(sessionKey!, driverNumber!)
      if (!Array.isArray(data)) return []
      return data.slice(-100)
    },
    enabled: !!sessionKey && !!driverNumber,
    // React Query cleans up its own intervals on unmount — no manual cleanup needed.
    // refetchInterval is set here; React Query cancels it when the component unmounts.
    refetchInterval: 2_000,
    retry: 1,
    staleTime: 1_000,
    refetchOnWindowFocus: false,
  })
}
