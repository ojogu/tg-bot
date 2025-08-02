
from pydantic import BaseModel
from typing import Optional, Any 

class ErrorResponse(BaseModel):
    status: str = "error"
    message: str
    error_code: Optional[str] = None
    resolution: Optional[str] = None
    data: Optional[Any] = None
    role: Optional[str] = None

