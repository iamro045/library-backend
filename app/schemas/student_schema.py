from pydantic import BaseModel, ConfigDict, Field, field_validator


class StudentCreate(BaseModel):
    student_id: str = Field(..., min_length=1, max_length=40)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=120)
    mobile: str = Field(..., min_length=7, max_length=20)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("student_id", "full_name", "email", "mobile")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be blank")
        return value.strip()

    @field_validator("student_id")
    @classmethod
    def normalize_student_id(cls, value: str) -> str:
        return value.strip().upper()


class StudentUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, min_length=5, max_length=120)
    mobile: str | None = Field(default=None, min_length=7, max_length=20)
    is_active: bool | None = None

    model_config = ConfigDict(str_strip_whitespace=True)
