create table if not exists public.detections (
    id uuid primary key,
    user_id uuid not null references auth.users(id) on delete cascade,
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

create index if not exists detections_user_processed_idx
    on public.detections (user_id, processed_at desc);

alter table public.detections enable row level security;

revoke all on table public.detections from anon;
grant select on table public.detections to authenticated;
grant all on table public.detections to service_role;

drop policy if exists "Users can view their own detections" on public.detections;
create policy "Users can view their own detections"
    on public.detections for select
    to authenticated
    using ((select auth.uid()) = user_id);

update storage.buckets
set public = false,
    file_size_limit = 15728640,
    allowed_mime_types = array['image/jpeg', 'image/png']
where id = 'parking-evidence';

drop policy if exists "Users can view their own evidence" on storage.objects;
create policy "Users can view their own evidence"
    on storage.objects for select
    to authenticated
    using (
        bucket_id = 'parking-evidence'
        and (storage.foldername(name))[1] = (select auth.uid())::text
    );
