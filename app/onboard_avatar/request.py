from fastapi import Form

class AvatarOnboardForm:
    def __init__(
        self,
        childId: str = Form(...),
        daycareId: str = Form(...)
    ):
        self.childId = childId
        self.daycareId = daycareId