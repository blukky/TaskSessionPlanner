from pydantic import BaseModel, ConfigDict


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str
    name: str
    description: str
