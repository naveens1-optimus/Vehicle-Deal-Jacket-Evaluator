import httpx
from services.interfaces.mistral_ocr_service import IMistralOCRService
from services.interfaces.blob_service import IBlobService
from config.settings import settings
import base64
import io

from utilities.pdf_chunk_utils import split_pdf_into_chunks

class MistralOCRService(IMistralOCRService):
    def __init__(self, blob_service: IBlobService):
        self._blob_service = blob_service
        self._model = settings.mistral_ocr.model
        self._max_pages = settings.mistral_ocr.max_pages
        self._max_mb = settings.mistral_ocr.max_mb
        self._timeout_seconds = settings.mistral_ocr.timeout_seconds
        self._endpoint = settings.mistral_ocr.endpoint
        self._api_key = settings.mistral_ocr.api_key

    async def extract(self, url: str, mode: str = "classification") -> str:
        # Get SAS token and build SAS URL
        sas_token = await self._blob_service.get_sas_token(url, permission="r")
        sas_url = f"{url}?{sas_token}"
        # Download PDF
        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            response = await client.get(sas_url)
            response.raise_for_status()
            pdf_bytes = response.content
        # Chunk PDF
        chunks = split_pdf_into_chunks(pdf_bytes, self._max_pages, self._max_mb)
        # Send all chunks to Mistral in parallel and consolidate the markdown responses
        import asyncio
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
        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            resp = await client.post(
                f"{self._endpoint}/providers/mistral/azure/ocr",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self._api_key}",
                },
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
        return data.get("pages", [])

