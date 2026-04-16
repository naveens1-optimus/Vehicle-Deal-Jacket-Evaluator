import asyncio
import base64
import logging

import httpx

from config.settings import settings
from services.interfaces.blob_service import IBlobService
from services.interfaces.mistral_ocr_service import IMistralOCRService

from utilities.pdf_chunk_utils import split_pdf_into_chunks


log = logging.getLogger("kaizen.tools.mistral_ocr")

class MistralOCRService(IMistralOCRService):
    def __init__(self, blob_service: IBlobService):
        self._blob_service = blob_service
        self._model = settings.mistral_ocr.model
        self._max_pages = settings.mistral_ocr.max_pages
        self._max_mb = settings.mistral_ocr.max_mb
        self._timeout_seconds = settings.mistral_ocr.timeout_seconds
        self._retry_attempts = settings.mistral_ocr.retry_attempts
        self._retry_base_delay_seconds = settings.mistral_ocr.retry_base_delay_seconds
        self._endpoint = settings.mistral_ocr.endpoint.rstrip("/")
        self._api_key = settings.mistral_ocr.api_key

    async def extract(self, url: str, mode: str = "classification") -> str:
        # Get SAS token and build SAS URL
        sas_token = await self._blob_service.get_sas_token(url, permission="r")
        sas_url = f"{url}?{sas_token}"
        # Download PDF
        async with httpx.AsyncClient(timeout=self._build_timeout()) as client:
            response = await client.get(sas_url)
            response.raise_for_status()
            pdf_bytes = response.content
        # Chunk PDF
        chunks = split_pdf_into_chunks(pdf_bytes, self._max_pages, self._max_mb)
        # Send all chunks to Mistral in parallel and consolidate the markdown responses
        tasks = [self._call_mistral_ocr(chunk_bytes) for chunk_bytes, _ in chunks]
        all_pages_lists = await asyncio.gather(*tasks)

        normalized_mode = (mode or "classification").strip().lower()
        if normalized_mode not in {"classification", "structured"}:
            raise ValueError("Invalid mode. Supported values: 'classification', 'structured'.")

        output_pages = []
        page_number = 1
        for pages in all_pages_lists:
            for page in pages:
                markdown = (page.get("markdown") or "").strip()
                if not markdown:
                    continue

                if normalized_mode == "classification":
                    output_pages.append(f"--- PAGE {page_number} ---\n{markdown}")
                else:
                    output_pages.append(markdown)

                page_number += 1

        return "\n\n".join(output_pages)

    def _build_timeout(self) -> httpx.Timeout:
        return httpx.Timeout(
            timeout=self._timeout_seconds,
            connect=self._timeout_seconds,
            read=self._timeout_seconds,
            write=self._timeout_seconds,
            pool=self._timeout_seconds,
        )

    def _should_retry(self, exc: Exception) -> bool:
        if isinstance(exc, httpx.TimeoutException):
            return True
        if isinstance(exc, httpx.HTTPStatusError):
            status_code = exc.response.status_code
            return status_code == 408 or status_code == 429 or 500 <= status_code < 600
        if isinstance(exc, httpx.RequestError):
            return True
        return False

    async def _post_with_retry(self, *, payload: dict) -> dict:
        last_error: Exception | None = None

        for attempt in range(1, self._retry_attempts + 1):
            try:
                async with httpx.AsyncClient(timeout=self._build_timeout()) as client:
                    resp = await client.post(
                        f"{self._endpoint}/providers/mistral/azure/ocr",
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": f"Bearer {self._api_key}",
                        },
                        json=payload,
                    )
                    resp.raise_for_status()
                    return resp.json()
            except Exception as exc:
                last_error = exc
                if attempt >= self._retry_attempts or not self._should_retry(exc):
                    raise

                delay_seconds = self._retry_base_delay_seconds * (2 ** (attempt - 1))
                log.warning(
                    "Mistral OCR request failed, retrying | attempt=%s/%s delay=%.1fs error=%s",
                    attempt,
                    self._retry_attempts,
                    delay_seconds,
                    exc,
                )
                await asyncio.sleep(delay_seconds)

        if last_error is not None:
            raise last_error
        raise RuntimeError("Mistral OCR request failed without a captured exception")

    async def _call_mistral_ocr(self, chunk_bytes: bytes):
        chunk_base64 = base64.b64encode(chunk_bytes).decode("utf-8")
        payload = {
            "model": self._model,
            "document": {
                "type": "document_url",
                "document_url": f"data:application/pdf;base64,{chunk_base64}",
            },
            "include_image_base64": False,
        }
        data = await self._post_with_retry(payload=payload)
        return data.get("pages", [])

