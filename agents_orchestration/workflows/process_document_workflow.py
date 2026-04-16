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
from executers.classify_executor import ClassifyExecutor
from executers.split_executor import SplitExecutor
from executers.extraction_executor import ExtractionExecutor
from executers.address_consistency_executor import AddressConsistencyExecutor
from executers.vehicle_consistency_executor import VehicleConsistencyExecutor
from executers.fi_alignment_executor import FIAlignmentExecutor
from executers.signature_presence_executor import SignaturePresenceExecutor
from executers.consistency_aggregator_executor import ConsistencyAggregatorExecutor
from executers.province_detection_executor import ProvinceDetectionExecutor

log = logging.getLogger("kaizen.workflow.process_document")

def _build_process_document_graph(classify_executor: ClassifyExecutor, split_executor: SplitExecutor,
                                   extraction_executor: ExtractionExecutor,
                                   address_executor: AddressConsistencyExecutor,
                                   vehicle_executor: VehicleConsistencyExecutor,
                                   fi_executor: FIAlignmentExecutor,
                                   signature_executor: SignaturePresenceExecutor,
                                   consistency_aggregator: ConsistencyAggregatorExecutor,
                                   province_executor: ProvinceDetectionExecutor):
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
    ProvinceDetectionExecutor runs after aggregation, infers province from extraction payload,
    updates workflow state, and persists the final enriched state.
    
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
    
    classify_executor = ClassifyExecutor(classify_agent, cosmos_service, workflow_id, progress_queue)
    split_executor = SplitExecutor(split_agent, cosmos_service, workflow_id, progress_queue)
    extraction_executor = ExtractionExecutor(extraction_agent, cosmos_service, workflow_id, progress_queue)
    address_executor = AddressConsistencyExecutor(address_consistency_agent, cosmos_service, workflow_id)
    vehicle_executor = VehicleConsistencyExecutor(vehicle_consistency_agent, cosmos_service, workflow_id)
    fi_executor = FIAlignmentExecutor(fi_alignment_agent, cosmos_service, workflow_id)
    signature_executor = SignaturePresenceExecutor(signature_presence_agent, cosmos_service, workflow_id)
    consistency_aggregator = ConsistencyAggregatorExecutor(cosmos_service, workflow_id)
    province_executor = ProvinceDetectionExecutor(province_detection_agent, cosmos_service, workflow_id)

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
    )
