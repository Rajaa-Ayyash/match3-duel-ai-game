
from typing import get_args

from models.knowledge_selection_models import (
    KnowledgeSelection,
    SelectionStatus
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service
)


class KnowledgeSelectionSchemaService:

    def build_schema(self) -> dict:

        fact_ids = (
            knowledge_catalog_service.get_fact_ids()
        )

        if not fact_ids:

            raise RuntimeError(
                "Knowledge catalog is empty."
            )

        if any(
            not isinstance(fact_id, str)
            or not fact_id
            or fact_id != fact_id.strip()
            for fact_id in fact_ids
        ):

            raise RuntimeError(
                "Knowledge catalog contains invalid fact IDs."
            )

        if len(fact_ids) != len(set(fact_ids)):

            raise RuntimeError(
                "Knowledge catalog contains duplicate fact IDs."
            )

        schema = KnowledgeSelection.model_json_schema()

        properties = schema["properties"]

        properties["status"]["enum"] = list(
            get_args(SelectionStatus)
        )

        properties["selected_facts"]["items"] = {
            "type": "string",
            "enum": list(fact_ids)
        }

        properties["selected_facts"]["minItems"] = 0

        properties["selected_facts"]["uniqueItems"] = True

        schema["additionalProperties"] = False

        return schema


knowledge_selection_schema_service = (
    KnowledgeSelectionSchemaService()
)
