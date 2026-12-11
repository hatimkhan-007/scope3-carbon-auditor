/**
 * @typedef {Object} SystemStatus
 * @property {"ok" | "degraded"} status
 * @property {string} version
 * @property {string} environment
 * @property {{ connected: boolean, engine: string }} database
 */

/**
 * Standard shape of paginated list responses (implemented by list endpoints in later phases).
 *
 * @typedef {Object} Page
 * @property {Array<*>} items
 * @property {number} total
 * @property {number} page
 * @property {number} page_size
 */

export {};
