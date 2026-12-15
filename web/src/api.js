import { createClient } from '../../client.mjs'

export const api = createClient((import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, ''))
