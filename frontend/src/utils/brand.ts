/**
 * Centralized product branding. Everything that shows the product name
 * in the UI should read it from here, so changing VITE_APP_NAME in .env
 * rebrands the whole frontend in one place.
 */
export const APP_NAME: string = import.meta.env.VITE_APP_NAME || 'WeKnora'

/** localStorage / sessionStorage key prefix derived from APP_NAME. */
export const STORAGE_PREFIX: string = APP_NAME.replace(/\s+/g, '_')