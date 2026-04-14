import azure.functions as func

from config.settings import settings

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

_ = settings


@app.route(route=settings.health_endpoint_settings.route)
def health(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse("ok", status_code=200)