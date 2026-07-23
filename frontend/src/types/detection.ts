export interface Box { x1: number; y1: number; x2: number; y2: number }

export interface Detection {
  class_id: number
  class_name: string
  confidence: number
  bounding_box: Box
  image_width: number
  image_height: number
}

export interface Metadata {
  captured_at: string | null
  latitude: number | null
  longitude: number | null
  gps_available: boolean
  camera_make: string | null
  camera_model: string | null
  orientation: number | null
  image_width: number | null
  image_height: number | null
  exif: Record<string, string>
}

export interface ParkingViolation {
  code: string
  label: string
  description: string
  legal_basis: string
  source_name: string
  source_url: string
  scope: string
}

export interface Result {
  id: string
  status: string
  original_image_url: string
  annotated_image_url: string
  plate: {
    found: boolean
    detection_state: 'confirmed' | 'possible' | 'none'
    raw_text: string | null
    clean_text: string | null
    normalized_text: string
    matched_pattern: string | null
    is_valid: boolean
    was_corrected: boolean
    is_ambiguous: boolean
    correction_count: number
    corrections: Array<{ position: number; original: string; replacement: string; expected_type: string }>
    validation_status: string | null
    ocr_confidence: number | null
    detection_confidence: number | null
    bounding_box: Box | null
    crop_url: string | null
    detections: Detection[]
    ocr_candidates?: Array<Record<string, unknown>>
  }
  vehicle: {
    available: boolean
    found: boolean
    status: 'detected' | 'not_detected' | 'unavailable'
    model: string
    confidence: number | null
    detections: Detection[]
  }
  metadata: Metadata
  violations: {
    selected: ParkingViolation[]
    review_required: boolean
    message: string
  }
  processing: {
    plate_model: string
    vehicle_model: string
    device: string
    processing_time_ms: number
  }
  warnings: string[]
}

export interface Health {
  status: string
  plate_model_found: boolean
  plate_model_loaded: boolean
  vehicle_model_found: boolean
  vehicle_model_loaded: boolean
  ocr_available: boolean
  supabase_enabled: boolean
  violation_model_count: number
  warnings: string[]
}
