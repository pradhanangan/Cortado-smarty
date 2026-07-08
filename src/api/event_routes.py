
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import httpx

from src.services.third_party_service import ThirdPartyService

router = APIRouter()


def get_third_party_service() -> ThirdPartyService:
    return ThirdPartyService()


class EventDetails(BaseModel):
    event_name: str


@router.post("/generate_event_description")
async def generate_event_description(
    event: EventDetails,
    service: ThirdPartyService = Depends(get_third_party_service),
):
  try:
    return await service.generate_event_description(event)
  except httpx.HTTPError as ex:
    raise HTTPException(
      status_code=502,
      detail=str(ex)
    )