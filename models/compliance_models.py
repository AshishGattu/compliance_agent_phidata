from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class ComplianceDomain(Enum):
    """9 Core Compliance Domains"""
    INFORMATION_SECURITY_POLICY = "information_security_policy"
    ORGANIZATION_OF_INFORMATION_SECURITY = "organization_of_information_security"
    HUMAN_RESOURCE_SECURITY = "human_resource_security"
    ASSET_MANAGEMENT = "asset_management"
    ACCESS_CONTROL = "access_control"
    CRYPTOGRAPHY = "cryptography"
    PHYSICAL_SECURITY = "physical_security"
    OPERATIONS_SECURITY = "operations_security"
    COMMUNICATIONS_SECURITY = "communications_security"

class PolicyFramework(Enum):
    """Supported Policy Frameworks"""
    ISO_27001 = "iso_27001"
    RBI = "rbi"
    TRM = "trm"

class ControlMapping(BaseModel):
    """Policy to Control Mapping with Confidence Score"""
    control_id: str = Field(..., description="Control identifier (e.g., CTRL-021)")
    policy_reference: str = Field(..., description="Policy document reference")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Mapping confidence (0-1)")
    domain: ComplianceDomain = Field(..., description="Compliance domain classification")
    framework: PolicyFramework = Field(..., description="Source policy framework")
    requirements: List[str] = Field(default=[], description="Specific requirements from policy")
    gaps_identified: List[str] = Field(default=[], description="Identified compliance gaps")

class PolicyAnalysisResult(BaseModel):
    """Result from policy document analysis"""
    document_id: str
    framework: PolicyFramework
    domain_classifications: Dict[ComplianceDomain, float]
    control_mappings: List[ControlMapping]
    key_requirements: List[str]
    analysis_timestamp: datetime = Field(default_factory=datetime.now)
    confidence_overall: float = Field(..., ge=0.0, le=1.0)

class SemanticSearchResult(BaseModel):
    """Result from semantic search in policy vectors"""
    document_chunk: str
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    source_document: str
    framework: PolicyFramework
    page_number: Optional[int] = None
    section: Optional[str] = None

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    priority: str = "normal"  # low, normal, high, critical
    correlation_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    requires_response: bool = True
    response_timeout: int = 30

class PolicyInterpretationRequest(BaseModel):
    """Request for policy interpretation"""
    control_id: Optional[str] = None
    query_text: str
    frameworks: List[PolicyFramework] = Field(default=[])
    domains: List[ComplianceDomain] = Field(default=[])
    max_results: int = 5

class PolicyAnalysisResponse(BaseModel):
    """Response from policy analysis"""
    request_id: str
    analysis_results: List[PolicyAnalysisResult]
    semantic_matches: List[SemanticSearchResult]
    recommendations: List[str]
    processing_time: float