// ── MCP Backend Types ────────────────────────────────────────────────────────

export interface MCPRequest {
  query: string
  session_id: string
  context: {
    session_key?: number
    driver_number?: number
    target_driver_number?: number
    total_laps?: number
    circuit?: string
    current_lap?: number
    year?: number
  }
}

export interface MCPResponse {
  session_id: string
  query: string
  agents_invoked: string[]
  results: Record<string, AgentResult>
  confidence: number
  warnings: string[]
}

export interface AgentResult {
  agent: string
  confidence: number
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  reasoning?: Record<string, any>
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  [key: string]: any
}

// ── OpenF1 Types ──────────────────────────────────────────────────────────────

export interface Session {
  session_key: number
  session_name: string
  session_type: string
  date_start: string
  date_end: string
  gmt_offset: string
  location: string
  country_name: string
  circuit_short_name: string
  year: number
  round_number: number
}

export interface Driver {
  driver_number: number
  broadcast_name: string
  full_name: string
  name_acronym: string
  team_name: string
  team_colour: string
  country_code: string
  headshot_url?: string
}

export interface LapData {
  date_start: string
  driver_number: number
  duration_sector_1: number | null
  duration_sector_2: number | null
  duration_sector_3: number | null
  i1_speed: number | null
  i2_speed: number | null
  is_pit_out_lap: boolean
  lap_duration: number | null
  lap_number: number
  segments_sector_1: number[]
  segments_sector_2: number[]
  segments_sector_3: number[]
  st_speed: number | null
}

export interface Stint {
  driver_number: number
  stint_number: number
  lap_start: number
  lap_end: number | null
  compound: string
  tyre_age_at_start: number
}

export interface Position {
  date: string
  driver_number: number
  position: number
}

export interface Interval {
  date: string
  driver_number: number
  gap_to_leader: string | null
  interval: string | null
}

export interface CarData {
  date: string
  driver_number: number
  rpm: number
  speed: number
  n_gear: number
  throttle: number
  brake: number
  drs: number
}

export interface Location {
  date: string
  driver_number: number
  x: number
  y: number
  z: number
}

export interface Weather {
  date: string
  air_temperature: number
  humidity: number
  pressure: number
  rainfall: number
  track_temperature: number
  wind_direction: number
  wind_speed: number
}

export interface RaceControl {
  date: string
  lap_number: number | null
  category: string
  flag: string | null
  message: string
  scope: string
  sector: number | null
}

export interface PitStop {
  date: string
  driver_number: number
  lap_number: number
  pit_duration: number
}

// ── UI State Types ────────────────────────────────────────────────────────────

export interface DashboardState {
  selectedSession: number | null
  selectedDriver: number | null
  targetDriver: number | null
  circuit: string
  totalLaps: number
  currentLap: number
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  agentsInvoked?: string[]
  confidence?: number
}

// ── Chart Data Types ──────────────────────────────────────────────────────────

export interface PaceChartData {
  lap: number
  [driverNumber: string]: number
}

export interface TireDegradationData {
  lap: number
  lapTime: number
  compound: string
  stintNumber: number
}

export interface StrategyCard {
  title: string
  value: string | number
  subtitle?: string
  trend?: 'up' | 'down' | 'neutral'
  confidence?: number
  icon?: string
}
