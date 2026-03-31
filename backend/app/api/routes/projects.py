from fastapi import APIRouter, Depends

from app.api.dependencies import Container, get_container
from app.api.schemas.projects import ProjectResponse

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(container: Container = Depends(get_container)) -> list[ProjectResponse]:
    return [
        ProjectResponse(
            project_id=project.project_id,
            name=project.name,
            description=project.description,
        )
        for project in container.settings_service.list_projects()
    ]
