import asyncio
import logging
from contextlib import AsyncExitStack
from agent_framework import WorkflowBuilder
from agents.classify_agent import create_classify_agent
from agents.split_agent import create_split_agent
from agents.extraction_agent import create_extraction_agent
from agents.address_consistency_agent import create_address_consistency_agent
from agents.vehicle_consistency_agent import create_vehicle_consistency_agent
from agents.fi_alignment_agent import create_fi_alignment_agent
from agents.signature_presence_agent import create_signature_presence_agent
from agents.province_detection_agent import create_province_detection_agent
from agents.automotive_rules_validation_agent import create_automotive_rules_validation_agent
from agents.provincial_rules_validation_agent import create_provincial_rules_validation_agent
from agents.federal_rules_validation_agent import create_federal_rules_validation_agent
from executers.classify_executor import ClassifyExecutor
from executers.split_executor import SplitExecutor
from executers.extraction_executor import ExtractionExecutor
from executers.address_consistency_executor import AddressConsistencyExecutor
from executers.vehicle_consistency_executor import VehicleConsistencyExecutor
from executers.fi_alignment_executor import FIAlignmentExecutor
from executers.signature_presence_executor import SignaturePresenceExecutor
from executers.consistency_aggregator_executor import ConsistencyAggregatorExecutor
from executers.province_detection_executor import ProvinceDetectionExecutor
from executers.automotive_rules_validation_executor import AutomotiveRulesValidationExecutor
from executers.provincial_rules_validation_executor import ProvincialRulesValidationExecutor
from executers.federal_rules_validation_executor import FederalRulesValidationExecutor
from executers.rules_validation_aggregator_executor import RulesValidationAggregatorExecutor

log = logging.getLogger("kaizen.workflow.process_document")

def _build_process_document_graph(classify_executor: ClassifyExecutor, split_executor: SplitExecutor,
                                   extraction_executor: ExtractionExecutor,
                                   address_executor: AddressConsistencyExecutor,
                                   vehicle_executor: VehicleConsistencyExecutor,
                                   fi_executor: FIAlignmentExecutor,
                                   signature_executor: SignaturePresenceExecutor,
                                   consistency_aggregator: ConsistencyAggregatorExecutor,
                                   province_executor: ProvinceDetectionExecutor,
                                   automotive_rules_executor: AutomotiveRulesValidationExecutor,
                                   provincial_rules_executor: ProvincialRulesValidationExecutor,
                                   federal_rules_executor: FederalRulesValidationExecutor,
                                   rules_validation_aggregator: RulesValidationAggregatorExecutor):
    return (
        WorkflowBuilder(start_executor=classify_executor)
        .add_edge(classify_executor, split_executor)
        .add_edge(split_executor, extraction_executor)
        .add_edge(extraction_executor, address_executor)
        .add_edge(extraction_executor, vehicle_executor)
        .add_edge(extraction_executor, fi_executor)
        .add_edge(extraction_executor, signature_executor)
        .add_edge(address_executor, consistency_aggregator)
        .add_edge(vehicle_executor, consistency_aggregator)
        .add_edge(fi_executor, consistency_aggregator)
        .add_edge(signature_executor, consistency_aggregator)
        .add_edge(consistency_aggregator, province_executor)
        .add_edge(province_executor, automotive_rules_executor)
        .add_edge(province_executor, provincial_rules_executor)
        .add_edge(province_executor, federal_rules_executor)
        .add_edge(automotive_rules_executor, rules_validation_aggregator)
        .add_edge(provincial_rules_executor, rules_validation_aggregator)
        .add_edge(federal_rules_executor, rules_validation_aggregator)
        .build()
    )

async def setup_process_document_workflow(stack: AsyncExitStack, cosmos_service, workflow_id: str, progress_queue: asyncio.Queue | None = None):
    """
    Build and return a workflow:
    ClassifyExecutor → SplitExecutor → ExtractionExecutor (parallel) →
    [AddressConsistencyExecutor || VehicleConsistencyExecutor || FIAlignmentExecutor || SignaturePresenceExecutor] →
    ConsistencyAggregatorExecutor.
    
    The Classification step identifies document types.
    The Split step divides the PDF by document type.
    The Extraction step processes each split document in parallel for structured extraction.
    The consistency steps validate address, vehicle details, F&I semantic alignment,
    and placeholder-vs-signature presence concurrently.
    The aggregator merges all 4 outputs and persists consistency data.
    ProvinceDetectionExecutor runs after aggregation, infers country/province from extraction payload.
    AutomotiveRulesValidationExecutor, ProvincialRulesValidationExecutor, and FederalRulesValidationExecutor
    then validate each document against fetched rules in parallel.
    RulesValidationAggregatorExecutor collects rule-validation outputs and persists final enriched state.
    
    The caller is responsible for keeping ``stack`` open for the full lifetime of the session.
    """
    classify_agent = await create_classify_agent(stack)
    split_agent = await create_split_agent(stack)
    extraction_agent = await create_extraction_agent(stack)
    address_consistency_agent = await create_address_consistency_agent()
    vehicle_consistency_agent = await create_vehicle_consistency_agent()
    fi_alignment_agent = await create_fi_alignment_agent()
    signature_presence_agent = await create_signature_presence_agent(stack)
    province_detection_agent = await create_province_detection_agent()
    automotive_rules_agent = await create_automotive_rules_validation_agent(stack)
    provincial_rules_agent = await create_provincial_rules_validation_agent(stack)
    federal_rules_agent = await create_federal_rules_validation_agent(stack)

    classify_executor = ClassifyExecutor(classify_agent, cosmos_service, workflow_id, progress_queue)
    split_executor = SplitExecutor(split_agent, cosmos_service, workflow_id, progress_queue)
    extraction_executor = ExtractionExecutor(extraction_agent, cosmos_service, workflow_id, progress_queue)
    address_executor = AddressConsistencyExecutor(address_consistency_agent, cosmos_service, workflow_id)
    vehicle_executor = VehicleConsistencyExecutor(vehicle_consistency_agent, cosmos_service, workflow_id)
    fi_executor = FIAlignmentExecutor(fi_alignment_agent, cosmos_service, workflow_id)
    signature_executor = SignaturePresenceExecutor(signature_presence_agent, cosmos_service, workflow_id)
    consistency_aggregator = ConsistencyAggregatorExecutor(cosmos_service, workflow_id)
    province_executor = ProvinceDetectionExecutor(province_detection_agent, cosmos_service, workflow_id)
    automotive_rules_executor = AutomotiveRulesValidationExecutor(automotive_rules_agent, cosmos_service, workflow_id)
    provincial_rules_executor = ProvincialRulesValidationExecutor(provincial_rules_agent, cosmos_service, workflow_id)
    federal_rules_executor = FederalRulesValidationExecutor(federal_rules_agent, cosmos_service, workflow_id)
    rules_validation_aggregator = RulesValidationAggregatorExecutor(cosmos_service, workflow_id)

    return _build_process_document_graph(
        classify_executor,
        split_executor,
        extraction_executor,
        address_executor,
        vehicle_executor,
        fi_executor,
        signature_executor,
        consistency_aggregator,
        province_executor,
        automotive_rules_executor,
        provincial_rules_executor,
        federal_rules_executor,
        rules_validation_aggregator,
    )
