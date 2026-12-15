/**
 * Warm the OnlyOffice DocsAPI script so the first editor open skips the
 * cold script download. Safe to call repeatedly.
 */
let preloadPromise: Promise<void> | null = null

export function resolveOOServerUrl(override = ''): string {
  const trimmed = override.replace(/\/+$/, '')
  if (trimmed) return trimmed
  const envUrl = import.meta.env.VITE_OO_SERVER_URL
  if (envUrl) return String(envUrl).replace(/\/+$/, '')
  if (typeof window === 'undefined') return '/onlyoffice'
  return `${window.location.origin}/onlyoffice`
}

export function preloadOOApiScript(ooServerUrl = ''): Promise<void> {
  if (typeof window === 'undefined') return Promise.resolve()
  if (typeof (window as any).DocsAPI !== 'undefined') return Promise.resolve()
  if (preloadPromise) return preloadPromise

  const apiUrl = `${resolveOOServerUrl(ooServerUrl)}/web-apps/apps/api/documents/api.js`
  preloadPromise = new Promise<void>((resolve) => {
    const existing = document.querySelector(`script[src="${apiUrl}"]`)
    if (existing) {
      if (typeof (window as any).DocsAPI !== 'undefined') {
        resolve()
        return
      }
      existing.addEventListener('load', () => resolve(), { once: true })
      existing.addEventListener('error', () => {
        preloadPromise = null
        resolve()
      }, { once: true })
      return
    }
    const script = document.createElement('script')
    script.src = apiUrl
    script.async = true
    script.onload = () => resolve()
    script.onerror = () => {
      preloadPromise = null
      resolve() // don't block chat if OO is down
    }
    document.head.appendChild(script)
  })
  return preloadPromise
}
