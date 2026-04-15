from pydantic import BaseModel

class ProcessDocumentInput(BaseModel):
    url: str
    session_id: str
