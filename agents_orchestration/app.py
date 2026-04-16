import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from DI.container import register_services
from controllers.greet_controller import  greet_router
from controllers.document_processing_controller import document_processing_router
from controllers.blob_sas_controller import blob_sas_router
from config.logging_config import configure_logging
from config.settings import settings

configure_logging()

log = logging.getLogger("kaizen.app")

app = FastAPI(title="agents-orchestration")

# Add CORS middleware allowing all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_ = settings
register_services()
log.info("Agents orchestration services initialized")

# Register the greet SSE route
app.include_router(greet_router)
app.include_router(document_processing_router)
app.include_router(blob_sas_router)

@app.get("/health")
def health() -> dict[str, str]:
	return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8090, reload=True)
