import { evidenceBucket, supabase } from './supabase'
import type { Result } from '../types/detection'
import type { DetectionRow, HistoryItem } from '../types/history'
import { backendFileUrl } from './api'

const historyColumns = [
  'id', 'user_id', 'original_image_path', 'annotated_image_path', 'plate_crop_path',
  'plate_text_raw', 'plate_text_clean', 'plate_detection_confidence', 'ocr_confidence',
  'captured_at', 'latitude', 'longitude', 'exif_metadata', 'violations', 'model_results',
  'warnings', 'processed_at',
].join(',')

function resultFromRow(row: DetectionRow, urls: Map<string, string>): Result {
  const legacyStorageCollision = row.original_image_path === row.annotated_image_path
    || row.original_image_path === row.plate_crop_path
  const originalExtension = row.original_image_path.split('.').pop()?.toLowerCase()
  const localOriginalUrl = originalExtension && ['jpg', 'jpeg', 'png'].includes(originalExtension)
    ? backendFileUrl(`/files/uploads/${row.id}.${originalExtension}`)
    : null
  const metadata = {
    ...row.exif_metadata,
    captured_at: row.captured_at ?? row.exif_metadata?.captured_at ?? null,
    latitude: row.latitude,
    longitude: row.longitude,
    gps_available: row.latitude != null && row.longitude != null,
  }
  return {
    id: row.id,
    status: 'completed',
    original_image_url: (legacyStorageCollision ? localOriginalUrl : null) || urls.get(row.original_image_path) || '',
    annotated_image_url: row.annotated_image_path ? urls.get(row.annotated_image_path) || '' : '',
    plate: {
      found: row.plate_detection_confidence != null,
      detection_state: row.plate_text_clean ? 'confirmed' : row.plate_detection_confidence != null ? 'possible' : 'none',
      raw_text: row.plate_text_raw,
      clean_text: row.plate_text_clean,
      normalized_text: row.plate_text_clean || row.plate_text_raw || '',
      matched_pattern: null,
      is_valid: Boolean(row.plate_text_clean),
      was_corrected: false,
      is_ambiguous: false,
      correction_count: 0,
      corrections: [],
      validation_status: row.plate_text_clean ? null : 'UNREADABLE_PLATE',
      ocr_confidence: row.ocr_confidence,
      detection_confidence: row.plate_detection_confidence,
      bounding_box: null,
      crop_url: row.plate_crop_path ? urls.get(row.plate_crop_path) || null : null,
      detections: [],
      ocr_candidates: [],
    },
    vehicle: row.model_results?.vehicle || {
      available: false,
      found: false,
      status: 'unavailable',
      model: row.model_results?.vehicle_model || 'yolo26n.pt',
      confidence: null,
      detections: [],
    },
    metadata,
    violations: {
      selected: row.violations?.selected || [],
      review_required: true,
      message: row.violations?.message || 'Selected by the reviewer. Confirm the facts and applicable local ordinance before enforcement.',
    },
    processing: {
      plate_model: row.model_results?.plate_model || 'license_plate.pt',
      vehicle_model: row.model_results?.vehicle_model || 'yolo26n.pt',
      device: row.model_results?.device || 'cpu',
      processing_time_ms: row.model_results?.processing_time_ms || 0,
    },
    warnings: row.warnings || [],
  }
}

export async function getHistory(): Promise<HistoryItem[]> {
  const { data, error } = await supabase
    .from('detections')
    .select(historyColumns)
    .order('processed_at', { ascending: false })
    .limit(100)
  if (error) throw error

  const rows = (data || []) as unknown as DetectionRow[]
  const paths = [...new Set(rows.flatMap(row => [
    row.original_image_path,
    row.annotated_image_path,
    row.plate_crop_path,
  ]).filter((path): path is string => Boolean(path)))]

  const urls = new Map<string, string>()
  if (paths.length) {
    const { data: signed, error: signedError } = await supabase.storage
      .from(evidenceBucket)
      .createSignedUrls(paths, 60 * 60)
    if (signedError) throw signedError
    signed?.forEach(item => {
      if (item.path && item.signedUrl) urls.set(item.path, item.signedUrl)
    })
  }

  return rows.map(row => {
    const result = resultFromRow(row, urls)
    return {
      id: row.id,
      processedAt: row.processed_at,
      plateText: row.plate_text_clean,
      thumbnailUrl: result.annotated_image_url || result.original_image_url || null,
      result,
    }
  })
}
