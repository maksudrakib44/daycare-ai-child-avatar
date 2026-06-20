from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from fastapi.responses import FileResponse
from .request import AvatarOnboardForm
from .service import generate_immediate_avatar

router = APIRouter(prefix="/ai/avatar", tags=["AI Onboarding Engine"])

@router.post("/onboard", status_code=status.HTTP_200_OK, response_class=FileResponse)
async def onboard_child_avatar(
    form_data: AvatarOnboardForm = Depends(),
    file: UploadFile = File(...)
):
    if not file:
        raise HTTPException(status_code=400, detail="Profile photo image asset required.")

    try:
        # Read the raw uploaded image file into memory bytes
        file_bytes = await file.read()
        
        # Pass the bytes and mime type into our advanced dual-stage pipeline
        saved_file_path = await generate_immediate_avatar(
            child_id=form_data.childId,
            daycare_id=form_data.daycareId,
            file_bytes=file_bytes,
            mime_type=file.content_type
        )
        
        return FileResponse(
            path=saved_file_path, 
            media_type="image/png", 
            filename=f"child_{form_data.childId}_avatar.png"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Avatar generation processing run failed: {str(e)}"
        )