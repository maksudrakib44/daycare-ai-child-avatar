from typing import List, Optional

from pydantic import BaseModel, HttpUrl


class AvatarItem(BaseModel):
    emotion: str
    url: HttpUrl
    file_key: str


class AvatarGenerateResponse(BaseModel):
    child_id: str
    daycare_id: Optional[str]
    avatar_type: str
    avatars: List[AvatarItem]
