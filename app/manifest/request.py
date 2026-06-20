from pydantic import BaseModel, Field

class ManifestLookupRequest(BaseModel):
    childId: str = Field(..., description="Unique structural ID targeting the specific child profile lookups.")