import os
from dotenv import load_dotenv

def load_local_env() -> None:
    # .env is expected to be in agents_orchestration, and app starts from agents_orchestration/app.py.
    load_dotenv(".env")

def get_required_env(var_name: str) -> str:
    value = os.getenv(var_name)
    if value is None or not value.strip():
        raise ValueError(f"Missing required environment variable: {var_name}")
    return value
