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

export interface ViolationFinding {
  violation_type: 'no_parking_zone' | 'sidewalk_parking' | 'pedestrian_lane_parking' | string
  label: string
  confidence: number
  spatial_score: number
  vehicle: Detection
  evidence: Detection
  reason: string
}

export interface Result {
  id: string
  status: string
  original_image_url: string
  annotated_image_url: string
  plate: {
    found: boolean
    raw_text: string | null
    clean_text: string | null
    ocr_confidence: number | null
    detection_confidence: number | null
    bounding_box: Box | null
    crop_url: string | null
    detections: Detection[]
  }
  metadata: Metadata
  violations: {
    available: boolean
    model_name?: string | null
    models_loaded: string[]
    models_failed: string[]
    components?: Detection[]
    findings?: ViolationFinding[]
    detections: Array<{ model: string; detections: Detection[] }>
    review_required?: boolean
    message: string
  }
  processing: {
    plate_model: string
    component_model?: string | null
    device: string
    processing_time_ms: number
  }
  warnings: string[]
}

export interface Health {
  status: string
  plate_model_found: boolean
  plate_model_loaded: boolean
  ocr_available: boolean
  component_model_found?: boolean
  component_model_loaded?: boolean
  supabase_enabled: boolean
  violation_model_count: number
  warnings: string[]
}
