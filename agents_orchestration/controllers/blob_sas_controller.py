import logging

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse

from config.settings import settings
from utilities.blob_sas_utils import build_read_sas_url


blob_sas_router = APIRouter()
log = logging.getLogger("kaizen.controllers.blob_sas")


@blob_sas_router.get("/blob/sas-token")
async def get_blob_read_sas(
    url: str = Query(..., description="Blob URL without SAS token"),
    expiry_minutes: int = Query(15, ge=1, le=60),
):
    try:
        sas_url = build_read_sas_url(
            blob_url=url,
            connection_string=settings.azure_blob_storage_settings.connection_string,
            expiry_minutes=expiry_minutes,
        )
        return JSONResponse(content={"sas_url": sas_url, "expiry_minutes": expiry_minutes})
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        log.exception("Failed to generate read SAS | url=%s error=%s", url, exc)
        raise HTTPException(status_code=500, detail="Failed to generate SAS token")
