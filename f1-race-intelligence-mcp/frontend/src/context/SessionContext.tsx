/**
 * SessionContext — staged loading orchestration.
 *
 * Stage 0: idle
 * Stage 2: session selected → fetch drivers
 * Stage 3: driver selected → fetch laps + stints
 * Stage 4: stage 3 settled → fetch positions + intervals
 * Stage 5: stage 4 settled → fetch weather + race control
 *
 * Location / track telemetry is intentionally NOT part of the stage pipeline.
 * It is fetched as optional background enrichment by the TrackMap component
 * itself, so it can never delay stage completion or block the dashboard.
 */
import {
  createContext, useContext, useState, useCallback,
  useRef, useEffect, type ReactNode,
} from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  getSessions, getDrivers, getLaps, getStints,
  getPositions, getIntervals,
  getWeather, getRaceControl,
} from '@/services/openf1'
import type {
  Session, Driver, LapData, Stint, Position,
  Interval, Weather, RaceControl,
} from '@/types'

export type LoadStage = 0 | 1 | 2 | 3 | 4 | 5

interface SessionState {
  selectedSession: number | null
  selectedDriver: number | null
  circuit: string
  totalLaps: number
  currentLap: number
  loadStage: LoadStage
}

interface SessionContextValue extends SessionState {
  selectSession: (key: number | null) => void
  selectDriver: (num: number | null) => void
  updateMeta: (patch: Partial<Pick<SessionState, 'circuit' | 'totalLaps' | 'currentLap'>>) => void
  // Core data (stage-gated)
  sessions: Session[]
  drivers: Driver[]
  laps: LapData[]
  stints: Stint[]
  positions: Position[]
  intervals: Interval[]
  weather: Weather | null
  raceControl: RaceControl[]
  // Loading flags
  sessionsLoading: boolean
  driversLoading: boolean
  lapsLoading: boolean
  stintsLoading: boolean
  positionsLoading: boolean
  intervalsLoading: boolean
  weatherLoading: boolean
  raceControlLoading: boolean
}

const SessionContext = createContext<SessionContextValue | null>(null)

const BASE_OPTS = {
  retry: 1,
  refetchOnWindowFocus: false,
  staleTime: 30_000,
} as const

export function SessionProvider({ children }: { children: ReactNode }) {
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const mountedRef = useRef(true)

  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      // Clear any pending debounce on unmount so it can't fire into a dead tree
      if (debounceRef.current) clearTimeout(debounceRef.current)
    }
  }, [])

  const [state, setState] = useState<SessionState>({
    selectedSession: null,
    selectedDriver: null,
    circuit: 'default',
    totalLaps: 57,
    currentLap: 1,
    loadStage: 0,
  })

  const selectSession = useCallback((key: number | null) => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => {
      if (!mountedRef.current) return
      setState((prev) => ({
        ...prev,
        selectedSession: key,
        selectedDriver: null,
        loadStage: key ? 2 : 0,
      }))
    }, 500)
  }, [])

  const selectDriver = useCallback((num: number | null) => {
    if (!mountedRef.current) return
    setState((prev) => ({
      ...prev,
      selectedDriver: num,
      loadStage: num ? 3 : 2,
    }))
  }, [])

  const updateMeta = useCallback(
    (patch: Partial<Pick<SessionState, 'circuit' | 'totalLaps' | 'currentLap'>>) => {
      if (!mountedRef.current) return
      setState((prev) => ({ ...prev, ...patch }))
    },
    []
  )

  const { selectedSession: sk, selectedDriver: dn, loadStage } = state

  // ── Stage 1: Sessions ─────────────────────────────────────────────────────
  const { data: sessionsRaw = [], isLoading: sessionsLoading } = useQuery({
    queryKey: ['sessions', new Date().getFullYear()],
    queryFn: async () => {
      const { data } = await getSessions(new Date().getFullYear())
      const races = data.filter((s) => s.session_type === 'Race' || s.session_type === 'race')
      return (races.length > 0 ? races : data).sort((a, b) => b.round_number - a.round_number)
    },
    ...BASE_OPTS,
    staleTime: 5 * 60_000,
    refetchInterval: false as const,
  })

  // ── Stage 2: Drivers ──────────────────────────────────────────────────────
  const { data: drivers = [], isLoading: driversLoading } = useQuery({
    queryKey: ['drivers', sk],
    queryFn: async () => {
      const { data } = await getDrivers(sk!)
      return data.sort((a, b) => a.driver_number - b.driver_number)
    },
    enabled: !!sk && loadStage >= 2,
    ...BASE_OPTS,
    staleTime: 5 * 60_000,
    refetchInterval: false as const,
  })

  // ── Stage 3: Laps + Stints ────────────────────────────────────────────────
  const { data: laps = [], isLoading: lapsLoading } = useQuery({
    queryKey: ['laps', sk, dn],
    queryFn: async () => {
      const { data } = await getLaps(sk!, dn ?? undefined)
      return data.sort((a, b) => a.lap_number - b.lap_number)
    },
    enabled: !!sk && !!dn && loadStage >= 3,
    ...BASE_OPTS,
    refetchInterval: 8_000,
  })

  const { data: stints = [], isLoading: stintsLoading } = useQuery({
    queryKey: ['stints', sk, dn],
    queryFn: async () => {
      const { data } = await getStints(sk!, dn ?? undefined)
      return data.sort((a, b) => a.stint_number - b.stint_number)
    },
    enabled: !!sk && loadStage >= 3,
    ...BASE_OPTS,
    refetchInterval: 10_000,
  })

  // stage3Ready: laps + stints settled (used for lap-dependent charts)
  const stage3Ready = !!dn && !lapsLoading && !stintsLoading

  // Advance to stage 4 when drivers are loaded (positions don't need a driver)
  const driversReady = !!sk && !driversLoading && drivers.length > 0
  useEffect(() => {
    if (driversReady && loadStage === 2 && mountedRef.current) {
      setState((prev) => (prev.loadStage === 2 ? { ...prev, loadStage: 3 } : prev))
    }
  }, [driversReady, loadStage])

  // Advance to stage 4 when laps+stints settle (enables weather/race control)
  useEffect(() => {
    if (stage3Ready && loadStage === 3 && mountedRef.current) {
      setState((prev) => (prev.loadStage === 3 ? { ...prev, loadStage: 4 } : prev))
    }
  }, [stage3Ready, loadStage])

  // ── Stage 4: Positions + Intervals ───────────────────────────────────────
  // Positions are session-wide — they do NOT require a driver to be selected.
  // We gate on loadStage >= 3 (session + drivers loaded) not stage3Ready.
  const { data: positionsRaw = [], isLoading: positionsLoading } = useQuery({
    queryKey: ['positions', sk],
    queryFn: async () => {
      const { data } = await getPositions(sk!)
      const latest: Record<number, Position> = {}
      for (const row of data) latest[row.driver_number] = row
      return Object.values(latest).sort((a, b) => a.position - b.position)
    },
    enabled: !!sk && loadStage >= 3,
    ...BASE_OPTS,
    refetchInterval: 8_000,
  })

  const { data: intervalsRaw = [], isLoading: intervalsLoading } = useQuery({
    queryKey: ['intervals', sk],
    queryFn: async () => {
      const { data } = await getIntervals(sk!)
      const latest: Record<number, Interval> = {}
      for (const row of data) latest[row.driver_number] = row
      return Object.values(latest)
    },
    enabled: !!sk && loadStage >= 3,
    ...BASE_OPTS,
    refetchInterval: 8_000,
  })

  // Stage 4 is complete as soon as positions + intervals have settled.
  const stage4Ready = !!sk && !positionsLoading && !intervalsLoading

  // Advance to stage 5 — guarded so StrictMode double-fire is a no-op
  useEffect(() => {
    if (stage4Ready && loadStage === 4 && mountedRef.current) {
      setState((prev) => (prev.loadStage === 4 ? { ...prev, loadStage: 5 } : prev))
    }
  }, [stage4Ready, loadStage])

  // ── Stage 5: Weather + Race Control ───────────────────────────────────────
  const { data: weatherRaw, isLoading: weatherLoading } = useQuery({
    queryKey: ['weather', sk],
    queryFn: async () => {
      const { data } = await getWeather(sk!)
      return data.length > 0 ? data[data.length - 1] : null
    },
    enabled: !!sk && stage4Ready && loadStage >= 5,
    ...BASE_OPTS,
    refetchInterval: 60_000,
  })

  const { data: raceControlRaw = [], isLoading: raceControlLoading } = useQuery({
    queryKey: ['race_control', sk],
    queryFn: async () => {
      const { data } = await getRaceControl(sk!)
      return data.slice(-20).reverse()
    },
    enabled: !!sk && stage4Ready && loadStage >= 5,
    ...BASE_OPTS,
    refetchInterval: 15_000,
  })

  const value: SessionContextValue = {
    ...state,
    selectSession,
    selectDriver,
    updateMeta,
    sessions: sessionsRaw,
    drivers,
    laps,
    stints,
    positions: positionsRaw,
    intervals: intervalsRaw,
    weather: weatherRaw ?? null,
    raceControl: raceControlRaw,
    sessionsLoading,
    driversLoading,
    lapsLoading,
    stintsLoading,
    positionsLoading,
    intervalsLoading,
    weatherLoading,
    raceControlLoading,
  }

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
}

export function useSession(): SessionContextValue {
  const ctx = useContext(SessionContext)
  if (!ctx) throw new Error('useSession must be used inside <SessionProvider>')
  return ctx
}
