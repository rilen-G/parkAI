import io, logging, time, uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw, ImageEnhance, ImageOps, UnidentifiedImageError
from .config import settings
from .schemas import HealthResponse, PlateResult, Processing, ProcessResponse, ViolationResult
from .auth import require_user
from .services.exif import extract_metadata
from .services.models import ModelRegistry, normalize_ocr
from .services.persistence import persist_supabase, save_record
from .services.violation_rules import infer_violations

log=logging.getLogger(__name__)
registry=ModelRegistry(settings.model_path, settings.component_model_path, settings.model_dir, settings.threshold, settings.component_threshold)
for folder in ("uploads","plate_crops","annotated","records"):
    (settings.data_dir/folder).mkdir(parents=True,exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    registry.load(); yield

app=FastAPI(title="parkAI API",version="1.0.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[settings.frontend_origin],allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])
app.mount("/files/uploads",StaticFiles(directory=settings.data_dir/"uploads"),name="uploads")
app.mount("/files/plate-crops",StaticFiles(directory=settings.data_dir/"plate_crops"),name="crops")
app.mount("/files/annotated",StaticFiles(directory=settings.data_dir/"annotated"),name="annotated")

def error(status:int,code:str,message:str): return JSONResponse(status_code=status,content={"detail":{"code":code,"message":message}})
@app.exception_handler(RequestValidationError)
async def validation_error(_,exc): return error(422,"missing_upload","Select a JPEG or PNG image to process.")
@app.exception_handler(HTTPException)
async def http_error(_,exc):
    if isinstance(exc.detail,dict): return JSONResponse(status_code=exc.status_code,content={"detail":exc.detail})
    return error(exc.status_code,"request_error",str(exc.detail))

@app.get("/api/health",response_model=HealthResponse)
def health():
    return HealthResponse(status="ok" if registry.plate else "degraded",plate_model_found=settings.model_path.exists(),plate_model_loaded=registry.plate is not None,
        ocr_available=registry.reader is not None,component_model_found=settings.component_model_path.exists(),component_model_loaded=registry.component is not None,
        supabase_enabled=settings.enable_supabase,violation_model_count=len(registry.violations)+(1 if registry.component else 0),warnings=registry.warnings)

@app.post("/api/process-image",response_model=ProcessResponse)
async def process_image(image: UploadFile=File(...), user=Depends(require_user)):
    started=time.perf_counter(); allowed={"image/jpeg":{".jpg",".jpeg"},"image/png":{".png"}}
    suffix=Path(image.filename or "").suffix.lower()
    if image.content_type not in allowed or suffix not in allowed.get(image.content_type,set()):
        raise HTTPException(415,{"code":"unsupported_file_type","message":"Use a JPEG, JPG, or PNG image."})
    raw=await image.read(settings.max_upload_bytes+1)
    if not raw: raise HTTPException(400,{"code":"empty_upload","message":"The selected file is empty."})
    if len(raw)>settings.max_upload_bytes: raise HTTPException(413,{"code":"file_too_large","message":"The image exceeds the 15 MB upload limit."})
    try:
        source=Image.open(io.BytesIO(raw)); source.verify(); source=Image.open(io.BytesIO(raw))
    except (UnidentifiedImageError,OSError): raise HTTPException(400,{"code":"corrupt_image","message":"This file could not be decoded as an image."})
    metadata=extract_metadata(source); corrected=ImageOps.exif_transpose(source).convert("RGB")
    record_id=str(uuid.uuid4()); ext=".jpg" if image.content_type=="image/jpeg" else ".png"; filename=f"{record_id}{ext}"
    original_path=settings.data_dir/"uploads"/filename; original_path.write_bytes(raw)
    warnings=[]; detections=[]
    if registry.plate:
        try: detections=registry.detect(registry.plate,corrected)
        except Exception as exc: log.exception("Plate inference failed"); warnings.append(f"Plate detection failed: {type(exc).__name__}")
    else: warnings.append("License-plate model is unavailable; image metadata was still preserved.")
    primary=max(detections,key=lambda d:d.confidence) if detections else None; crop_path=None; crop_url=None; raw_text=None; ocr_conf=None; candidates=[]
    if primary:
        b=primary.bounding_box; p=settings.crop_padding
        crop=corrected.crop((max(0,b.x1-p),max(0,b.y1-p),min(corrected.width,b.x2+p),min(corrected.height,b.y2+p)))
        crop=ImageEnhance.Contrast(crop).enhance(1.15); crop_path=settings.data_dir/"plate_crops"/f"{record_id}.jpg"; crop.save(crop_path,quality=94); crop_url=f"/files/plate-crops/{record_id}.jpg"
        try: raw_text,ocr_conf,candidates=registry.ocr(crop)
        except Exception as exc: log.exception("OCR failed"); warnings.append(f"Plate detected, but OCR failed: {type(exc).__name__}")
        if not raw_text: warnings.append("A plate was detected, but no readable text was returned by OCR.")
    else: warnings.append("No license plate was detected in this image.")
    component_observations=[]; findings=[]; violation_groups=[]
    if registry.component:
        try:
            component_observations=registry.detect_components(corrected)
            findings=infer_violations(
                component_observations,
                sidewalk_overlap_threshold=settings.sidewalk_overlap_threshold,
                pedestrian_lane_distance_threshold=settings.pedestrian_lane_distance_threshold,
                no_parking_sign_distance_threshold=settings.no_parking_sign_distance_threshold,
            )
        except Exception as exc:
            log.exception("Parking component inference failed")
            warnings.append(f"Parking component inference failed: {type(exc).__name__}")
    for name,model in registry.violations.items():
        try:
            ds=registry.detect(model,corrected); violation_groups.append({"model":name,"detections":[d.model_dump() for d in ds]})
        except Exception as exc: warnings.append(f"Violation model {name} failed: {type(exc).__name__}")
    models_loaded=([settings.component_model_path.name] if registry.component else [])+list(registry.violations)
    available=bool(models_loaded)
    if not available:
        message="Parking analysis is unavailable until parkai_component_seg.pt is added to the models directory."
    elif findings:
        message="Potential violations were inferred from component masks and spatial rules. Review every finding before enforcement."
    else:
        message="The component model ran, but no configured spatial rule was triggered in this image."
    violations=ViolationResult(
        available=available,
        model_name=settings.component_model_path.name if registry.component else None,
        models_loaded=models_loaded,
        models_failed=registry.failed,
        components=[observation.detection for observation in component_observations],
        findings=findings,
        detections=violation_groups,
        review_required=True,
        message=message,
    )
    annotated=corrected.copy(); draw=ImageDraw.Draw(annotated)
    for d in detections:
        b=d.bounding_box; width=5 if d is primary else 3; draw.rectangle((b.x1,b.y1,b.x2,b.y2),outline=(22,94,156),width=width)
        draw.text((b.x1,max(0,b.y1-18)),f"Plate {d.confidence:.0%}"+(f" · {normalize_ocr(raw_text)}" if d is primary and raw_text else ""),fill=(8,35,55),stroke_width=2,stroke_fill="white")
    colors=[(188,68,45),(121,78,168),(34,128,92)]
    for mi,group in enumerate(violation_groups):
        for item in group["detections"]:
            b=item["bounding_box"]; color=colors[mi%len(colors)]; draw.rectangle((b["x1"],b["y1"],b["x2"],b["y2"]),outline=color,width=3)
            draw.text((b["x1"],max(0,b["y1"]-18)),f"{item['class_name']} {item['confidence']:.0%}",fill=color,stroke_width=2,stroke_fill="white")
    component_colors={"vehicle":(31,111,235),"no_parking_sign":(215,54,70),"sidewalk":(235,151,40),"pedestrian_lane":(121,78,168)}
    for observation in component_observations:
        item=observation.detection; b=item.bounding_box; color=component_colors.get(item.class_name,(34,128,92))
        draw.rectangle((b.x1,b.y1,b.x2,b.y2),outline=color,width=3)
        draw.text((b.x1,max(0,b.y1-18)),f"{item.class_name} {item.confidence:.0%}",fill=color,stroke_width=2,stroke_fill="white")
    for finding in findings:
        b=finding.vehicle.bounding_box
        draw.rectangle((b.x1,b.y1,b.x2,b.y2),outline=(190,35,50),width=6)
        draw.text((b.x1,min(corrected.height-20,b.y2+3)),finding.label,fill=(190,35,50),stroke_width=2,stroke_fill="white")
    annotated_path=settings.data_dir/"annotated"/f"{record_id}.jpg"; annotated.save(annotated_path,quality=92)
    plate=PlateResult(found=bool(primary),raw_text=raw_text,clean_text=normalize_ocr(raw_text) or None,ocr_confidence=ocr_conf,
        detection_confidence=primary.confidence if primary else None,bounding_box=primary.bounding_box if primary else None,crop_url=crop_url,detections=detections,ocr_candidates=candidates)
    result=ProcessResponse(id=record_id,original_image_url=f"/files/uploads/{filename}",annotated_image_url=f"/files/annotated/{record_id}.jpg",plate=plate,metadata=metadata,
        violations=violations,processing=Processing(component_model=settings.component_model_path.name if registry.component else None,device="cpu",processing_time_ms=int((time.perf_counter()-started)*1000)),warnings=warnings)
    payload=result.model_dump(); payload["created_at"]=datetime.now(timezone.utc).isoformat()
    files={"original":original_path,"annotated":annotated_path};
    if crop_path: files["crop"]=crop_path
    persist_supabase(settings,payload,files,warnings,str(user.id)); payload["warnings"]=warnings
    save_record(settings.data_dir/"records"/f"{record_id}.json",payload)
    return ProcessResponse(**payload)
