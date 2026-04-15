import io
import logging
import re
from typing import List

import httpx
from pypdf import PdfReader, PdfWriter

log = logging.getLogger("kaizen.utilities.pdf_split")


def _parse_page_spec(spec: str) -> List[int]:
    """
    Parse a page spec string such as "1", "2-3", "4,9", "5-6,10" into a
    sorted, de-duplicated list of 0-based page indices.
    """
    if not isinstance(spec, str):
        raise ValueError(f"pages must be a string, got {type(spec).__name__}")

    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            start, end = int(bounds[0].strip()), int(bounds[1].strip())
            if start <= 0 or end <= 0 or end < start:
                raise ValueError(f"invalid page range '{part}'")
            pages.update(range(start - 1, end))
        else:
            page = int(part)
            if page <= 0:
                raise ValueError(f"invalid page number '{part}'")
            pages.add(page - 1)
    return sorted(pages)


async def split_and_upload_pdf(
    pdf_url: str,
    documents: List[dict],
    blob_service,
    split_container: str,
    session_id: str,
) -> List[dict]:
    """
    Download a PDF, split it per the provided document page ranges, upload each
    split to blob storage, and return a list of:
        { "type": <str>, "pages": <str>, "split_document_url": <str> }

    Args:
        pdf_url:         Source blob URL of the PDF.
        documents:       List of dicts with "type" and "pages" keys.
        blob_service:    IBlobService instance used to get SAS tokens and upload.
        split_container: Blob container name for split document uploads.
    """
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id is required for split uploads")

    log.info(
        "split_and_upload_pdf start | split_container=%s session_id=%s docs=%d",
        split_container,
        session_id,
        len(documents),
    )

    sas_token = await blob_service.get_sas_token(pdf_url, permission="r")
    sas_url = f"{pdf_url}?{sas_token}"

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.get(sas_url)
        response.raise_for_status()
        pdf_bytes = response.content

    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    log.info("split_and_upload_pdf source loaded | total_pages=%d", total_pages)

    results: List[dict] = []
    for idx, doc in enumerate(documents):
        if not isinstance(doc, dict):
            raise ValueError(f"documents[{idx}] must be an object, got {type(doc).__name__}")

        doc_type = doc.get("type", "unknown")
        pages_spec = doc.get("pages", "")
        log.info("split document entry | index=%d type=%s pages=%s", idx, doc_type, pages_spec)

        try:
            page_indices = _parse_page_spec(pages_spec)
        except Exception as exc:
            raise ValueError(
                f"invalid pages in documents[{idx}] type='{doc_type}' pages='{pages_spec}': {exc}"
            ) from exc

        valid_indices = [i for i in page_indices if 0 <= i < total_pages]

        if not valid_indices:
            log.warning(
                "No valid pages for type=%s spec=%s total=%d",
                doc_type, pages_spec, total_pages
            )
            continue

        writer = PdfWriter()
        for page_index in valid_indices:
            writer.add_page(reader.pages[page_index])

        buf = io.BytesIO()
        writer.write(buf)
        split_bytes = buf.getvalue()

        safe_type = re.sub(r"[^a-zA-Z0-9_\-]", "_", doc_type).strip("_")
        if not safe_type:
            safe_type = "unknown_document"
        blob_name = f"{session_id}/{safe_type}.pdf"

        blob_url = await blob_service.upload_blob(
            container_name=split_container,
            blob_name=blob_name,
            data=split_bytes,
            overwrite=True,
        )
        log.info("Uploaded split PDF | type=%s pages=%s url=%s", doc_type, pages_spec, blob_url)

        results.append({
            "type": doc_type,
            "pages": pages_spec,
            "split_document_url": blob_url,
        })

    log.info("split_and_upload_pdf completed | uploaded=%d", len(results))
    return results
