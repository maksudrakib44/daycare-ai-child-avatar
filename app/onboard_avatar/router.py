from fastapi import APIRouter, UploadFile, File, Form, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Literal
from app.onboard_avatar.service import generate_all_states_avatars

router = APIRouter(
    prefix="/ai/avatar",
    tags=["Avatar Generation Engine"]
)

@router.post("/onboard", summary="Onboard child and generate all multi-state face avatars at once")
async def onboard_child_avatar(
    child_id: str = Form(..., description="Unique identification index of the child"),
    daycare_id: str = Form(..., description="Unique verification index of the daycare asset branch"),
    avatar_type: Literal["cartoon", "watercolor", "pixel_art", "sticker"] = Form(..., description="Type of avatar to generate: cartoon, watercolor, pixel_art, or sticker"),
    file: UploadFile = File(..., description="Target reference identification photo source binary")
):
    """
    Accepts child registration image photo and automatically compiles all 
    core face-only emoji-style avatar states (happy, sad, sleeping, on_the_way) at the same time.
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
        
        # Convert file paths to URLs for API response
        import os
        url_map = {}
        for emotion, path in results_map.items():
            if path:
                filename = os.path.basename(path)
                url_map[emotion] = f"/generated/{filename}"
            else:
                url_map[emotion] = None
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "status": "success",
                "message": "Successfully generated full complete multi-state avatar profiles.",
                "child_id": child_id,
                "daycare_id": daycare_id,
                "generated_avatars": url_map
            }
        )
        
    except Exception as pipeline_error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Avatar multi-batch generation processing run failed: {str(pipeline_error)}"
        )