import type { Metadata, Result } from './detection'

export interface DetectionRow {
  id: string
  user_id: string
  original_image_path: string
  annotated_image_path: string | null
  plate_crop_path: string | null
  plate_text_raw: string | null
  plate_text_clean: string | null
  plate_detection_confidence: number | null
  ocr_confidence: number | null
  captured_at: string | null
  latitude: number | null
  longitude: number | null
  exif_metadata: Metadata
  violations: Result['violations']
  model_results: Result['processing'] & { vehicle?: Result['vehicle'] }
  warnings: string[]
  processed_at: string
}

export interface HistoryItem {
  id: string
  processedAt: string
  plateText: string | null
  thumbnailUrl: string | null
  result: Result
}
