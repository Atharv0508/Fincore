import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import UserRole


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=1)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str | None
    role: UserRole


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
