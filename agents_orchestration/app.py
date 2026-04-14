from fastapi import FastAPI
from controllers.greet_controller import router as greet_router

app = FastAPI(title="agents-orchestration")

# Register the greet SSE route
app.include_router(greet_router)

@app.get("/health")
def health() -> dict[str, str]:
	return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8090, reload=True)
