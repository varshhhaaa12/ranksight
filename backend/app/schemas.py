"""Request bodies (validated by Pydantic -> FastAPI returns 422 automatically for bad shapes)."""
from pydantic import BaseModel, Field

from .config import MAX_DEPTH_LIMIT, MAX_PAGES_LIMIT


class AuditRequest(BaseModel):
    url: str = Field(..., description="Website to audit, e.g. https://www.notion.com", examples=["https://cal.com"])
    max_pages: int | None = Field(None, ge=1, le=MAX_PAGES_LIMIT, description="Page limit (default from .env)")
    max_depth: int | None = Field(None, ge=0, le=MAX_DEPTH_LIMIT, description="Link depth from the home page")


class ProjectionRequest(BaseModel):
    issue_ids: list[str] = Field(default_factory=list, description="Issues assumed fixed in the simulation")
