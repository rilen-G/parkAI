import type { Health, ParkingViolation, Result } from '../types/detection'

const API_BASE_URL = (
    import.meta.env.VITE_API_BASE_URL || ''
).replace(/\/$/, '')

const apiUrl = (path: string) => `${API_BASE_URL}${path}`

const backendFileUrl = (url: string | null): string | null => {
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

const parse = async (response: Response) => {
  const body = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(
        body?.detail?.message ||
        'Processing failed. Please try again.',
    )
  }

  return body
}

export const getHealth = async (): Promise<Health> =>
    parse(
        await fetch(apiUrl('/api/health'), {
          headers: {
            'ngrok-skip-browser-warning': 'true',
          },
        }),
    )

export const getParkingViolations = async (): Promise<ParkingViolation[]> =>
  parse(
    await fetch(apiUrl('/api/parking-violations'), {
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

  const result: Result = await parse(
      await fetch(apiUrl('/api/process-image'), {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${accessToken}`,
          'ngrok-skip-browser-warning': 'true',
        },
        body: data,
      }),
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
