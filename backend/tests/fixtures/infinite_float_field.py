# A fixture for the guardian tests/guardians/test_request_numbers_are_finite.py. It holds the bad pattern on purpose:
# a request number with no allow_inf_nan=False, which lets "inf" and "nan" through. Never imported.
from pydantic import BaseModel, Field


class Bad(BaseModel):
    demand: float | None = Field(default=None, le=1_000_000)
