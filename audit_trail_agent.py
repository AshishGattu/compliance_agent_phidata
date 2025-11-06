#!/usr/bin/env python3
"""
Audit Trail Agent - Task 8
Comprehensive audit logging for all agent activities
Tracks all CRUD operations across the compliance system
"""

import os
import json
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from enum import Enum
from bson import ObjectId

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit
from phi.memory import AgentMemory
from phi.storage.agent.json import JsonFileAgentStorage

from pymongo import MongoClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

class AuditEventType(Enum):
    """Types of audit events"""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    GENERATE = "generate"
    UPLOAD = "upload"
    VALIDATE = "validate"
    RESOLVE = "resolve"
    ENHANCE = "enhance"
    ANALYZE = "analyze"

class AuditSeverity(Enum):
    """Severity levels for audit events"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    requires_response: bool = True

class AuditTrailToolkit(Toolkit):
    """Toolkit for comprehensive audit trail logging"""
    
    def __init__(self):
        super().__init__(name="audit_trail")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.audit_collection = os.getenv("MONGODB_AUDIT_COLLECTION", "control_audit_logs")
        
        # All collections to monitor
        self.monitored_collections = {
            "controls": "Control Management",
            "real_controls": "Real Controls",
            "complianceDB_test": "Test Library", 
            "evidence_repository": "Evidence Processing",
            "compliancerecords": "Compliance Records",
            "gap_resolutions": "Gap Analysis",
            "ServiceNow": "ServiceNow Integration"
        }
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            self._ensure_audit_collection()
            print(f"Audit Trail Agent connected to MongoDB: {self.database_name}")
            print(f"Monitoring collections: {list(self.monitored_collections.keys())}")
        except Exception as e:
            print(f"MongoDB connection error: {e}")
    
    def _ensure_audit_collection(self):
        """Ensure audit collection exists with proper indexes"""
        collections = self.db.list_collection_names()
        
        if self.audit_collection not in collections:
            self.db.create_collection(self.audit_collection)
            print(f"Created audit collection: {self.audit_collection}")
        
        # Create indexes for efficient querying
        try:
            self.db[self.audit_collection].create_index([("timestamp", -1)])
            self.db[self.audit_collection].create_index([("agent_name", 1)])
            self.db[self.audit_collection].create_index([("event_type", 1)])
            self.db[self.audit_collection].create_index([("affected_collection", 1)])
            self.db[self.audit_collection].create_index([("affected_record_id", 1)])
            print("Created audit trail indexes")
        except Exception as e:
            print(f"Index creation warning: {e}")
    
    def log_audit_event(
        self,
        agent_name: str,
        event_type: str,
        affected_collection: str,
        affected_record_id: str,
        event_description: str,
        before_state: Optional[Dict[str, Any]] = None,
        after_state: Optional[Dict[str, Any]] = None,
        user_context: Optional[str] = None,
        severity: str = AuditSeverity.INFO.value,
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Log a comprehensive audit event"""
        try:
            # Generate audit ID
            audit_id = str(ObjectId())
            
            # Create comprehensive audit record
            audit_record = {
                "audit_id": audit_id,
                "timestamp": datetime.now(),
                "agent_name": agent_name,
                "event_type": event_type,
                "affected_collection": affected_collection,
                "affected_record_id": affected_record_id,
                "event_description": event_description,
                "severity": severity,
                "user_context": user_context or "system",
                "session_info": {
                    "ip_address": "127.0.0.1",  # Would be actual IP in production
                    "user_agent": f"{agent_name}_agent",
                    "session_id": f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                },
                "change_details": {
                    "before_state": before_state,
                    "after_state": after_state,
                    "fields_changed": self._identify_changed_fields(before_state, after_state),
                    "change_count": self._count_changes(before_state, after_state)
                },
                "system_metadata": {
                    "database": self.database_name,
                    "collection_description": self.monitored_collections.get(affected_collection, "Unknown"),
                    "operation_source": "agent_automated",
                    "compliance_impact": self._assess_compliance_impact(event_type, affected_collection)
                },
                "additional_metadata": additional_metadata or {}
            }
            
            # Insert audit record
            result = self.db[self.audit_collection].insert_one(audit_record)
            
            if result.inserted_id:
                return {
                    "success": True,
                    "audit_id": audit_id,
                    "message": f"Audit event logged: {event_description}"
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to log audit event"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error logging audit event"
            }
    
    def _identify_changed_fields(
        self, 
        before_state: Optional[Dict[str, Any]], 
        after_state: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Identify which fields were changed"""
        if not before_state or not after_state:
            return []
        
        changed_fields = []
        
        # Check all fields in after_state
        for field, new_value in after_state.items():
            if field.startswith('_'):  # Skip MongoDB internal fields
                continue
                
            old_value = before_state.get(field)
            
            if old_value != new_value:
                changed_fields.append(field)
        
        # Check for removed fields
        for field in before_state.keys():
            if field not in after_state and not field.startswith('_'):
                changed_fields.append(f"{field} (removed)")
        
        return changed_fields
    
    def _count_changes(
        self,
        before_state: Optional[Dict[str, Any]], 
        after_state: Optional[Dict[str, Any]]
    ) -> int:
        """Count the number of changes made"""
        if not before_state or not after_state:
            return 0
        
        changes = 0
        
        for field, new_value in after_state.items():
            if not field.startswith('_'):
                old_value = before_state.get(field)
                if old_value != new_value:
                    changes += 1
        
        return changes
    
    def _assess_compliance_impact(self, event_type: str, collection: str) -> str:
        """Assess the compliance impact of the change"""
        high_impact_combinations = [
            ("create", "controls"),
            ("update", "controls"),
            ("delete", "controls"),
            ("generate", "controls"),
            ("resolve", "gap_resolutions"),
            ("validate", "evidence_repository")
        ]
        
        medium_impact_combinations = [
            ("create", "complianceDB_test"),
            ("update", "compliancerecords"),
            ("upload", "evidence_repository")
        ]
        
        if (event_type, collection) in high_impact_combinations:
            return "HIGH"
        elif (event_type, collection) in medium_impact_combinations:
            return "MEDIUM"
        else:
            return "LOW"
    
    def get_audit_trail(
        self,
        agent_name: Optional[str] = None,
        event_type: Optional[str] = None,
        affected_collection: Optional[str] = None,
        affected_record_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Retrieve audit trail with filtering options"""
        try:
            # Build query filter
            query_filter = {}
            
            if agent_name:
                query_filter["agent_name"] = agent_name
            
            if event_type:
                query_filter["event_type"] = event_type
            
            if affected_collection:
                query_filter["affected_collection"] = affected_collection
            
            if affected_record_id:
                query_filter["affected_record_id"] = affected_record_id
            
            if start_date or end_date:
                date_filter = {}
                if start_date:
                    date_filter["$gte"] = start_date
                if end_date:
                    date_filter["$lte"] = end_date
                query_filter["timestamp"] = date_filter
            
            # Execute query
            audit_records = list(
                self.db[self.audit_collection]
                .find(query_filter)
                .sort("timestamp", -1)
                .limit(limit)
            )
            
            # Convert ObjectIds to strings
            for record in audit_records:
                record["_id"] = str(record["_id"])
            
            # Generate summary statistics
            summary = self._generate_audit_summary(audit_records, query_filter)
            
            return {
                "success": True,
                "audit_records": audit_records,
                "summary": summary,
                "query_filter": query_filter,
                "total_records": len(audit_records),
                "message": f"Retrieved {len(audit_records)} audit records"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error retrieving audit trail"
            }
    
    def _generate_audit_summary(
        self, 
        audit_records: List[Dict[str, Any]], 
        query_filter: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate summary statistics for audit records"""
        
        summary = {
            "total_events": len(audit_records),
            "events_by_agent": {},
            "events_by_type": {},
            "events_by_collection": {},
            "events_by_severity": {},
            "compliance_impact_breakdown": {},
            "recent_activity": [],
            "top_changed_records": {}
        }
        
        for record in audit_records:
            agent = record.get("agent_name", "unknown")
            event_type = record.get("event_type", "unknown")
            collection = record.get("affected_collection", "unknown")
            severity = record.get("severity", "info")
            compliance_impact = record.get("system_metadata", {}).get("compliance_impact", "LOW")
            record_id = record.get("affected_record_id", "")
            
            # Count by agent
            summary["events_by_agent"][agent] = summary["events_by_agent"].get(agent, 0) + 1
            
            # Count by event type
            summary["events_by_type"][event_type] = summary["events_by_type"].get(event_type, 0) + 1
            
            # Count by collection
            summary["events_by_collection"][collection] = summary["events_by_collection"].get(collection, 0) + 1
            
            # Count by severity
            summary["events_by_severity"][severity] = summary["events_by_severity"].get(severity, 0) + 1
            
            # Count by compliance impact
            summary["compliance_impact_breakdown"][compliance_impact] = summary["compliance_impact_breakdown"].get(compliance_impact, 0) + 1
            
            # Track most changed records
            if record_id:
                summary["top_changed_records"][record_id] = summary["top_changed_records"].get(record_id, 0) + 1
        
        # Get recent activity (last 5 events)
        summary["recent_activity"] = [
            {
                "timestamp": record["timestamp"],
                "agent": record.get("agent_name"),
                "event": record.get("event_type"),
                "description": record.get("event_description", "")[:100] + "..." if len(record.get("event_description", "")) > 100 else record.get("event_description", "")
            }
            for record in audit_records[:5]
        ]
        
        return summary
    
    def generate_compliance_report(
        self,
        report_period_days: int = 30,
        include_details: bool = True
    ) -> Dict[str, Any]:
        """Generate comprehensive compliance audit report"""
        try:
            start_date = datetime.now() - timedelta(days=report_period_days)
            end_date = datetime.now()
            
            # Get audit data for the period
            audit_data = self.get_audit_trail(
                start_date=start_date,
                end_date=end_date,
                limit=1000  # Get more records for comprehensive report
            )
            
            if not audit_data["success"]:
                return audit_data
            
            audit_records = audit_data["audit_records"]
            
            # Generate comprehensive report
            report = {
                "report_metadata": {
                    "report_generated": datetime.now(),
                    "report_period": f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}",
                    "report_period_days": report_period_days,
                    "total_events_analyzed": len(audit_records)
                },
                "executive_summary": self._generate_executive_summary(audit_records),
                "agent_activity_analysis": self._analyze_agent_activity(audit_records),
                "compliance_control_changes": self._analyze_control_changes(audit_records),
                "evidence_and_gap_resolution": self._analyze_evidence_gaps(audit_records),
                "risk_and_security_events": self._analyze_risk_events(audit_records),
                "recommendations": self._generate_recommendations(audit_records)
            }
            
            if include_details:
                report["detailed_event_log"] = audit_records[:100]  # Top 100 events
            
            return {
                "success": True,
                "compliance_report": report,
                "message": f"Generated compliance report for {report_period_days} days"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error generating compliance report"
            }
    
    def _generate_executive_summary(self, audit_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate executive summary of audit activity"""
        
        total_events = len(audit_records)
        high_impact_events = len([r for r in audit_records if r.get("system_metadata", {}).get("compliance_impact") == "HIGH"])
        unique_agents = len(set(r.get("agent_name") for r in audit_records))
        unique_controls = len(set(r.get("affected_record_id") for r in audit_records if r.get("affected_collection") == "controls"))
        
        return {
            "total_compliance_events": total_events,
            "high_impact_events": high_impact_events,
            "active_agents": unique_agents,
            "controls_modified": unique_controls,
            "system_health": "HEALTHY" if high_impact_events < total_events * 0.1 else "REQUIRES_ATTENTION",
            "compliance_trend": "IMPROVING" if total_events > 10 else "STABLE"
        }
    
    def _analyze_agent_activity(self, audit_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze activity by agent"""
        agent_analysis = {}
        
        for record in audit_records:
            agent = record.get("agent_name", "unknown")
            
            if agent not in agent_analysis:
                agent_analysis[agent] = {
                    "total_events": 0,
                    "event_types": {},
                    "collections_modified": set(),
                    "high_impact_events": 0,
                    "last_activity": None
                }
            
            analysis = agent_analysis[agent]
            analysis["total_events"] += 1
            
            event_type = record.get("event_type", "unknown")
            analysis["event_types"][event_type] = analysis["event_types"].get(event_type, 0) + 1
            
            collection = record.get("affected_collection")
            if collection:
                analysis["collections_modified"].add(collection)
            
            if record.get("system_metadata", {}).get("compliance_impact") == "HIGH":
                analysis["high_impact_events"] += 1
            
            timestamp = record.get("timestamp")
            if not analysis["last_activity"] or timestamp > analysis["last_activity"]:
                analysis["last_activity"] = timestamp
        
        # Convert sets to lists for JSON serialization
        for agent in agent_analysis:
            agent_analysis[agent]["collections_modified"] = list(agent_analysis[agent]["collections_modified"])
        
        return agent_analysis
    
    def _analyze_control_changes(self, audit_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze control-related changes"""
        control_changes = {
            "controls_created": 0,
            "controls_updated": 0,
            "controls_enhanced": 0,
            "tests_generated": 0,
            "most_modified_controls": {}
        }
        
        for record in audit_records:
            collection = record.get("affected_collection", "")
            event_type = record.get("event_type", "")
            record_id = record.get("affected_record_id", "")
            
            if collection == "controls":
                if event_type == "create" or event_type == "generate":
                    control_changes["controls_created"] += 1
                elif event_type == "update":
                    control_changes["controls_updated"] += 1
                elif event_type == "enhance":
                    control_changes["controls_enhanced"] += 1
                
                # Track most modified controls
                control_changes["most_modified_controls"][record_id] = control_changes["most_modified_controls"].get(record_id, 0) + 1
            
            elif collection == "complianceDB_test":
                if event_type == "create" or event_type == "generate":
                    control_changes["tests_generated"] += 1
        
        return control_changes
    
    def _analyze_evidence_gaps(self, audit_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze evidence and gap resolution activity"""
        evidence_analysis = {
            "evidence_uploaded": 0,
            "evidence_validated": 0,
            "gaps_resolved": 0,
            "compliance_status_changes": 0
        }
        
        for record in audit_records:
            collection = record.get("affected_collection", "")
            event_type = record.get("event_type", "")
            
            if collection == "evidence_repository":
                if event_type == "upload":
                    evidence_analysis["evidence_uploaded"] += 1
                elif event_type == "validate":
                    evidence_analysis["evidence_validated"] += 1
            
            elif collection == "gap_resolutions":
                if event_type == "resolve":
                    evidence_analysis["gaps_resolved"] += 1
            
            elif collection == "compliancerecords":
                if event_type == "update":
                    evidence_analysis["compliance_status_changes"] += 1
        
        return evidence_analysis
    
    def _analyze_risk_events(self, audit_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze risk and security-related events"""
        risk_analysis = {
            "critical_events": 0,
            "warning_events": 0,
            "high_impact_changes": 0,
            "security_related_events": 0
        }
        
        for record in audit_records:
            severity = record.get("severity", "info")
            compliance_impact = record.get("system_metadata", {}).get("compliance_impact", "LOW")
            description = record.get("event_description", "").lower()
            
            if severity == "critical":
                risk_analysis["critical_events"] += 1
            elif severity == "warning":
                risk_analysis["warning_events"] += 1
            
            if compliance_impact == "HIGH":
                risk_analysis["high_impact_changes"] += 1
            
            # Check for security-related terms
            security_terms = ["security", "access", "authentication", "authorization", "breach", "incident"]
            if any(term in description for term in security_terms):
                risk_analysis["security_related_events"] += 1
        
        return risk_analysis
    
    def _generate_recommendations(self, audit_records: List[Dict[str, Any]]) -> List[str]:
        """Generate recommendations based on audit analysis"""
        recommendations = []
        
        # Analyze patterns and generate recommendations
        total_events = len(audit_records)
        high_impact_events = len([r for r in audit_records if r.get("system_metadata", {}).get("compliance_impact") == "HIGH"])
        
        if high_impact_events > total_events * 0.2:
            recommendations.append("High number of high-impact compliance changes detected. Consider implementing additional review processes.")
        
        agent_activity = {}
        for record in audit_records:
            agent = record.get("agent_name", "unknown")
            agent_activity[agent] = agent_activity.get(agent, 0) + 1
        
        if len(agent_activity) < 3:
            recommendations.append("Limited agent activity detected. Consider activating additional compliance automation agents.")
        
        error_events = len([r for r in audit_records if r.get("severity") in ["error", "critical"]])
        if error_events > 0:
            recommendations.append(f"Found {error_events} error/critical events. Review and address system issues.")
        
        evidence_events = len([r for r in audit_records if r.get("affected_collection") == "evidence_repository"])
        if evidence_events < total_events * 0.1:
            recommendations.append("Low evidence processing activity. Encourage more evidence uploads for better compliance coverage.")
        
        if not recommendations:
            recommendations.append("System operating normally. Continue monitoring compliance activities.")
        
        return recommendations

class AuditTrailAgent:
    """
    Audit Trail Agent - Comprehensive audit logging and reporting
    """
    
    def __init__(self, agent_id: str = "audit_trail_agent"):
        self.agent_id = agent_id
        self.toolkit = AuditTrailToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Audit Trail Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are an Audit Trail Agent specialized in comprehensive 
            compliance audit logging and reporting. You track all system activities, 
            generate audit reports, and maintain detailed trails of all agent operations 
            for compliance and governance purposes.""",
            
            instructions=[
                "Log all agent activities with comprehensive audit trails",
                "Track changes across all collections with before/after states",
                "Generate detailed compliance reports and summaries",
                "Identify compliance risks and provide actionable recommendations",
                "Maintain audit data integrity and provide detailed event analysis",
                "Coordinate audit activities across all agents in the system",
                "Format audit information in clear, understandable business language"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Audit Trail Agent '{agent_id}' initialized successfully")
    
    def manage_audit_request(self, operation: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for audit trail operations
        """
        
        operations = {
            "log_event": "log a new audit event",
            "get_trail": "retrieve audit trail with filtering",
            "generate_report": "generate comprehensive compliance report",
            "analyze_activity": "analyze agent activity patterns"
        }
        
        prompt = f"""
        **AUDIT TRAIL REQUEST**
        
        **Operation**: {operation} - {operations.get(operation, 'audit operation')}
        **Parameters**: {kwargs}
        
        Based on the operation, use the appropriate tool:
        
        - **log_event**: Use log_audit_event to record system activities
        - **get_trail**: Use get_audit_trail to retrieve historical audit data
        - **generate_report**: Use generate_compliance_report for comprehensive analysis
        - **analyze_activity**: Analyze patterns and trends in audit data
        
        **RESPONSE FORMAT:**
        
        ## Audit Operation Summary
        [Overview of audit operation performed]
        
        ## Key Findings and Insights
        [Important audit findings and compliance insights]
        
        ## Recommendations and Next Steps
        [Actionable recommendations based on audit analysis]
        
        Execute the audit operation and provide comprehensive audit intelligence.
        """
        
        try:
            response = self.agent.run(prompt)
            return {
                "success": True,
                "agent_response": response.content,
                "operation": operation,
                "parameters": kwargs
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "operation": operation,
                "parameters": kwargs
            }
    
    def handle_a2a_message(self, message: A2AMessage) -> Dict[str, Any]:
        """
        Handle Agent-to-Agent messages for audit logging
        """
        
        try:
            if message.message_type == "audit_event_notification":
                payload = message.payload
                
                result = self.toolkit.log_audit_event(
                    agent_name=payload.get("agent_name", message.source_agent),
                    event_type=payload.get("event_type", "unknown"),
                    affected_collection=payload.get("affected_collection", ""),
                    affected_record_id=payload.get("affected_record_id", ""),
                    event_description=payload.get("event_description", ""),
                    before_state=payload.get("before_state"),
                    after_state=payload.get("after_state"),
                    user_context=payload.get("user_context"),
                    severity=payload.get("severity", "info")
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Audit event logged: {result.get('message', '')}",
                    "audit_id": result.get("audit_id"),
                    "message_id": message.message_id
                }
            
            elif message.message_type == "compliance_report_request":
                payload = message.payload
                
                result = self.toolkit.generate_compliance_report(
                    report_period_days=payload.get("report_period_days", 30),
                    include_details=payload.get("include_details", True)
                )
                
                return {
                    "success": result["success"],
                    "agent_response": f"Compliance report generated: {result.get('message', '')}",
                    "report": result.get("compliance_report"),
                    "message_id": message.message_id
                }
            
            else:
                return {
                    "success": False,
                    "error": f"Unknown message type: {message.message_type}",
                    "message_id": message.message_id
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"A2A message handling failed: {str(e)}",
                "message_id": message.message_id
            }
    
    # Convenience method for other agents to log events easily
    def log_system_event(
        self,
        source_agent: str,
        event_type: str,
        collection: str,
        record_id: str,
        description: str,
        before_data: Optional[Dict] = None,
        after_data: Optional[Dict] = None,
        severity: str = "info"
    ) -> Dict[str, Any]:
        """Convenience method for system-wide audit logging"""
        
        return self.toolkit.log_audit_event(
            agent_name=source_agent,
            event_type=event_type,
            affected_collection=collection,
            affected_record_id=record_id,
            event_description=description,
            before_state=before_data,
            after_state=after_data,
            severity=severity
        )

if __name__ == "__main__":
    # Simple test when run directly
    print("Testing Audit Trail Agent...")
    agent = AuditTrailAgent()
    
    # Test audit logging
    result = agent.log_system_event(
        source_agent="test_agent",
        event_type="create",
        collection="controls",
        record_id="TEST-001",
        description="Test control created for audit trail testing",
        after_data={"controlID": "TEST-001", "controlName": "Test Control"},
        severity="info"
    )
    
    print("Test result:", result["success"])
    if result["success"]:
        print(f"Audit ID: {result['audit_id']}")