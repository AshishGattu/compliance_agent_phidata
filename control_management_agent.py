#!/usr/bin/env python3
"""
Audit Integration Wrapper
Automatically logs all agent activities to the audit trail
"""

import functools
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime
from audit_trail_agent import AuditTrailAgent

# Global audit trail agent instance
_audit_agent = None

def get_audit_agent():
    """Get or create the global audit agent"""
    global _audit_agent
    if _audit_agent is None:
        _audit_agent = AuditTrailAgent()
    return _audit_agent

def audit_log(
    agent_name: str,
    event_type: str,
    collection: str,
    operation_description: str = None,
    severity: str = "info"
):
    """Decorator to automatically log agent operations"""
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Get the audit agent
            audit_agent = get_audit_agent()
            
            # Extract record ID if possible
            record_id = kwargs.get('control_id') or kwargs.get('evidence_id') or kwargs.get('ticket_id') or 'unknown'
            
            # Get before state if it's an update operation
            before_state = None
            if event_type == "update" and hasattr(args[0], 'db'):
                try:
                    # Try to get current state before update
                    toolkit = args[0]
                    if collection == "controls":
                        current = toolkit.db[toolkit.controls_collection].find_one({
                            "$or": [{"controlID": record_id}, {"control_id": record_id}]
                        })
                        if current:
                            current["_id"] = str(current["_id"])
                            before_state = current
                    elif collection == "evidence_repository":
                        current = toolkit.db["evidence_repository"].find_one({"evidence_id": record_id})
                        if current:
                            current["_id"] = str(current["_id"])
                            before_state = current
                except Exception:
                    pass  # If we can't get before state, continue without it
            
            # Execute the actual function
            result = func(*args, **kwargs)
            
            # Log the event after successful execution
            if isinstance(result, dict) and result.get("success"):
                # Extract after state from result
                after_state = None
                if "control" in result:
                    after_state = result["control"]
                elif "evidence_record" in result:
                    after_state = result["evidence_record"]
                elif "new_controls" in result:
                    after_state = {"generated_controls": len(result["new_controls"])}
                elif "new_tests" in result:
                    after_state = {"generated_tests": len(result["new_tests"])}
                
                # Create description
                description = operation_description or f"{agent_name} performed {event_type} operation"
                if result.get("message"):
                    description = result["message"]
                
                # Log the audit event
                audit_agent.log_system_event(
                    source_agent=agent_name,
                    event_type=event_type,
                    collection=collection,
                    record_id=str(record_id),
                    description=description,
                    before_data=before_state,
                    after_data=after_state,
                    severity=severity
                )
            
            return result
        
        return wrapper
    return decorator

# Enhanced agent toolkit classes with automatic audit logging

class AuditedControlManagementToolkit:
    """Control Management Toolkit with automatic audit logging"""
    
    def __init__(self, original_toolkit):
        self.original = original_toolkit
        # Copy all attributes from original
        for attr in dir(original_toolkit):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(original_toolkit, attr))
    
    @audit_log("control_management_agent", "update", "controls")
    def get_control_by_id(self, control_id: str) -> Dict[str, Any]:
        return self.original.get_control_by_id(control_id)
    
    @audit_log("control_management_agent", "update", "controls")
    def update_control(self, control_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        return self.original.update_control(control_id, updates)
    
    @audit_log("control_management_agent", "enhance", "controls", severity="warning")
    def enhance_control_from_policy(self, control_id: str, policy_recommendations: Dict[str, Any]) -> Dict[str, Any]:
        return self.original.enhance_control_from_policy(control_id, policy_recommendations)
    
    @audit_log("control_management_agent", "analyze", "controls")
    def search_controls(self, query: Optional[str] = None, department: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
        return self.original.search_controls(query, department, limit)

class AuditedControlGenerationToolkit:
    """Control Generation Toolkit with automatic audit logging"""
    
    def __init__(self, original_toolkit):
        self.original = original_toolkit
        for attr in dir(original_toolkit):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(original_toolkit, attr))
    
    @audit_log("control_generation_agent", "generate", "controls", severity="warning")
    def generate_new_controls_from_policy(self, policy_content: str, department_id: str, query_context: Optional[str] = None, max_controls: int = 5) -> Dict[str, Any]:
        return self.original.generate_new_controls_from_policy(policy_content, department_id, query_context, max_controls)
    
    @audit_log("control_generation_agent", "create", "controls", severity="warning")
    def save_generated_controls(self, controls: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self.original.save_generated_controls(controls)

class AuditedTestGenerationToolkit:
    """Test Generation Toolkit with automatic audit logging"""
    
    def __init__(self, original_toolkit):
        self.original = original_toolkit
        for attr in dir(original_toolkit):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(original_toolkit, attr))
    
    @audit_log("test_generation_agent", "generate", "complianceDB_test", severity="info")
    def generate_new_tests_from_policy(self, policy_content: str, control_id: str, department_id: str, query_context: Optional[str] = None, max_tests: int = 3) -> Dict[str, Any]:
        return self.original.generate_new_tests_from_policy(policy_content, control_id, department_id, query_context, max_tests)
    
    @audit_log("test_generation_agent", "create", "complianceDB_test")
    def save_generated_tests(self, tests: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self.original.save_generated_tests(tests)

class AuditedEvidenceProcessingToolkit:
    """Evidence Processing Toolkit with automatic audit logging"""
    
    def __init__(self, original_toolkit):
        self.original = original_toolkit
        for attr in dir(original_toolkit):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(original_toolkit, attr))
    
    @audit_log("evidence_processing_agent", "upload", "evidence_repository", severity="info")
    def process_evidence_upload(self, control_id: str, evidence_type: str, evidence_description: str, file_content: Optional[str] = None, file_name: Optional[str] = None, uploaded_by: str = "system_user", additional_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.original.process_evidence_upload(control_id, evidence_type, evidence_description, file_content, file_name, uploaded_by, additional_metadata)
    
    @audit_log("evidence_processing_agent", "resolve", "gap_resolutions", severity="warning")
    def resolve_compliance_gaps(self, control_id: str, gap_resolution_notes: Optional[str] = None) -> Dict[str, Any]:
        return self.original.resolve_compliance_gaps(control_id, gap_resolution_notes)

class AuditedGapAnalysisToolkit:
    """Gap Analysis Toolkit with automatic audit logging"""
    
    def __init__(self, original_toolkit):
        self.original = original_toolkit
        for attr in dir(original_toolkit):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(original_toolkit, attr))
    
    @audit_log("gap_analysis_agent", "analyze", "controls", severity="info")
    def perform_bulk_gap_analysis(self, department: Optional[str] = None, framework: Optional[str] = None, limit: int = 50) -> Dict[str, Any]:
        return self.original.perform_bulk_gap_analysis(department, framework, limit)
    
    @audit_log("gap_analysis_agent", "generate", "gap_resolutions")
    def generate_remediation_roadmap(self, gap_analysis: Dict[str, Any], timeline_weeks: int = 12) -> Dict[str, Any]:
        return self.original.generate_remediation_roadmap(gap_analysis, timeline_weeks)

class AuditedServiceNowToolkit:
    """ServiceNow Toolkit with automatic audit logging"""
    
    def __init__(self, original_toolkit):
        self.original = original_toolkit
        for attr in dir(original_toolkit):
            if not attr.startswith('_'):
                setattr(self, attr, getattr(original_toolkit, attr))
    
    @audit_log("servicenow_integration_agent", "create", "ServiceNow")
    def create_compliance_ticket(self, title: str, description: str, control_id: Optional[str] = None, priority: str = "3 - Moderate", assigned_to: Optional[str] = None) -> Dict[str, Any]:
        return self.original.create_compliance_ticket(title, description, control_id, priority, assigned_to)
    
    @audit_log("servicenow_integration_agent", "update", "ServiceNow")
    def update_ticket_status(self, ticket_number: str, new_status: str, resolution_notes: Optional[str] = None, assigned_to: Optional[str] = None) -> Dict[str, Any]:
        return self.original.update_ticket_status(ticket_number, new_status, resolution_notes, assigned_to)

# Wrapper function to apply audit logging to existing agents
def wrap_agent_with_audit_logging(agent, agent_name: str):
    """Wrap an existing agent with audit logging capabilities"""
    
    original_toolkit = agent.toolkit
    
    # Create audited version based on agent type
    if agent_name == "control_management_agent":
        agent.toolkit = AuditedControlManagementToolkit(original_toolkit)
    elif agent_name == "control_generation_agent":
        agent.toolkit = AuditedControlGenerationToolkit(original_toolkit)
    elif agent_name == "test_generation_agent":
        agent.toolkit = AuditedTestGenerationToolkit(original_toolkit)
    elif agent_name == "evidence_processing_agent":
        agent.toolkit = AuditedEvidenceProcessingToolkit(original_toolkit)
    elif agent_name == "gap_analysis_agent":
        agent.toolkit = AuditedGapAnalysisToolkit(original_toolkit)
    elif agent_name == "servicenow_integration_agent":
        agent.toolkit = AuditedServiceNowToolkit(original_toolkit)
    
    return agent

# Convenience function to log custom events from anywhere in the system
def log_custom_audit_event(
    agent_name: str,
    event_type: str,
    collection: str,
    record_id: str,
    description: str,
    before_data: Optional[Dict] = None,
    after_data: Optional[Dict] = None,
    severity: str = "info"
):
    """Log custom audit events from anywhere in the system"""
    audit_agent = get_audit_agent()
    return audit_agent.log_system_event(
        source_agent=agent_name,
        event_type=event_type,
        collection=collection,
        record_id=record_id,
        description=description,
        before_data=before_data,
        after_data=after_data,
        severity=severity
    )