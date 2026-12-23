from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.services.identity import normalize_phone


class SignupIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True
    )  # extra fields (like role) are ignored

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str
    age: int = Field(ge=10, le=100)
    city: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def lower_email(cls, v: str) -> str:
        return v.lower()

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, v: str) -> str:
        return normalize_phone(v)


class LoginIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    identifier: str = Field(min_length=1, max_length=254)  # email or phone
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    name: str
    email: str
    phone: str
    age: int | None
    city: str | None
