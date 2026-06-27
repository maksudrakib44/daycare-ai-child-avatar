from io import BytesIO
import zipfile
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from fastapi.responses import StreamingResponse
from typing import Literal
from app.onboard_avatar.service import generate_all_states_avatars
from app.onboard_avatar.storage import upload_bytes_to_s3
from config import settings
import uuid

router = APIRouter(
    prefix="/ai/avatar",
    tags=["Avatar Generation Engine"]
)

@router.post(
    "/onboard",
    summary="Onboard child and generate all multi-state face avatars at once",
)
async def onboard_child_avatar(
    child_id: str = Form(..., description="Unique identification index of the child"),
    daycare_id: str = Form(..., description="Unique verification index of the daycare asset branch"),
    avatar_type: Literal["cartoon", "watercolor", "pixel_art", "sticker"] = Form(..., description="Type of avatar to generate: cartoon, watercolor, pixel_art, or sticker"),
    file: UploadFile = File(..., description="Target reference identification photo source binary")
):
    """
    Accepts a reference photo and generates all required face avatar states in one call.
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
        
        # 3. Trigger batch generation execution flow
        results_map = await generate_all_states_avatars(
            child_id=child_id,
            daycare_id=daycare_id,
            file_bytes=file_bytes,
            mime_type=file.content_type,
            avatar_type=avatar_type
        )

        failed = [emotion for emotion, image_bytes in results_map.items() if image_bytes is None]
        if failed:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Generation failed for states: {', '.join(failed)}"
            )

        avatars = []
        upload_successful = bool(settings.S3_BUCKET)

        if upload_successful:
            for emotion, image_bytes in results_map.items():
                key = f"{daycare_id or 'unknown'}/{child_id}/{avatar_type}/{emotion}-{uuid.uuid4().hex}.png"
                public_url = upload_bytes_to_s3(image_bytes, key, content_type=file.content_type)
                if not public_url:
                    upload_successful = False
                    break

                avatars.append({"emotion": emotion, "url": public_url, "file_key": key})

        if upload_successful and avatars:
            return {
                "child_id": child_id,
                "daycare_id": daycare_id,
                "avatar_type": avatar_type,
                "avatars": avatars,
            }

        archive_buffer = BytesIO()
        with zipfile.ZipFile(archive_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for emotion, image_bytes in results_map.items():
                filename = f"{child_id}_{avatar_type}_{emotion}.png"
                archive.writestr(filename, image_bytes)

        archive_buffer.seek(0)
        return StreamingResponse(
            archive_buffer,
            media_type="application/zip",
            headers={
                "Content-Disposition": f"attachment; filename=\"{child_id}_{avatar_type}_avatars.zip\""
            }
        )
        
    except Exception as pipeline_error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Avatar multi-batch generation processing run failed: {str(pipeline_error)}"
        )