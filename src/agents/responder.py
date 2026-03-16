from uuid import UUID
from typing import Any
from src.agents.tools.base import ToolRegistry, SessionContext
from src.agents.tools.registry import create_default_registry
from src.services.nlp_extraction import RequirementExtractor
from src.services.product_matching import ProductMatcher
from src.services.response_package import ResponsePackageGenerator

class ResponderAgent:
    """Agentic pipeline for customer request response.
    Orchestrates: NLP extraction -> existing match -> discovery fallback -> package generation."""

    def __init__(self, registry: ToolRegistry | None = None):
        self.registry = registry or create_default_registry()
        self.extractor = RequirementExtractor()
        self.matcher = ProductMatcher()
        self.packager = ResponsePackageGenerator()

    async def run(
        self,
        session_id: UUID,
        customer_requirement: str,
        customer_context: dict | None = None,
        max_candidates: int = 5,
        user_role: str = "customer_facing",
    ) -> dict[str, Any]:
        context = SessionContext(session_id=session_id, user_role=user_role)
        all_warnings = []

        # Step 1: Extract structured targets from natural language
        extraction = self.extractor.extract(customer_requirement)
        targets = extraction["targets"]

        # Step 2: Search existing products
        existing_matches = await self.matcher.find_matches(
            targets, extraction["application_domain"], max_candidates
        )

        # Step 3: If insufficient matches, run discovery
        new_candidates = []
        if len(existing_matches) < 2:
            search_tool = self.registry.get("formulation_search")
            predict_tool = self.registry.get("property_predict")
            # Simplified discovery for customer response
            search_result = await search_tool.execute(
                {"query": customer_requirement, "limit": max_candidates * 2}, context
            )
            all_warnings.extend(search_result.warnings)

        # Step 4: Screen candidates for toxicity
        screen_tool = self.registry.get("toxicity_screen")
        # Screening would happen here with real candidates

        # Step 5: Generate response package
        package = self.packager.generate(
            existing_matches, new_candidates, targets, customer_context
        )
        package["warnings"] = [{"type": getattr(w, 'type', ''), "message": getattr(w, 'message', '')} for w in all_warnings]

        return package
