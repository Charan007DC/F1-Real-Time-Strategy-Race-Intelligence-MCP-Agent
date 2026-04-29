/**
 * TrackMap — hardened, non-blocking track visualisation.
 *
 * Crash-safe guarantees:
 * - All coordinate arrays are NaN-filtered before use
 * - SVG path generation is guarded against empty/invalid input
 * - setState after unmount is prevented via isMounted ref
 * - Timeout fallback after 8 seconds
 * - Wrapped in WidgetErrorBoundary at call site (Dashboard.tsx)
 */
import { useMemo, useEffect, useRef, useState } from 'react'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Spinner } from '@/components/ui/Spinner'
import { useSession } from '@/context/SessionContext'
import { useTrackLayout, useTrackPositions } from '@/hooks/useTrackTelemetry'
import { teamColor } from '@/lib/utils'

const SVG_SIZE = 300
const TIMEOUT_MS = 8_000

// ── Coordinate helpers ────────────────────────────────────────────────────────

function isFiniteNum(v: unknown): v is number {
  return typeof v === 'number' && isFinite(v) && !isNaN(v)
}

function filterValidPoints(
  pts: { x: number; y: number }[]
): { x: number; y: number }[] {
  return pts.filter((p) => isFiniteNum(p.x) && isFiniteNum(p.y))
}

function normalise(
  rawPoints: { x: number; y: number }[],
  size: number
): { x: number; y: number }[] {
  const points = filterValidPoints(rawPoints)
  if (points.length < 2) return []

  const xs = points.map((p) => p.x)
  const ys = points.map((p) => p.y)
  const minX = Math.min(...xs), maxX = Math.max(...xs)
  const minY = Math.min(...ys), maxY = Math.max(...ys)
  const rangeX = maxX - minX || 1
  const rangeY = maxY - minY || 1
  const scale = (size - 40) / Math.max(rangeX, rangeY)
  const offX = (size - rangeX * scale) / 2
  const offY = (size - rangeY * scale) / 2

  return points.map((p) => ({
    x: (p.x - minX) * scale + offX,
    y: size - ((p.y - minY) * scale + offY),
  }))
}

function buildSvgPath(normPoints: { x: number; y: number }[]): string {
  if (normPoints.length < 2) return ''
  try {
    return (
      normPoints
        .map((p, i) => {
          if (!isFiniteNum(p.x) || !isFiniteNum(p.y)) return null
          return `${i === 0 ? 'M' : 'L'}${p.x.toFixed(1)},${p.y.toFixed(1)}`
        })
        .filter(Boolean)
        .join(' ') + ' Z'
    )
  } catch {
    return ''
  }
}

// ── Component ─────────────────────────────────────────────────────────────────

export function TrackMap() {
  const { selectedSession, selectedDriver, circuit, drivers, loadStage } = useSession()
  const isMounted = useRef(true)

  useEffect(() => {
    isMounted.current = true
    return () => { isMounted.current = false }
  }, [])

  const locationEnabled = !!selectedSession && loadStage >= 4

  const {
    data: layoutRaw = [],
    isLoading: layoutLoading,
    isFetched: layoutFetched,
  } = useTrackLayout(locationEnabled ? selectedSession : null, circuit)

  const driverNumbers = useMemo(
    () => drivers.slice(0, 5).map((d) => d.driver_number),
    [drivers]
  )

  const { data: trackPositionsRaw = [] } = useTrackPositions(
    locationEnabled ? selectedSession : null,
    driverNumbers
  )

  // ── Timeout state — set only while mounted ────────────────────────────────
  const [timedOut, setTimedOut] = useState(false)

  useEffect(() => {
    if (!locationEnabled || layoutFetched) {
      if (isMounted.current) setTimedOut(false)
      return
    }
    const id = setTimeout(() => {
      if (isMounted.current) setTimedOut(true)
    }, TIMEOUT_MS)
    return () => clearTimeout(id)
  }, [locationEnabled, layoutFetched])

  useEffect(() => {
    if (isMounted.current) setTimedOut(false)
  }, [selectedSession])

  // ── Derived geometry — all guarded ───────────────────────────────────────
  const normLayout = useMemo(() => normalise(layoutRaw, SVG_SIZE), [layoutRaw])
  const trackPath = useMemo(() => buildSvgPath(normLayout), [normLayout])

  const normPositions = useMemo(() => {
    if (!trackPositionsRaw.length || !layoutRaw.length) return []
    const validLayout = filterValidPoints(layoutRaw)
    if (validLayout.length < 2) return []

    const xs = validLayout.map((p) => p.x)
    const ys = validLayout.map((p) => p.y)
    const minX = Math.min(...xs), maxX = Math.max(...xs)
    const minY = Math.min(...ys), maxY = Math.max(...ys)
    const rangeX = maxX - minX || 1
    const rangeY = maxY - minY || 1
    const scale = (SVG_SIZE - 40) / Math.max(rangeX, rangeY)
    const offX = (SVG_SIZE - rangeX * scale) / 2
    const offY = (SVG_SIZE - rangeY * scale) / 2

    return trackPositionsRaw
      .filter((p) => isFiniteNum(p.x) && isFiniteNum(p.y))
      .map((p) => ({
        ...p,
        nx: (p.x - minX) * scale + offX,
        ny: SVG_SIZE - ((p.y - minY) * scale + offY),
      }))
      .filter((p) => isFiniteNum(p.nx) && isFiniteNum(p.ny))
  }, [trackPositionsRaw, layoutRaw])

  const driverMap = useMemo(() => {
    const m: Record<number, { acronym: string; color: string }> = {}
    drivers.forEach((d) => {
      m[d.driver_number] = {
        acronym: d.name_acronym ?? `#${d.driver_number}`,
        color: teamColor(d.team_colour),
      }
    })
    return m
  }, [drivers])

  // ── Render ────────────────────────────────────────────────────────────────

  const renderBody = () => {
    if (!selectedSession) {
      return <Placeholder label="Select a session" />
    }
    if (loadStage < 4) {
      return <Placeholder label="Loading strategy data…" dim />
    }
    if (timedOut && normLayout.length === 0) {
      return (
        <div className="flex h-48 flex-col items-center justify-center gap-2">
          <span className="text-xs text-zinc-500">Track telemetry delayed</span>
          <span className="text-[10px] text-zinc-700">GPS data unavailable for this session</span>
        </div>
      )
    }
    if (layoutLoading && normLayout.length === 0) {
      return (
        <div className="flex h-48 flex-col items-center justify-center gap-2">
          <Spinner className="h-4 w-4" />
          <span className="text-[10px] text-zinc-600">Loading track…</span>
        </div>
      )
    }
    if (normLayout.length === 0) {
      return <Placeholder label="No location data for this session" />
    }
    if (!trackPath) {
      return <Placeholder label="Track path unavailable" />
    }

    return (
      <svg
        viewBox={`0 0 ${SVG_SIZE} ${SVG_SIZE}`}
        className="w-full"
        style={{ maxHeight: 280 }}
        aria-label="Circuit track map"
      >
        <path
          d={trackPath}
          fill="none"
          stroke="#2a2a3a"
          strokeWidth="8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d={trackPath}
          fill="none"
          stroke="#3a3a4a"
          strokeWidth="4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        {normPositions.map((p) => {
          const info = driverMap[p.driver_number]
          const isSelected = p.driver_number === selectedDriver
          return (
            <g key={p.driver_number}>
              <circle
                cx={p.nx}
                cy={p.ny}
                r={isSelected ? 8 : 5}
                fill={info?.color ?? '#888'}
                stroke={isSelected ? '#fff' : '#0a0a0f'}
                strokeWidth={isSelected ? 2 : 1.5}
              />
              <text
                x={p.nx}
                y={p.ny - (isSelected ? 12 : 9)}
                textAnchor="middle"
                fontSize={isSelected ? 8 : 7}
                fill="#fff"
                fontFamily="monospace"
                fontWeight="bold"
              >
                {info?.acronym ?? String(p.driver_number)}
              </text>
            </g>
          )
        })}
      </svg>
    )
  }

  return (
    <Card className="h-full">
      <CardHeader>
        <CardTitle>Track Overview</CardTitle>
        <div className="flex items-center gap-2">
          {layoutLoading && locationEnabled && !timedOut && (
            <Spinner className="h-3 w-3" />
          )}
          <span className="text-[10px] text-zinc-500">
            {normLayout.length > 0
              ? `${normLayout.length} pts · ${normPositions.length} drivers`
              : 'GPS'}
          </span>
        </div>
      </CardHeader>
      {renderBody()}
    </Card>
  )
}

function Placeholder({ label, dim }: { label: string; dim?: boolean }) {
  return (
    <div
      className={`flex h-48 items-center justify-center text-xs ${
        dim ? 'text-zinc-700' : 'text-zinc-600'
      }`}
    >
      {label}
    </div>
  )
}
