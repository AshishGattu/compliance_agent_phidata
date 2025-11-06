#!/usr/bin/env python3
"""
ServiceNow Integration Agent - Task 7
Handles ServiceNow ticket management, access requests, and approval workflows
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum

from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit
from phi.memory import AgentMemory
from phi.storage.agent.json import JsonFileAgentStorage

from pymongo import MongoClient
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

class TicketStatus(Enum):
    """ServiceNow ticket status options"""
    NEW = "new"
    IN_PROGRESS = "in_progress"
    PENDING = "pending"
    RESOLVED = "resolved"
    CLOSED = "closed"
    CANCELLED = "cancelled"

class TicketPriority(Enum):
    """ServiceNow ticket priority levels"""
    CRITICAL = "1 - Critical"
    HIGH = "2 - High"
    MODERATE = "3 - Moderate"
    LOW = "4 - Low"
    PLANNING = "5 - Planning"

class ApprovalStatus(Enum):
    """Approval workflow status"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    requires_response: bool = True

class ServiceNowToolkit(Toolkit):
    """Toolkit for ServiceNow operations and ticket management"""
    
    def __init__(self):
        super().__init__(name="servicenow_operations")
        
        # MongoDB connection (using ServiceNow collection to simulate ServiceNow data)
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.servicenow_collection = os.getenv("MONGODB_SERVICENOW_COLLECTION", "ServiceNow")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            print(f"ServiceNow Integration Agent connected to MongoDB: {self.database_name}")
        except Exception as e:
            print(f"MongoDB connection error: {e}")
    
    def get_tickets_by_status(
        self, 
        status: Optional[str] = None,
        priority: Optional[str] = None,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Retrieve ServiceNow tickets by status and priority
        """
        try:
            query_filter = {}
            
            if status:
                query_filter["status"] = status
            if priority:
                query_filter["priority"] = priority
            
            # Query ServiceNow collection
            tickets = list(self.db[self.servicenow_collection].find(query_filter).limit(limit))
            
            # Convert ObjectIds to strings
            for ticket in tickets:
                if "_id" in ticket:
                    ticket["_id"] = str(ticket["_id"])
            
            # Calculate summary statistics
            summary = {
                "total_tickets": len(tickets),
                "status_breakdown": {},
                "priority_breakdown": {},
                "avg_resolution_time": None
            }
            
            for ticket in tickets:
                ticket_status = ticket.get("status", "unknown")
                ticket_priority = ticket.get("priority", "unknown")
                
                # Status breakdown
                summary["status_breakdown"][ticket_status] = summary["status_breakdown"].get(ticket_status, 0) + 1
                
                # Priority breakdown
                summary["priority_breakdown"][ticket_priority] = summary["priority_breakdown"].get(ticket_priority, 0) + 1
            
            return {
                "success": True,
                "tickets": tickets,
                "summary": summary,
                "message": f"Retrieved {len(tickets)} ServiceNow tickets"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error retrieving ServiceNow tickets"
            }
    
    def create_compliance_ticket(
        self,
        title: str,
        description: str,
        control_id: Optional[str] = None,
        priority: str = TicketPriority.MODERATE.value,
        assigned_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new compliance-related ServiceNow ticket
        """
        try:
            # Generate ticket number
            ticket_count = self.db[self.servicenow_collection].count_documents({}) + 1
            ticket_number = f"COMP{ticket_count:06d}"
            
            # Create new ticket document
            new_ticket = {
                "ticket_number": ticket_number,
                "title": title,
                "description": description,
                "control_id": control_id,
                "status": TicketStatus.NEW.value,
                "priority": priority,
                "assigned_to": assigned_to or "Compliance Team",
                "created_by": "Gap Analysis Agent",
                "created_date": datetime.now(),
                "updated_date": datetime.now(),
                "category": "Compliance",
                "subcategory": "Control Enhancement",
                "resolution_notes": "",
                "estimated_effort": "TBD"
            }
            
            # Insert the ticket
            result = self.db[self.servicenow_collection].insert_one(new_ticket)
            
            if result.inserted_id:
                new_ticket["_id"] = str(result.inserted_id)
                return {
                    "success": True,
                    "ticket": new_ticket,
                    "ticket_number": ticket_number,
                    "message": f"Created compliance ticket {ticket_number}"
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to create ServiceNow ticket"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error creating ServiceNow ticket"
            }
    
    def update_ticket_status(
        self,
        ticket_number: str,
        new_status: str,
        resolution_notes: Optional[str] = None,
        assigned_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update ServiceNow ticket status and details
        """
        try:
            # Build update document
            update_doc = {
                "status": new_status,
                "updated_date": datetime.now()
            }
            
            if resolution_notes:
                update_doc["resolution_notes"] = resolution_notes
            
            if assigned_to:
                update_doc["assigned_to"] = assigned_to
            
            # Update the ticket
            result = self.db[self.servicenow_collection].update_one(
                {"ticket_number": ticket_number},
                {"$set": update_doc}
            )
            
            if result.modified_count > 0:
                # Get updated ticket
                updated_ticket = self.db[self.servicenow_collection].find_one({"ticket_number": ticket_number})
                if updated_ticket:
                    updated_ticket["_id"] = str(updated_ticket["_id"])
                
                return {
                    "success": True,
                    "ticket": updated_ticket,
                    "message": f"Updated ticket {ticket_number} to status {new_status}"
                }
            else:
                return {
                    "success": False,
                    "message": f"Ticket {ticket_number} not found or no changes made"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error updating ticket {ticket_number}"
            }
    
    def process_access_request(
        self,
        user_name: str,
        requested_access: str,
        business_justification: str,
        control_id: Optional[str] = None,
        urgency: str = "normal"
    ) -> Dict[str, Any]:
        """
        Process user access request and create approval workflow
        """
        try:
            # Generate request ID
            request_count = self.db[self.servicenow_collection].count_documents({"category": "Access Request"}) + 1
            request_id = f"AR{request_count:06d}"
            
            # Determine approval requirements based on access type
            approval_required = self._determine_approval_requirements(requested_access, urgency)
            
            # Create access request ticket
            access_request = {
                "ticket_number": request_id,
                "title": f"Access Request - {requested_access}",
                "description": f"User {user_name} requesting {requested_access}. Justification: {business_justification}",
                "category": "Access Request",
                "subcategory": "User Access",
                "user_name": user_name,
                "requested_access": requested_access,
                "business_justification": business_justification,
                "control_id": control_id,
                "urgency": urgency,
                "status": TicketStatus.NEW.value,
                "approval_status": ApprovalStatus.PENDING.value,
                "approvers_required": approval_required["approvers"],
                "approval_deadline": datetime.now() + timedelta(days=approval_required["deadline_days"]),
                "created_date": datetime.now(),
                "updated_date": datetime.now(),
                "created_by": "Access Management System"
            }
            
            # Insert the request
            result = self.db[self.servicenow_collection].insert_one(access_request)
            
            if result.inserted_id:
                access_request["_id"] = str(result.inserted_id)
                
                # Create approval workflow
                workflow = self._create_approval_workflow(access_request)
                
                return {
                    "success": True,
                    "access_request": access_request,
                    "request_id": request_id,
                    "workflow": workflow,
                    "message": f"Created access request {request_id} with approval workflow"
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to create access request"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error processing access request"
            }
    
    def _determine_approval_requirements(self, access_type: str, urgency: str) -> Dict[str, Any]:
        """
        Determine approval requirements based on access type and urgency
        """
        access_lower = access_type.lower()
        
        # High-risk access types
        if any(keyword in access_lower for keyword in ["admin", "root", "privileged", "production", "financial"]):
            return {
                "approvers": ["Security Manager", "Department Head"],
                "deadline_days": 3 if urgency == "urgent" else 5
            }
        
        # Medium-risk access types
        elif any(keyword in access_lower for keyword in ["database", "system", "application"]):
            return {
                "approvers": ["Security Team"],
                "deadline_days": 2 if urgency == "urgent" else 3
            }
        
        # Low-risk access types
        else:
            return {
                "approvers": ["Direct Manager"],
                "deadline_days": 1 if urgency == "urgent" else 2
            }
    
    def _create_approval_workflow(self, access_request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create approval workflow for access request
        """
        workflow_steps = []
        
        for i, approver in enumerate(access_request["approvers_required"], 1):
            workflow_steps.append({
                "step": i,
                "approver": approver,
                "status": ApprovalStatus.PENDING.value,
                "due_date": access_request["approval_deadline"],
                "approval_date": None,
                "comments": ""
            })
        
        return {
            "workflow_id": f"WF_{access_request['ticket_number']}",
            "steps": workflow_steps,
            "current_step": 1,
            "overall_status": ApprovalStatus.PENDING.value
        }
    
    def approve_access_request(
        self,
        request_id: str,
        approver: str,
        approved: bool,
        comments: str = ""
    ) -> Dict[str, Any]:
        """
        Process approval for access request
        """
        try:
            # Get the access request
            request = self.db[self.servicenow_collection].find_one({"ticket_number": request_id})
            
            if not request:
                return {
                    "success": False,
                    "message": f"Access request {request_id} not found"
                }
            
            # Update approval status
            approval_status = ApprovalStatus.APPROVED.value if approved else ApprovalStatus.REJECTED.value
            
            update_doc = {
                "approval_status": approval_status,
                "approval_date": datetime.now(),
                "approval_comments": comments,
                "approved_by": approver,
                "updated_date": datetime.now()
            }
            
            # If approved, update status to in progress for implementation
            if approved:
                update_doc["status"] = TicketStatus.IN_PROGRESS.value
            else:
                update_doc["status"] = TicketStatus.CLOSED.value
            
            # Apply update
            result = self.db[self.servicenow_collection].update_one(
                {"ticket_number": request_id},
                {"$set": update_doc}
            )
            
            if result.modified_count > 0:
                return {
                    "success": True,
                    "message": f"Access request {request_id} {'approved' if approved else 'rejected'} by {approver}",
                    "approval_status": approval_status,
                    "next_steps": "Implementation team notified" if approved else "User notified of rejection"
                }
            else:
                return {
                    "success": False,
                    "message": f"Failed to update access request {request_id}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error processing approval for request {request_id}"
            }
    
    def get_pending_approvals(self, approver: Optional[str] = None) -> Dict[str, Any]:
        """
        Get all pending approval requests
        """
        try:
            query_filter = {
                "category": "Access Request",
                "approval_status": ApprovalStatus.PENDING.value
            }
            
            if approver:
                query_filter["approvers_required"] = {"$in": [approver]}
            
            pending_requests = list(self.db[self.servicenow_collection].find(query_filter))
            
            # Convert ObjectIds to strings
            for request in pending_requests:
                if "_id" in request:
                    request["_id"] = str(request["_id"])
            
            # Calculate urgency statistics
            urgent_count = len([r for r in pending_requests if r.get("urgency") == "urgent"])
            overdue_count = len([
                r for r in pending_requests 
                if r.get("approval_deadline") and r["approval_deadline"] < datetime.now()
            ])
            
            return {
                "success": True,
                "pending_requests": pending_requests,
                "total_pending": len(pending_requests),
                "urgent_requests": urgent_count,
                "overdue_requests": overdue_count,
                "message": f"Found {len(pending_requests)} pending approval requests"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error retrieving pending approvals"
            }
    
    def query_ticket_information(
        self,
        ticket_id: Optional[str] = None,
        user_id: Optional[str] = None,
        resource: Optional[str] = None,
        status: Optional[str] = None,
        approval_manager: Optional[str] = None,
        action: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Query specific ticket information with flexible filters
        """
        try:
            query_filter = {}
            
            if ticket_id:
                query_filter["TicketId"] = ticket_id
            if user_id:
                query_filter["UserId"] = user_id
            if resource:
                query_filter["Resource"] = {"$regex": resource, "$options": "i"}
            if status:
                query_filter["Status"] = status
            if approval_manager:
                query_filter["ApprovalManager"] = approval_manager
            if action:
                query_filter["Action"] = {"$regex": action, "$options": "i"}
            
            tickets = list(self.db[self.servicenow_collection].find(query_filter))
            
            # Convert ObjectIds and format data
            for ticket in tickets:
                if "_id" in ticket:
                    ticket["_id"] = str(ticket["_id"])
            
            # Generate insights
            insights = {
                "total_matches": len(tickets),
                "resources_accessed": list(set([t.get("Resource") for t in tickets if t.get("Resource")])),
                "approval_managers": list(set([t.get("ApprovalManager") for t in tickets if t.get("ApprovalManager")])),
                "actions_requested": list(set([t.get("Action") for t in tickets if t.get("Action")])),
                "users_involved": list(set([t.get("UserId") for t in tickets if t.get("UserId")]))
            }
            
            return {
                "success": True,
                "tickets": tickets,
                "insights": insights,
                "query_criteria": query_filter,
                "message": f"Found {len(tickets)} tickets matching criteria"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error querying ticket information"
            }
    
    def analyze_access_patterns(self, days_back: int = 30) -> Dict[str, Any]:
        """
        Analyze access request patterns and trends
        """
        try:
            # For this example, we'll analyze all tickets since we don't have date filtering
            all_tickets = list(self.db[self.servicenow_collection].find({}))
            
            analysis = {
                "total_requests": len(all_tickets),
                "resource_popularity": {},
                "user_activity": {},
                "manager_workload": {},
                "action_breakdown": {},
                "approval_rate": 0,
                "common_patterns": []
            }
            
            approved_count = 0
            
            for ticket in all_tickets:
                resource = ticket.get("Resource")
                user_id = ticket.get("UserId") 
                manager = ticket.get("ApprovalManager")
                action = ticket.get("Action")
                status = ticket.get("Status")
                
                # Resource popularity
                if resource:
                    analysis["resource_popularity"][resource] = analysis["resource_popularity"].get(resource, 0) + 1
                
                # User activity
                if user_id:
                    analysis["user_activity"][user_id] = analysis["user_activity"].get(user_id, 0) + 1
                
                # Manager workload
                if manager:
                    analysis["manager_workload"][manager] = analysis["manager_workload"].get(manager, 0) + 1
                
                # Action breakdown
                if action:
                    analysis["action_breakdown"][action] = analysis["action_breakdown"].get(action, 0) + 1
                
                # Approval rate
                if status and status.lower() == "approved":
                    approved_count += 1
            
            # Calculate approval rate
            if len(all_tickets) > 0:
                analysis["approval_rate"] = round((approved_count / len(all_tickets)) * 100, 1)
            
            # Identify patterns
            patterns = []
            
            # Most requested resource
            if analysis["resource_popularity"]:
                top_resource = max(analysis["resource_popularity"].items(), key=lambda x: x[1])
                patterns.append(f"Most requested resource: {top_resource[0]} ({top_resource[1]} requests)")
            
            # Most active user
            if analysis["user_activity"]:
                top_user = max(analysis["user_activity"].items(), key=lambda x: x[1])
                patterns.append(f"Most active user: {top_user[0]} ({top_user[1]} requests)")
            
            # Busiest manager
            if analysis["manager_workload"]:
                busiest_manager = max(analysis["manager_workload"].items(), key=lambda x: x[1])
                patterns.append(f"Busiest approval manager: {busiest_manager[0]} ({busiest_manager[1]} approvals)")
            
            analysis["common_patterns"] = patterns
            
            return {
                "success": True,
                "analysis": analysis,
                "message": f"Analyzed {len(all_tickets)} access requests"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error analyzing access patterns"
            }
    
    def get_user_access_history(self, user_id: str) -> Dict[str, Any]:
        """
        Get complete access history for a specific user
        """
        try:
            user_tickets = list(self.db[self.servicenow_collection].find({"UserId": user_id}))
            
            if not user_tickets:
                return {
                    "success": False,
                    "message": f"No access requests found for user {user_id}"
                }
            
            # Convert ObjectIds
            for ticket in user_tickets:
                if "_id" in ticket:
                    ticket["_id"] = str(ticket["_id"])
            
            # Analyze user's access pattern
            user_analysis = {
                "user_id": user_id,
                "total_requests": len(user_tickets),
                "resources_accessed": [],
                "actions_performed": [],
                "approval_managers": [],
                "approval_rate": 0,
                "recent_activity": []
            }
            
            approved_count = 0
            
            for ticket in user_tickets:
                if ticket.get("Resource"):
                    user_analysis["resources_accessed"].append({
                        "resource": ticket["Resource"],
                        "action": ticket.get("Action"),
                        "status": ticket.get("Status"),
                        "ticket_id": ticket.get("TicketId"),
                        "approval_date": ticket.get("ApprovalDate"),
                        "expiry_date": ticket.get("ExpiryDate")
                    })
                
                if ticket.get("Action"):
                    user_analysis["actions_performed"].append(ticket["Action"])
                
                if ticket.get("ApprovalManager"):
                    user_analysis["approval_managers"].append(ticket["ApprovalManager"])
                
                if ticket.get("Status") and ticket["Status"].lower() == "approved":
                    approved_count += 1
            
            # Calculate approval rate
            user_analysis["approval_rate"] = round((approved_count / len(user_tickets)) * 100, 1)
            
            # Remove duplicates and get unique values
            user_analysis["actions_performed"] = list(set(user_analysis["actions_performed"]))
            user_analysis["approval_managers"] = list(set(user_analysis["approval_managers"]))
            
            return {
                "success": True,
                "user_history": user_analysis,
                "tickets": user_tickets,
                "message": f"Found {len(user_tickets)} access requests for user {user_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error retrieving access history for user {user_id}"
            }
    
    def get_manager_approvals(self, manager_name: str) -> Dict[str, Any]:
        """
        Get all approvals handled by a specific manager
        """
        try:
            manager_tickets = list(self.db[self.servicenow_collection].find({"ApprovalManager": manager_name}))
            
            if not manager_tickets:
                return {
                    "success": False,
                    "message": f"No approvals found for manager {manager_name}"
                }
            
            # Convert ObjectIds
            for ticket in manager_tickets:
                if "_id" in ticket:
                    ticket["_id"] = str(ticket["_id"])
            
            # Analyze manager's approval pattern
            manager_analysis = {
                "manager_name": manager_name,
                "total_approvals": len(manager_tickets),
                "approved_count": 0,
                "rejected_count": 0,
                "pending_count": 0,
                "resources_managed": [],
                "users_served": [],
                "workload_by_resource": {}
            }
            
            for ticket in manager_tickets:
                status = ticket.get("Status", "").lower()
                
                if status == "approved":
                    manager_analysis["approved_count"] += 1
                elif status == "rejected":
                    manager_analysis["rejected_count"] += 1
                elif status in ["pending", "new"]:
                    manager_analysis["pending_count"] += 1
                
                resource = ticket.get("Resource")
                if resource:
                    manager_analysis["resources_managed"].append(resource)
                    manager_analysis["workload_by_resource"][resource] = manager_analysis["workload_by_resource"].get(resource, 0) + 1
                
                user_id = ticket.get("UserId")
                if user_id:
                    manager_analysis["users_served"].append(user_id)
            
            # Remove duplicates
            manager_analysis["resources_managed"] = list(set(manager_analysis["resources_managed"]))
            manager_analysis["users_served"] = list(set(manager_analysis["users_served"]))
            
            return {
                "success": True,
                "manager_analysis": manager_analysis,
                "tickets": manager_tickets,
                "message": f"Found {len(manager_tickets)} approvals for manager {manager_name}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error retrieving approvals for manager {manager_name}"
            }
        """
        Generate ServiceNow analytics and metrics
        """
        try:
            # Get all tickets
            all_tickets = list(self.db[self.servicenow_collection].find({}))
            
            analytics = {
                "total_tickets": len(all_tickets),
                "status_distribution": {},
                "priority_distribution": {},
                "category_distribution": {},
                "avg_resolution_time_days": 0,
                "compliance_tickets": 0,
                "access_requests": 0,
                "overdue_tickets": 0,
                "tickets_created_this_month": 0
            }
            
            current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            
            for ticket in all_tickets:
                # Status distribution
                status = ticket.get("status", "unknown")
                analytics["status_distribution"][status] = analytics["status_distribution"].get(status, 0) + 1
                
                # Priority distribution
                priority = ticket.get("priority", "unknown")
                analytics["priority_distribution"][priority] = analytics["priority_distribution"].get(priority, 0) + 1
                
                # Category distribution
                category = ticket.get("category", "unknown")
                analytics["category_distribution"][category] = analytics["category_distribution"].get(category, 0) + 1
                
                # Count specific types
                if category == "Compliance":
                    analytics["compliance_tickets"] += 1
                elif category == "Access Request":
                    analytics["access_requests"] += 1
                
                # Check for overdue tickets
                if (ticket.get("approval_deadline") and 
                    ticket["approval_deadline"] < datetime.now() and 
                    ticket.get("status") not in ["resolved", "closed"]):
                    analytics["overdue_tickets"] += 1
                
                # Monthly tickets
                if (ticket.get("created_date") and 
                    ticket["created_date"] >= current_month):
                    analytics["tickets_created_this_month"] += 1
            
            return {
                "success": True,
                "analytics": analytics,
                "message": "ServiceNow analytics generated successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error generating ServiceNow analytics"
            }

class ServiceNowIntegrationAgent:
    """
    ServiceNow Integration Agent for ticket management and approval workflows
    """
    
    def __init__(self, agent_id: str = "servicenow_integration_agent"):
        self.agent_id = agent_id
        self.toolkit = ServiceNowToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="ServiceNow Integration Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are a ServiceNow Integration Agent responsible for ticket management, 
            access request processing, and approval workflows. You excel at creating compliance 
            tickets, managing user access requests, and coordinating approval processes.""",
            
            instructions=[
                "Use the available tools to manage ServiceNow tickets and workflows",
                "Create compliance tickets for gap remediation and control improvements",
                "Process user access requests with appropriate approval workflows",
                "Monitor ticket status and approval processes",
                "Generate analytics and reports on ServiceNow activities",
                "Ensure proper compliance and audit trail for all operations",
                "Format responses with clear status updates and next steps"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"ServiceNow Integration Agent '{agent_id}' initialized successfully")
    
    def manage_servicenow_request(self, operation: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for ServiceNow operations
        """
        
        operations = {
            "get_tickets": "retrieve ServiceNow tickets by status/priority",
            "create_ticket": "create new compliance or access request ticket",
            "update_ticket": "update ticket status and details",
            "process_access": "process user access request with approval workflow",
            "approve_request": "approve or reject access request",
            "get_approvals": "get pending approval requests",
            "analytics": "generate ServiceNow analytics and metrics"
        }
        
        prompt = f"""
        **SERVICENOW INTEGRATION REQUEST**
        
        **Operation**: {operation} - {operations.get(operation, 'ServiceNow operation')}
        **Parameters**: {kwargs}
        
        Based on the operation, use the appropriate tool:
        
        - **get_tickets**: Use get_tickets_by_status to retrieve tickets
        - **create_ticket**: Use create_compliance_ticket to create new tickets
        - **update_ticket**: Use update_ticket_status to modify ticket details
        - **process_access**: Use process_access_request to handle access requests
        - **approve_request**: Use approve_access_request to process approvals
        - **get_approvals**: Use get_pending_approvals to show pending requests
        - **analytics**: Use get_servicenow_analytics to generate reports
        
        **RESPONSE FORMAT:**
        
        ## Operation Summary
        [Brief description of the operation performed]
        
        ## Results
        [Detailed results from the ServiceNow operation]
        
        ## Status and Next Steps
        [Current status and recommended follow-up actions]
        
        Execute the ServiceNow operation and provide comprehensive results.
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
        Handle Agent-to-Agent messages for ServiceNow integration
        """
        
        try:
            if message.message_type == "create_compliance_ticket":
                payload = message.payload
                return self.manage_servicenow_request(
                    operation="create_ticket",
                    title=payload.get("title"),
                    description=payload.get("description"),
                    control_id=payload.get("control_id"),
                    priority=payload.get("priority", TicketPriority.MODERATE.value)
                )
            
            elif message.message_type == "access_request":
                payload = message.payload
                return self.manage_servicenow_request(
                    operation="process_access",
                    user_name=payload.get("user_name"),
                    requested_access=payload.get("requested_access"),
                    business_justification=payload.get("business_justification"),
                    urgency=payload.get("urgency", "normal")
                )
            
            elif message.message_type == "ticket_status_update":
                payload = message.payload
                return self.manage_servicenow_request(
                    operation="update_ticket",
                    ticket_number=payload.get("ticket_number"),
                    new_status=payload.get("status"),
                    resolution_notes=payload.get("resolution_notes")
                )
            
            elif message.message_type == "get_servicenow_metrics":
                return self.manage_servicenow_request(operation="analytics")
            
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

if __name__ == "__main__":
    # Simple test when run directly
    print("Testing ServiceNow Integration Agent...")
    agent = ServiceNowIntegrationAgent()
    
    result = agent.manage_servicenow_request("get_tickets", limit=5)
    print("Test result:", result["success"])