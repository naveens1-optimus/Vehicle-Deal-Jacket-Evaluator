import azure.functions as func
import json
import logging
import traceback
from urllib.parse import unquote

from config.logging_config import configure_logging
from config.settings import settings
from di.container import register_services
from di.container import container
from services.interfaces.ai_search_service import IAISearchService
from services.interfaces.mistral_ocr_service import IMistralOCRService
from services.interfaces.blob_service import IBlobService
from utilities.pdf_split_utils import split_and_upload_pdf

configure_logging()
log = logging.getLogger("kaizen.function_app")

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
_ = settings
register_services()
log.info("Function app initialized")

@app.route(route=settings.health_endpoint_settings.route)
def health(req: func.HttpRequest) -> func.HttpResponse:
    return func.HttpResponse("ok", status_code=200)

@app.route(route="pdf/split", methods=["POST"])
async def split_pdf(req: func.HttpRequest) -> func.HttpResponse:
    try:
        data = req.get_json()
        pdf_url = data.get("pdf_url")
        documents = data.get("documents", [])
        session_id = data.get("session_id")
        log.info(
            "pdf/split request received | has_pdf_url=%s session_id=%s documents_count=%s",
            bool(pdf_url),
            session_id,
            len(documents) if isinstance(documents, list) else "invalid-type",
        )
        if not pdf_url or not documents:
            log.warning("pdf/split invalid request payload | payload=%s", data)
            return func.HttpResponse(
                body=json.dumps({"error": "Missing pdf_url or documents"}),
                status_code=400,
                mimetype="application/json"
            )
        blob_service: IBlobService = container[IBlobService]
        split_container = settings.azure_blob_storage_settings.split_document_container_name
        result = await split_and_upload_pdf(pdf_url, documents, blob_service, split_container, session_id=session_id)
        log.info("pdf/split completed | output_documents=%d", len(result))
        return func.HttpResponse(
            body=json.dumps({"documents": result, "status": "ok"}),
            status_code=200,
            mimetype="application/json"
        )
    except Exception as e:
        log.error("pdf/split failed | error=%s", e)
        log.error("pdf/split traceback:\n%s", traceback.format_exc())
        return func.HttpResponse(
            body=json.dumps({"error": str(e)}),
            status_code=500,
            mimetype="application/json"
        )


@app.route(route="ocr/extract", methods=["POST"])
async def extract_ocr(req: func.HttpRequest) -> func.HttpResponse:
    try:
        data = req.get_json()
        url = data.get("url")
        mode = data.get("mode", "classification")
        ocr_service: IMistralOCRService = container[IMistralOCRService]
        result = await ocr_service.extract(url, mode=mode)
        response = {"result": result, "status": "ok"}
        return func.HttpResponse(
            body=json.dumps(response),
            status_code=200,
            mimetype="application/json"
        )
    except Exception as e:
        return func.HttpResponse(
            body=json.dumps({"error": str(e)}),
            status_code=500,
            mimetype="application/json"
        )


@app.route(route="rules/raw", methods=["POST"])
async def get_raw_rules(req: func.HttpRequest) -> func.HttpResponse:
    try:
        data = req.get_json()
        query = (data.get("query") or "").strip()
        province = (data.get("province") or "").strip()
        rule_type = (data.get("rule_type") or "").strip()

        if not query or not province or not rule_type:
            return func.HttpResponse(
                body=json.dumps({"error": "Missing query, province or rule_type"}),
                status_code=400,
                mimetype="application/json",
            )

        ai_search_service: IAISearchService = container[IAISearchService]
        result_payload = await ai_search_service.search(
            query=query,
            province=province,
            rule_type=rule_type,
            top=5,
        )
        return func.HttpResponse(
            body=result_payload,
            status_code=200,
            mimetype="text/plain",
        )
    except Exception as e:
        log.error("rules/raw failed | error=%s", e)
        return func.HttpResponse(
            body=json.dumps({"error": str(e)}),
            status_code=500,
            mimetype="application/json",
        )
    

# endpoint for custom web api skill in azure cognitive search
@app.route(route="url_extractor", methods=["POST"])
def url_extractor(req: func.HttpRequest) -> func.HttpResponse:
   
    try:
        # Parse request body
        req_body = req.get_json()
 
        if not req_body:
            return func.HttpResponse(
                json.dumps({"error": "Request body is required"}),
                status_code=400,
                mimetype="application/json"
            )
 
        values = req_body.get("values", [])
 
        if not values:
            return func.HttpResponse(
                json.dumps({"error": "Values array is required"}),
                status_code=400,
                mimetype="application/json"
            )
 
        output_values = []
 
        # 🔁 Process each record
        for value in values:
            record_id = value.get("recordId")
            data = value.get("data", {})
            url = data.get("url", "")
 
            if not url:
                output_values.append({
                    "recordId": record_id,
                    "data": {},
                    "errors": [{"message": "URL is missing"}],
                    "warnings": None
                })
                continue
 
            try:
                # 🔥 STEP 1: Decode URL (%20 → space)
                decoded_url = unquote(url)
 
                # 🔥 STEP 2: Split path
                parts = decoded_url.split("/")
 
                # 🔥 STEP 3: Extract rule_type and province
                rule_type = ""
                province = ""
 
                if len(parts) >= 3:
                    rule_type = parts[-3].strip()
 
                if len(parts) >= 2:
                    province_full = parts[-2].strip()
                    province = province_full.split("-")[0].strip()
 
                # ✅ Final output
                output_values.append({
                    "recordId": record_id,
                    "data": {
                        "rule_type": rule_type,
                        "province": province
                    },
                    "errors": None,
                    "warnings": None
                })
 
            except Exception as e:
                output_values.append({
                    "recordId": record_id,
                    "data": {},
                    "errors": [{"message": f"Processing error: {str(e)}"}],
                    "warnings": None
                })
 
        # 🔥 FINAL RESPONSE (MANDATORY FORMAT)
        response = {"values": output_values}
 
        return func.HttpResponse(
            json.dumps(response),
            status_code=200,
            mimetype="application/json"
        )
 
    except Exception as e:
        return func.HttpResponse(
            json.dumps({"error": f"Internal server error: {str(e)}"}),
            status_code=500,
            mimetype="application/json"
        )