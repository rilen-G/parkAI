create table if not exists detections (
    id uuid primary key,
    original_image_path text not null,
    annotated_image_path text,
    plate_crop_path text,
    plate_text_raw text,
    plate_text_clean text,
    plate_detection_confidence real,
    ocr_confidence real,
    captured_at text,
    latitude double precision,
    longitude double precision,
    exif_metadata jsonb default '{}'::jsonb,
    violations jsonb default '{}'::jsonb,
    model_results jsonb default '{}'::jsonb,
    warnings jsonb default '[]'::jsonb,
    processed_at timestamptz default now()
);
