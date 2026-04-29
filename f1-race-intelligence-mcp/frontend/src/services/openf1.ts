/**
 * OpenF1 API client with rate limiting and retry logic.
 *
 * OpenF1 free tier limits: ~60 requests/minute
 * Strategy: throttle concurrent requests, exponential backoff on 429
 */
import axios, { type AxiosResponse, type AxiosError } from 'axios'
import type {
  Session, Driver, LapData, Stint, Position,
  Interval, CarData, Location, Weather, RaceControl, PitStop,
} from '@/types'

// ── Request throttling ────────────────────────────────────────────────────────

let activeRequests = 0
const MAX_CONCURRENT = 2
const requestQueue: Array<() => void> = []

function acquireSlot(): Promise<void> {
  return new Promise((resolve) => {
    if (activeRequests < MAX_CONCURRENT) {
      activeRequests++
      resolve()
    } else {
      requestQueue.push(() => {
        activeRequests++
        resolve()
      })
    }
  })
}

function releaseSlot() {
  activeRequests--
  const next = requestQueue.shift()
  if (next) next()
}

// ── Axios client with retry + backoff ─────────────────────────────────────────

const f1Client = axios.create({
  baseURL: '/openf1',
  timeout: 30_000,
})

f1Client.interceptors.request.use(async (config) => {
  await acquireSlot()
  return config
})

f1Client.interceptors.response.use(
  (res: AxiosResponse) => {
    releaseSlot()
    // Defensive: OpenF1 always returns an array
    if (import.meta.env.DEV) {
      const shape = Array.isArray(res.data)
        ? `array[${res.data.length}]`
        : `${typeof res.data} — UNEXPECTED`
      console.debug(`[OpenF1] ${res.config.url} → ${shape}`, res.config.params)
    }
    if (!Array.isArray(res.data)) {
      console.warn('[OpenF1] Non-array response from', res.config.url, res.data)
      res.data = []
    }
    return res
  },
  async (err: AxiosError) => {
    releaseSlot()
    const status = err.response?.status
    const url = err.config?.url ?? 'unknown'

    // Exponential backoff on 429 rate limit
    if (status === 429) {
      const retryAfter = Number(err.response?.headers?.['retry-after']) || 2
      const backoff = Math.min(retryAfter * 1000, 5000)
      console.warn(`[OpenF1] 429 ${url} — backing off ${backoff}ms`)
      await new Promise((r) => setTimeout(r, backoff))
      // Retry once
      if (!err.config) throw err
      return f1Client.request(err.config)
    }

    const msg = (err.response?.data as any)?.detail ?? (err.response?.data as any)?.message ?? err.message
    console.error(`[OpenF1] ${status ?? 'ERR'} ${url}:`, msg)
    return Promise.reject(new Error(`OpenF1 ${url}: ${msg}`))
  }
)

// ── API methods ───────────────────────────────────────────────────────────────

export const getSessions = (year?: number): Promise<AxiosResponse<Session[]>> =>
  f1Client.get('/sessions', { params: year ? { year } : {} })

export const getSession = (sessionKey: number): Promise<AxiosResponse<Session[]>> =>
  f1Client.get('/sessions', { params: { session_key: sessionKey } })

export const getDrivers = (sessionKey: number): Promise<AxiosResponse<Driver[]>> =>
  f1Client.get('/drivers', { params: { session_key: sessionKey } })

export const getLaps = (
  sessionKey: number,
  driverNumber?: number
): Promise<AxiosResponse<LapData[]>> =>
  f1Client.get('/laps', {
    params: {
      session_key: sessionKey,
      ...(driverNumber != null ? { driver_number: driverNumber } : {}),
    },
  })

export const getStints = (
  sessionKey: number,
  driverNumber?: number
): Promise<AxiosResponse<Stint[]>> =>
  f1Client.get('/stints', {
    params: {
      session_key: sessionKey,
      ...(driverNumber != null ? { driver_number: driverNumber } : {}),
    },
  })

export const getPositions = (sessionKey: number): Promise<AxiosResponse<Position[]>> =>
  f1Client.get('/position', { params: { session_key: sessionKey } })

export const getIntervals = (sessionKey: number): Promise<AxiosResponse<Interval[]>> =>
  f1Client.get('/intervals', { params: { session_key: sessionKey } })

export const getCarData = (
  sessionKey: number,
  driverNumber: number
): Promise<AxiosResponse<CarData[]>> =>
  f1Client.get('/car_data', {
    params: { session_key: sessionKey, driver_number: driverNumber },
  })

export const getLocation = (
  sessionKey: number,
  driverNumber: number
): Promise<AxiosResponse<Location[]>> =>
  f1Client.get('/location', {
    params: { session_key: sessionKey, driver_number: driverNumber },
  })

export const getWeather = (sessionKey: number): Promise<AxiosResponse<Weather[]>> =>
  f1Client.get('/weather', { params: { session_key: sessionKey } })

export const getRaceControl = (sessionKey: number): Promise<AxiosResponse<RaceControl[]>> =>
  f1Client.get('/race_control', { params: { session_key: sessionKey } })

export const getPitStops = (
  sessionKey: number,
  driverNumber?: number
): Promise<AxiosResponse<PitStop[]>> =>
  f1Client.get('/pit', {
    params: {
      session_key: sessionKey,
      ...(driverNumber != null ? { driver_number: driverNumber } : {}),
    },
  })
