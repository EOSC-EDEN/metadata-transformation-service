from typing import Annotated

from fastapi import Depends, Request

from mts.core.transformation import TransformationService


def get_service(request: Request) -> TransformationService:
    return request.app.state.service


ServiceDep = Annotated[TransformationService, Depends(get_service)]
