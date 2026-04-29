/**
 * crashDiagnostics — global error instrumentation.
 * Call once at app startup (main.tsx).
 * Captures window.onerror, unhandledrejection, and console.error.
 * Exposes crash source in logs without swallowing errors.
 */

export function installCrashDiagnostics(): void {
  // ── Unhandled JS errors ─────────────────────────────────────────────────
  window.onerror = (message, source, lineno, colno, error) => {
    console.error(
      '[CrashDiagnostics] window.onerror',
      { message, source, lineno, colno },
      error
    )
    // Return false so the browser still shows the error in devtools
    return false
  }

  // ── Unhandled promise rejections ────────────────────────────────────────
  window.addEventListener('unhandledrejection', (event) => {
    console.error(
      '[CrashDiagnostics] unhandledrejection',
      event.reason
    )
  })

  // ── Patch console.error to tag React render errors ──────────────────────
  const originalError = console.error.bind(console)
  console.error = (...args: unknown[]) => {
    // React render errors include "The above error occurred in the <X> component"
    const msg = String(args[0] ?? '')
    if (msg.includes('The above error occurred in')) {
      originalError('[CrashDiagnostics] React render error:', ...args)
    } else {
      originalError(...args)
    }
  }

  if (import.meta.env.DEV) {
    console.info('[CrashDiagnostics] installed')
  }
}
