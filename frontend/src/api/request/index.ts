import { createRequest } from './request'

export const request = createRequest({
  baseURL: import.meta.env.VITE_API_BASE,
  timeout: Number(import.meta.env.VITE_API_TIMEOUT || 60000),
  loading: true,
  errorToast: true,
  cancelRepeat: true,
  unwrap: true,
})
