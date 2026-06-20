from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from .service import get_avatar_file_path_by_id

router = APIRouter(prefix="/ai/avatar", tags=["AI Avatar Retrieval"])

@router.get("/manifest/{childId}", status_code=status.HTTP_200_OK, response_class=FileResponse)
async def fetch_avatar_manifest(childId: str):
    if not childId:
        raise HTTPException(status_code=400, detail="Invalid request parameters. Missing childId.")
        
    # Get the physical file path of the avatar image from disk lookup
    file_path = await get_avatar_file_path_by_id(childId)
    
    if not file_path:
        raise HTTPException(
            status_code=404, 
            detail=f"Avatar file for childId '{childId}' could not be located on disk."
        )
        
    # Return the file response directly to render the photo inside Swagger UI
    return FileResponse(path=file_path, media_type="image/png", filename=f"avatar_{childId}.png")