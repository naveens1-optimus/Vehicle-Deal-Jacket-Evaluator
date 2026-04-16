import json

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient

from config.settings import settings
from services.interfaces.ai_search_service import IAISearchService


class AISearchService(IAISearchService):
    def __init__(self):
        self._endpoint = settings.azure_ai_search_settings.endpoint
        self._index_name = settings.azure_ai_search_settings.index_name
        self._api_key = settings.azure_ai_search_settings.api_key
        self._last_processed_result = ""

        self._client = SearchClient(
            endpoint=self._endpoint,
            index_name=self._index_name,
            credential=AzureKeyCredential(self._api_key),
        )

    async def search(self, query: str, province: str, rule_type: str, top: int = 5) -> str:
        if not query or not query.strip():
            raise ValueError("query is required")
        if not province or not province.strip():
            raise ValueError("province is required")
        if not rule_type or not rule_type.strip():
            raise ValueError("rule_type is required")

        province_escaped = province.replace("'", "''")
        rule_type_escaped = rule_type.replace("'", "''")
        filter_expr = f"province eq '{province_escaped}' and rule_type eq '{rule_type_escaped}'"

        results = self._client.search(
            search_text=query,
            filter=filter_expr,
            top=top,
            include_total_count=False,
        )
        result_list = [dict(item) for item in results]

        merged_result = "\n\n".join(
            json.dumps(item, ensure_ascii=True) for item in result_list
        )
        if not merged_result:
            merged_result = "No matching rules found."

        # Save the post-processed merged output for current service lifetime.
        self._last_processed_result = merged_result
        return merged_result
