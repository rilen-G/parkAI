import type { Health, Result } from '../types/detection'

const parse = async (response: Response) => {
  const body = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(body?.detail?.message || 'Processing failed. Please try again.')
  return body
}

export const getHealth = async (): Promise<Health> => parse(await fetch('/api/health'))

export const processImage = async (file: File, accessToken: string): Promise<Result> => {
  const data = new FormData()
  data.append('image', file)
  return parse(await fetch('/api/process-image', {
    method: 'POST',
    headers: { Authorization: `Bearer ${accessToken}` },
    body: data,
  }))
}
