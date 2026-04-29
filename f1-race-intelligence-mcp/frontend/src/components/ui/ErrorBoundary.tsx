/**
 * ErrorBoundary — reusable class component for catching render errors.
 *
 * Three variants:
 *   <AppErrorBoundary>   — full-screen fallback, wraps the entire app
 *   <RouteErrorBoundary> — page-level fallback, wraps each route
 *   <WidgetErrorBoundary fallback="…"> — inline card fallback, wraps individual widgets
 */
import { Component, type ReactNode, type ErrorInfo } from 'react'

// ── Shared crash logger ───────────────────────────────────────────────────────

function logCrash(error: Error, info: ErrorInfo, context: string) {
  console.error(
    `[ErrorBoundary:${context}] Caught render error\n`,
    'Component stack:', info.componentStack,
    '\nError:', error
  )
}

// ── App-level boundary ────────────────────────────────────────────────────────

interface AppBoundaryState { crashed: boolean; error: Error | null }

export class AppErrorBoundary extends Component<
  { children: ReactNode },
  AppBoundaryState
> {
  state: AppBoundaryState = { crashed: false, error: null }

  static getDerivedStateFromError(error: Error): AppBoundaryState {
    return { crashed: true, error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    logCrash(error, info, 'App')
  }

  render() {
    if (this.state.crashed) {
      return (
        <div className="flex h-screen flex-col items-center justify-center gap-4 bg-pitwall-bg text-white">
          <div className="flex h-10 w-10 items-center justify-center rounded bg-pitwall-accent">
            <span className="text-lg font-black">!</span>
          </div>
          <h1 className="text-sm font-bold">PitWallAI encountered an error</h1>
          <p className="max-w-sm text-center text-xs text-zinc-500">
            {this.state.error?.message ?? 'An unexpected error occurred.'}
          </p>
          <button
            onClick={() => window.location.reload()}
            className="rounded bg-pitwall-muted px-4 py-2 text-xs text-white hover:bg-pitwall-border"
          >
            Reload
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

// ── Route-level boundary ──────────────────────────────────────────────────────

interface RouteBoundaryState { crashed: boolean; error: Error | null }

export class RouteErrorBoundary extends Component<
  { children: ReactNode; routeName?: string },
  RouteBoundaryState
> {
  state: RouteBoundaryState = { crashed: false, error: null }

  static getDerivedStateFromError(error: Error): RouteBoundaryState {
    return { crashed: true, error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    logCrash(error, info, `Route:${this.props.routeName ?? 'unknown'}`)
  }

  render() {
    if (this.state.crashed) {
      return (
        <div className="flex h-full flex-col items-center justify-center gap-3 p-8">
          <span className="text-xs font-semibold text-red-400">Page error</span>
          <p className="text-center text-xs text-zinc-600">
            {this.state.error?.message ?? 'This page crashed.'}
          </p>
          <button
            onClick={() => this.setState({ crashed: false, error: null })}
            className="rounded border border-pitwall-border px-3 py-1.5 text-xs text-zinc-400 hover:text-white"
          >
            Retry
          </button>
        </div>
      )
    }
    return this.props.children
  }
}

// ── Widget-level boundary ─────────────────────────────────────────────────────

interface WidgetBoundaryProps {
  children: ReactNode
  fallback?: string
  name?: string
  /** If true, renders nothing instead of a fallback card on error */
  silent?: boolean
}

interface WidgetBoundaryState { crashed: boolean }

export class WidgetErrorBoundary extends Component<
  WidgetBoundaryProps,
  WidgetBoundaryState
> {
  state: WidgetBoundaryState = { crashed: false }

  static getDerivedStateFromError(): WidgetBoundaryState {
    return { crashed: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    logCrash(error, info, `Widget:${this.props.name ?? 'unknown'}`)
  }

  render() {
    if (this.state.crashed) {
      if (this.props.silent) return null
      return (
        <div className="flex h-full min-h-[80px] items-center justify-center rounded border border-pitwall-border bg-pitwall-card p-4">
          <span className="text-xs text-zinc-600">
            {this.props.fallback ?? 'Widget unavailable'}
          </span>
        </div>
      )
    }
    return this.props.children
  }
}
