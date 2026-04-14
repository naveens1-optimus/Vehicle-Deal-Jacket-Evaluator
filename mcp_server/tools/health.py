from tools.helpers import call_function_app_endpoint


def health() -> dict:
    """Check Function App health endpoint and return its result."""
    return call_function_app_endpoint(path_name="health", method="GET", timeout=5)
