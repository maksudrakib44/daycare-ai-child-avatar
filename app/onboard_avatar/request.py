from fastapi import Form
from typing import Literal

class AvatarOnboardForm:
    def __init__(
        self,
        childId: str = Form(...),
        daycareId: str = Form(...),
        avatar_type: Literal["cartoon", "watercolor", "pixel_art", "sticker"] = Form(..., description="Type of avatar to generate")
    ):
        self.childId = childId
        self.daycareId = daycareId
        self.avatar_type = avatar_type