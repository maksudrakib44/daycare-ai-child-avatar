import asyncio
import uuid
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from app.onboard_avatar.service import (
    extract_visual_identity_map,
    generate_single_state_worker,
    EMOTION_MODIFIERS,
)
from app.onboard_avatar.storage import upload_bytes_to_s3
from config import settings

router = APIRouter(
    prefix="/ai/avatar",
    tags=["Avatar Generation Engine"]
)

@router.post(
    "/onboard",
    summary="Onboard child and generate all multi-state face avatars at once",
)
async def onboard_child_avatar(
    avatar_type: str = Form(..., description="Type of avatar to generate: cartoon, watercolor, pixel_art, or sticker"),
    file: UploadFile = File(..., description="Target reference identification photo source binary")
):
    """
    Accepts a reference photo and generates the requested avatar style in one call.
    Returns object storage URLs for each generated PNG asset so the backend can own storage.
    """
    # 1. Enforce safety checks asserting clean content streams
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file processing format extension: [{file.content_type}]. Only raw image binaries allowed."
        )

    try:
        # 2. Read file bytes directly
        file_bytes = await file.read()

        # 3. Extract identity once and generate all required emotion variants in parallel
        identity_details, has_hair = await extract_visual_identity_map(file_bytes, file.content_type)

        generation_tasks = [
            generate_single_state_worker(
                emotion,
                instruction,
                identity_details,
                avatar_type=avatar_type,
                has_hair=has_hair,
                source_image_bytes=file_bytes,
                mime_type=file.content_type,
            )
            for emotion, instruction in EMOTION_MODIFIERS.items()
        ]
        generated_results = await asyncio.gather(*generation_tasks)

        allowed_types = {"cartoon", "watercolor", "pixel_art", "sticker"}
        if avatar_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid avatar_type: {avatar_type}. Allowed values are: {', '.join(sorted(allowed_types))}."
            )

        generated_assets = {
            emotion: image_bytes
            for emotion, image_bytes in generated_results
            if image_bytes is not None
        }

        if not generated_assets:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="No avatar images could be generated."
            )

        if not (
            settings.S3_BUCKET_NAME
            and settings.S3_ACCESS_KEY
            and settings.S3_SECRET_KEY
        ):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="S3 storage must be configured for production deployment."
            )

        avatars = []
        session_id = uuid.uuid4().hex
        for emotion, image_bytes in generated_assets.items():
            key = f"generated/{session_id}/{avatar_type}/{emotion}-{uuid.uuid4().hex}.png"
            public_url = upload_bytes_to_s3(image_bytes, key, content_type=file.content_type)
            if public_url:
                avatars.append({"emotion": emotion, "url": public_url, "file_key": key})

        if not avatars:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="S3 upload failed for generated avatars. Check S3 credentials, bucket, or endpoint configuration."
            )

        return {
            "avatar_type": avatar_type,
            "status": "completed",
            "avatars": avatars,
        }
        
    except Exception as pipeline_error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Avatar multi-batch generation processing run failed: {str(pipeline_error)}"
        )