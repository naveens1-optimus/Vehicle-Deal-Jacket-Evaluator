import os

def get_env(var_name: str, default_value: str) -> str:
    value = os.getenv(var_name)
    if value is None or not value.strip():
        return default_value
    return value.strip()
