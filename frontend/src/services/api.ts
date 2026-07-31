import type { Health, ParkingViolation, Result } from '../types/detection'

const API_BASE_URL = (
    import.meta.env.VITE_API_BASE_URL || ''
).replace(/\/$/, '')

const apiUrl = (path: string) => `${API_BASE_URL}${path}`

export class ApiError extends Error {
  status: number
  code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

export const backendFileUrl = (url: string | null): string | null => {
  if (!url) return null

  if (
      url.startsWith('http://') ||
      url.startsWith('https://') ||
      url.startsWith('blob:') ||
      url.startsWith('data:')
  ) {
    return url
  }

  return apiUrl(url.startsWith('/') ? url : `/${url}`)
}

const request = async (path: string, init: RequestInit = {}, timeoutMs = 8_000) => {
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(apiUrl(path), { ...init, signal: controller.signal })
  } catch (cause) {
    if (cause instanceof Error && cause.name === 'AbortError') {
      throw new ApiError(408, 'request_timeout', 'The scan service took too long to respond. Check the backend and try again.')
    }
    throw new ApiError(0, 'network_error', 'The scan service cannot be reached. Check that the backend is running, then try again.')
  } finally {
    window.clearTimeout(timeout)
  }
}

const parse = async <T,>(response: Response): Promise<T> => {
  const body = await response.json().catch(() => null)

  if (!response.ok) {
    throw new ApiError(
        response.status,
        body?.detail?.code || 'request_error',
        body?.detail?.message ||
        'Processing failed. Please try again.',
    )
  }

  if (body == null) {
    throw new ApiError(response.status, 'invalid_response', 'The scan service returned an unreadable response. Try again.')
  }

  return body as T
}

export const getHealth = async (): Promise<Health> =>
    parse<Health>(
        await request('/api/health', {
          headers: {
            'ngrok-skip-browser-warning': 'true',
          },
        }),
    )

export const getParkingViolations = async (): Promise<ParkingViolation[]> =>
  parse<ParkingViolation[]>(
    await request('/api/parking-violations', {
      headers: { 'ngrok-skip-browser-warning': 'true' },
    }),
  )

export const processImage = async (
    file: File,
    accessToken: string,
    violationCodes: string[],
): Promise<Result> => {
  const data = new FormData()
  data.append('image', file)
  data.append('violations', JSON.stringify(violationCodes))

  const result = await parse<Result>(
      await request('/api/process-image', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${accessToken}`,
          'ngrok-skip-browser-warning': 'true',
        },
        body: data,
      }, 180_000),
  )

  return {
    ...result,
    original_image_url:
        backendFileUrl(result.original_image_url) || '',
    annotated_image_url:
        backendFileUrl(result.annotated_image_url) || '',
    plate: {
      ...result.plate,
      crop_url: backendFileUrl(result.plate.crop_url),
    },
  }
}
