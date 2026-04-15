import io
from pypdf import PdfReader, PdfWriter

def split_pdf_into_chunks(pdf_bytes: bytes, max_pages: int, max_mb: float):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    size_mb = len(pdf_bytes) / (1024 * 1024)
    if total_pages <= max_pages and size_mb <= max_mb:
        return [(pdf_bytes, 0)]
    chunks = []
    for start in range(0, total_pages, max_pages):
        end = min(start + max_pages, total_pages)
        writer = PdfWriter()
        for page_num in range(start, end):
            writer.add_page(reader.pages[page_num])
        buf = io.BytesIO()
        writer.write(buf)
        chunk_bytes = buf.getvalue()
        chunks.append((chunk_bytes, start))
    return chunks
