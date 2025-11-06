#!/usr/bin/env python3
"""
Gap Analysis Agent - Task 6
Performs bulk gap analysis, risk assessment, and remediation roadmaps
"""

import os
from typing import Dict, List, Optional, Any, Tuple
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

class RiskLevel(Enum):
    """Risk assessment levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"

class ComplianceMaturity(Enum):
    """Compliance maturity levels"""
    INITIAL = "initial"
    DEVELOPING = "developing"
    DEFINED = "defined"
    MANAGED = "managed"
    OPTIMIZED = "optimized"

class A2AMessage(BaseModel):
    """Agent-to-Agent Communication Message"""
    message_id: str
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.now)
    requires_response: bool = True

class GapAnalysisToolkit(Toolkit):
    """Toolkit for gap analysis, risk assessment, and remediation planning"""
    
    def __init__(self):
        super().__init__(name="gap_analysis")
        
        # MongoDB connection
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        self.real_controls_collection = os.getenv("MONGODB_REAL_CONTROLS_COLLECTION", "real_controls")
        self.compliance_records_collection = "compliancerecords"
        
        # Initialize MongoDB client
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            print(f"Gap Analysis Agent connected to MongoDB: {self.database_name}")
        except Exception as e:
            print(f"MongoDB connection error: {e}")
    
    def perform_bulk_gap_analysis(
        self, 
        department: Optional[str] = None,
        framework: Optional[str] = None,
        limit: int = 50
    ) -> Dict[str, Any]:
        """
        Perform comprehensive gap analysis across multiple controls
        """
        try:
            # Build query filter
            query_filter = {}
            if department:
                query_filter["departmentID"] = department
            if framework:
                query_filter["framework"] = framework
            
            # Get controls for analysis
            controls = list(self.db[self.controls_collection].find(query_filter).limit(limit))
            
            gaps_analysis = {
                "total_controls_analyzed": len(controls),
                "critical_gaps": [],
                "high_priority_gaps": [],
                "medium_priority_gaps": [],
                "low_priority_gaps": [],
                "controls_without_gaps": [],
                "department_summary": {},
                "framework_summary": {},
                "overall_risk_score": 0,
                "maturity_assessment": {}
            }
            
            for control in controls:
                control_id = control.get("controlID")
                department_id = control.get("departmentID", "Unknown")
                control_gaps = self._analyze_single_control_gaps(control)
                
                # Categorize gaps by priority
                if control_gaps["risk_level"] == RiskLevel.CRITICAL.value:
                    gaps_analysis["critical_gaps"].append({
                        "control_id": control_id,
                        "gaps": control_gaps["gaps"],
                        "risk_score": control_gaps["risk_score"],
                        "department": department_id
                    })
                elif control_gaps["risk_level"] == RiskLevel.HIGH.value:
                    gaps_analysis["high_priority_gaps"].append({
                        "control_id": control_id,
                        "gaps": control_gaps["gaps"],
                        "risk_score": control_gaps["risk_score"],
                        "department": department_id
                    })
                elif control_gaps["risk_level"] == RiskLevel.MEDIUM.value:
                    gaps_analysis["medium_priority_gaps"].append({
                        "control_id": control_id,
                        "gaps": control_gaps["gaps"],
                        "risk_score": control_gaps["risk_score"],
                        "department": department_id
                    })
                elif control_gaps["risk_level"] == RiskLevel.LOW.value:
                    gaps_analysis["low_priority_gaps"].append({
                        "control_id": control_id,
                        "gaps": control_gaps["gaps"],
                        "risk_score": control_gaps["risk_score"],
                        "department": department_id
                    })
                else:
                    gaps_analysis["controls_without_gaps"].append(control_id)
                
                # Update department summary
                if department_id not in gaps_analysis["department_summary"]:
                    gaps_analysis["department_summary"][department_id] = {
                        "total_controls": 0,
                        "controls_with_gaps": 0,
                        "average_risk_score": 0,
                        "risk_scores": []
                    }
                
                dept_summary = gaps_analysis["department_summary"][department_id]
                dept_summary["total_controls"] += 1
                if control_gaps["gaps"]:
                    dept_summary["controls_with_gaps"] += 1
                dept_summary["risk_scores"].append(control_gaps["risk_score"])
            
            # Calculate department averages
            for dept_id, summary in gaps_analysis["department_summary"].items():
                if summary["risk_scores"]:
                    summary["average_risk_score"] = round(
                        sum(summary["risk_scores"]) / len(summary["risk_scores"]), 2
                    )
            
            # Calculate overall risk score
            all_risk_scores = [
                gap["risk_score"] 
                for gap_list in [gaps_analysis["critical_gaps"], gaps_analysis["high_priority_gaps"], 
                               gaps_analysis["medium_priority_gaps"], gaps_analysis["low_priority_gaps"]]
                for gap in gap_list
            ]
            
            if all_risk_scores:
                gaps_analysis["overall_risk_score"] = round(
                    sum(all_risk_scores) / len(all_risk_scores), 2
                )
            
            # Assess compliance maturity
            gaps_analysis["maturity_assessment"] = self._assess_compliance_maturity(gaps_analysis)
            
            return {
                "success": True,
                "analysis": gaps_analysis,
                "message": f"Completed gap analysis for {len(controls)} controls"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error performing bulk gap analysis"
            }
    
    def _analyze_single_control_gaps(self, control: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze gaps for a single control
        """
        gaps = []
        risk_score = 0
        
        control_statement = control.get("controlStatement", "")
        control_name = control.get("controlName", "")
        
        # Check for common gap indicators
        gap_indicators = {
            "missing_frequency": {
                "keywords": ["regular", "periodic", "annual", "monthly", "quarterly"],
                "weight": 2,
                "gap_text": "Control frequency not specified"
            },
            "missing_responsibility": {
                "keywords": ["responsible", "owner", "accountable", "assigned"],
                "weight": 3,
                "gap_text": "Control responsibility not clearly defined"
            },
            "missing_monitoring": {
                "keywords": ["monitor", "track", "log", "audit", "review"],
                "weight": 2,
                "gap_text": "Monitoring and tracking mechanisms not specified"
            },
            "missing_evidence": {
                "keywords": ["document", "record", "evidence", "proof"],
                "weight": 2,
                "gap_text": "Evidence collection requirements not defined"
            },
            "vague_requirements": {
                "keywords": ["appropriate", "sufficient", "adequate", "reasonable"],
                "weight": 1,
                "gap_text": "Control requirements are vague and need more specificity"
            }
        }
        
        text_to_analyze = (control_statement + " " + control_name).lower()
        
        for gap_type, config in gap_indicators.items():
            if not any(keyword in text_to_analyze for keyword in config["keywords"]):
                gaps.append(config["gap_text"])
                risk_score += config["weight"]
        
        # Additional gap checks
        if len(control_statement) < 50:
            gaps.append("Control statement is too brief and lacks detail")
            risk_score += 2
        
        if not control.get("updatedAt"):
            gaps.append("Control has no recent update timestamp")
            risk_score += 1
        
        # Check for policy enhancements
        if not control.get("policyReferences"):
            gaps.append("No policy references linked to this control")
            risk_score += 2
        
        if not control.get("complianceRequirements"):
            gaps.append("Specific compliance requirements not documented")
            risk_score += 2
        
        # Determine risk level
        if risk_score >= 8:
            risk_level = RiskLevel.CRITICAL.value
        elif risk_score >= 6:
            risk_level = RiskLevel.HIGH.value
        elif risk_score >= 3:
            risk_level = RiskLevel.MEDIUM.value
        elif risk_score > 0:
            risk_level = RiskLevel.LOW.value
        else:
            risk_level = RiskLevel.INFORMATIONAL.value
        
        return {
            "gaps": gaps,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "gap_count": len(gaps)
        }
    
    def _assess_compliance_maturity(self, gaps_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess overall compliance maturity based on gap analysis
        """
        total_controls = gaps_analysis["total_controls_analyzed"]
        critical_count = len(gaps_analysis["critical_gaps"])
        high_count = len(gaps_analysis["high_priority_gaps"])
        medium_count = len(gaps_analysis["medium_priority_gaps"])
        
        # Calculate maturity score
        critical_weight = critical_count * 4
        high_weight = high_count * 3
        medium_weight = medium_count * 2
        
        total_weight = critical_weight + high_weight + medium_weight
        
        if total_controls > 0:
            maturity_score = max(0, 100 - (total_weight / total_controls * 10))
        else:
            maturity_score = 0
        
        # Determine maturity level
        if maturity_score >= 90:
            maturity_level = ComplianceMaturity.OPTIMIZED.value
        elif maturity_score >= 75:
            maturity_level = ComplianceMaturity.MANAGED.value
        elif maturity_score >= 60:
            maturity_level = ComplianceMaturity.DEFINED.value
        elif maturity_score >= 40:
            maturity_level = ComplianceMaturity.DEVELOPING.value
        else:
            maturity_level = ComplianceMaturity.INITIAL.value
        
        return {
            "maturity_level": maturity_level,
            "maturity_score": round(maturity_score, 1),
            "critical_gaps_ratio": round(critical_count / total_controls * 100, 1) if total_controls > 0 else 0,
            "high_gaps_ratio": round(high_count / total_controls * 100, 1) if total_controls > 0 else 0,
            "controls_with_gaps": critical_count + high_count + medium_count,
            "improvement_areas": self._identify_improvement_areas(gaps_analysis)
        }
    
    def _identify_improvement_areas(self, gaps_analysis: Dict[str, Any]) -> List[str]:
        """
        Identify key areas for improvement based on gap patterns
        """
        improvement_areas = []
        
        critical_count = len(gaps_analysis["critical_gaps"])
        high_count = len(gaps_analysis["high_priority_gaps"])
        
        if critical_count > 0:
            improvement_areas.append(f"Address {critical_count} critical gaps immediately")
        
        if high_count > 3:
            improvement_areas.append("Significant number of high-priority gaps requiring attention")
        
        # Analyze department-specific issues
        dept_issues = []
        for dept, summary in gaps_analysis["department_summary"].items():
            if summary["average_risk_score"] > 5:
                dept_issues.append(dept)
        
        if dept_issues:
            improvement_areas.append(f"Departments needing focus: {', '.join(dept_issues)}")
        
        return improvement_areas
    
    def generate_remediation_roadmap(
        self, 
        gap_analysis: Dict[str, Any],
        timeline_weeks: int = 12
    ) -> Dict[str, Any]:
        """
        Generate prioritized remediation roadmap
        """
        try:
            roadmap = {
                "timeline_weeks": timeline_weeks,
                "phases": [],
                "quick_wins": [],
                "long_term_initiatives": [],
                "resource_requirements": {},
                "success_metrics": []
            }
            
            # Phase 1: Critical gaps (Weeks 1-2)
            if gap_analysis["critical_gaps"]:
                roadmap["phases"].append({
                    "phase": 1,
                    "title": "Critical Gap Remediation",
                    "duration_weeks": 2,
                    "start_week": 1,
                    "priority": "IMMEDIATE",
                    "gaps_to_address": gap_analysis["critical_gaps"][:5],  # Top 5 critical
                    "objectives": [
                        "Eliminate critical compliance risks",
                        "Establish basic control framework",
                        "Address regulatory requirements"
                    ]
                })
            
            # Phase 2: High priority gaps (Weeks 3-6)
            if gap_analysis["high_priority_gaps"]:
                roadmap["phases"].append({
                    "phase": 2,
                    "title": "High Priority Gap Resolution",
                    "duration_weeks": 4,
                    "start_week": 3,
                    "priority": "HIGH",
                    "gaps_to_address": gap_analysis["high_priority_gaps"][:10],
                    "objectives": [
                        "Strengthen control effectiveness",
                        "Improve monitoring capabilities",
                        "Enhance documentation"
                    ]
                })
            
            # Phase 3: Medium priority gaps (Weeks 7-12)
            if gap_analysis["medium_priority_gaps"]:
                roadmap["phases"].append({
                    "phase": 3,
                    "title": "Process Optimization",
                    "duration_weeks": 6,
                    "start_week": 7,
                    "priority": "MEDIUM",
                    "gaps_to_address": gap_analysis["medium_priority_gaps"],
                    "objectives": [
                        "Optimize existing processes",
                        "Implement continuous improvement",
                        "Prepare for maturity advancement"
                    ]
                })
            
            # Identify quick wins
            for gap in gap_analysis["low_priority_gaps"]:
                if gap["risk_score"] <= 2:
                    roadmap["quick_wins"].append({
                        "control_id": gap["control_id"],
                        "effort": "LOW",
                        "impact": "MEDIUM",
                        "estimated_hours": 4
                    })
            
            # Success metrics
            roadmap["success_metrics"] = [
                f"Reduce critical gaps by 100% in {timeline_weeks} weeks",
                f"Achieve {min(85, gap_analysis['maturity_assessment']['maturity_score'] + 20)}% maturity score",
                "Establish continuous monitoring for all high-risk controls",
                "Complete documentation for all enhanced controls"
            ]
            
            return {
                "success": True,
                "roadmap": roadmap,
                "message": f"Generated {len(roadmap['phases'])}-phase remediation roadmap"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": "Error generating remediation roadmap"
            }
    
    def assess_department_risks(self, department_id: str) -> Dict[str, Any]:
        """
        Perform detailed risk assessment for a specific department
        """
        try:
            # Get department controls
            controls = list(self.db[self.controls_collection].find({"departmentID": department_id}))
            
            if not controls:
                return {
                    "success": False,
                    "message": f"No controls found for department {department_id}"
                }
            
            # Perform gap analysis for this department
            dept_analysis = self.perform_bulk_gap_analysis(department=department_id)
            
            if not dept_analysis["success"]:
                return dept_analysis
            
            # Additional department-specific analysis
            analysis = dept_analysis["analysis"]
            
            risk_assessment = {
                "department": department_id,
                "total_controls": len(controls),
                "risk_breakdown": {
                    "critical": len(analysis["critical_gaps"]),
                    "high": len(analysis["high_priority_gaps"]),
                    "medium": len(analysis["medium_priority_gaps"]),
                    "low": len(analysis["low_priority_gaps"])
                },
                "overall_risk_score": analysis["overall_risk_score"],
                "maturity_level": analysis["maturity_assessment"]["maturity_level"],
                "top_risk_controls": [],
                "recommended_actions": []
            }
            
            # Identify top risk controls
            all_gaps = (analysis["critical_gaps"] + analysis["high_priority_gaps"])[:5]
            risk_assessment["top_risk_controls"] = [
                {
                    "control_id": gap["control_id"],
                    "risk_score": gap["risk_score"],
                    "gap_count": len(gap["gaps"]),
                    "priority_actions": gap["gaps"][:3]
                }
                for gap in all_gaps
            ]
            
            # Generate recommendations
            if analysis["critical_gaps"]:
                risk_assessment["recommended_actions"].append(
                    "IMMEDIATE: Address critical gaps to prevent compliance failures"
                )
            
            if analysis["overall_risk_score"] > 6:
                risk_assessment["recommended_actions"].append(
                    "Implement comprehensive control review process"
                )
            
            if analysis["maturity_assessment"]["maturity_level"] in ["initial", "developing"]:
                risk_assessment["recommended_actions"].append(
                    "Establish formal compliance management program"
                )
            
            return {
                "success": True,
                "risk_assessment": risk_assessment,
                "message": f"Completed risk assessment for department {department_id}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "message": f"Error assessing risks for department {department_id}"
            }

class GapAnalysisAgent:
    """
    Gap Analysis Agent for compliance risk assessment and remediation planning
    """
    
    def __init__(self, agent_id: str = "gap_analysis_agent"):
        self.agent_id = agent_id
        self.toolkit = GapAnalysisToolkit()
        
        # Initialize the PhiData agent
        self.agent = Agent(
            name="Gap Analysis Agent",
            agent_id=agent_id,
            model=Groq(id="llama-3.1-8b-instant"),
            
            tools=[self.toolkit],
            
            memory=AgentMemory(),
            storage=JsonFileAgentStorage(dir_path=f"tmp/{agent_id}_sessions"),
            add_history_to_messages=True,
            num_history_responses=3,
            
            description="""You are a Gap Analysis Agent specialized in compliance risk assessment, 
            gap identification, and remediation planning. You excel at bulk analysis across 
            multiple controls, risk prioritization, and creating actionable roadmaps.""",
            
            instructions=[
                "Use the available tools to perform comprehensive gap analysis",
                "Identify and prioritize compliance gaps based on risk assessment",
                "Generate practical remediation roadmaps with clear timelines",
                "Assess compliance maturity and provide improvement recommendations",
                "Focus on actionable insights and specific next steps",
                "Provide risk-based prioritization for all recommendations",
                "Format responses with clear risk categories and priorities"
            ],
            
            markdown=True,
            show_tool_calls=True,
            debug_mode=os.getenv("AGENT_DEBUG_MODE", "False").lower() == "true"
        )
        
        print(f"Gap Analysis Agent '{agent_id}' initialized successfully")
    
    def analyze_compliance_gaps(self, analysis_type: str, **kwargs) -> Dict[str, Any]:
        """
        Main method for gap analysis operations
        """
        
        analysis_types = {
            "bulk": "comprehensive bulk gap analysis across multiple controls",
            "department": "department-specific risk assessment and gap analysis",
            "roadmap": "remediation roadmap generation based on gap priorities"
        }
        
        prompt = f"""
        **GAP ANALYSIS REQUEST**
        
        **Analysis Type**: {analysis_type} - {analysis_types.get(analysis_type, 'gap analysis')}
        **Parameters**: {kwargs}
        
        Based on the analysis type, use the appropriate tool:
        
        - **bulk**: Use perform_bulk_gap_analysis for comprehensive analysis
        - **department**: Use assess_department_risks for department-focused analysis  
        - **roadmap**: Use generate_remediation_roadmap to create action plans
        
        **RESPONSE FORMAT:**
        
        ## Analysis Summary
        [Brief overview of analysis scope and findings]
        
        ## Key Findings
        [Priority gaps and risk assessment results]
        
        ## Recommendations  
        [Specific, actionable recommendations with priorities]
        
        ## Next Steps
        [Clear next steps and timeline recommendations]
        
        Execute the analysis and provide detailed, actionable results.
        """
        
        try:
            response = self.agent.run(prompt)
            return {
                "success": True,
                "agent_response": response.content,
                "analysis_type": analysis_type,
                "parameters": kwargs
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "analysis_type": analysis_type,
                "parameters": kwargs
            }
    
    def handle_a2a_message(self, message: A2AMessage) -> Dict[str, Any]:
        """
        Handle Agent-to-Agent messages for gap analysis requests
        """
        
        try:
            if message.message_type == "bulk_gap_analysis_request":
                payload = message.payload
                return self.analyze_compliance_gaps(
                    analysis_type="bulk",
                    department=payload.get("department"),
                    framework=payload.get("framework"),
                    limit=payload.get("limit", 50)
                )
            
            elif message.message_type == "risk_assessment_request":
                payload = message.payload
                department = payload.get("department")
                
                if department:
                    return self.analyze_compliance_gaps(
                        analysis_type="department",
                        department_id=department
                    )
                else:
                    return self.analyze_compliance_gaps(analysis_type="bulk")
            
            elif message.message_type == "remediation_roadmap_request":
                payload = message.payload
                # This would typically use results from a previous gap analysis
                # For now, we'll perform analysis and generate roadmap
                bulk_result = self.toolkit.perform_bulk_gap_analysis(
                    department=payload.get("department"),
                    limit=payload.get("limit", 50)
                )
                
                if bulk_result["success"]:
                    roadmap_result = self.toolkit.generate_remediation_roadmap(
                        gap_analysis=bulk_result["analysis"],
                        timeline_weeks=payload.get("timeline_weeks", 12)
                    )
                    
                    return {
                        "success": roadmap_result["success"],
                        "agent_response": f"Generated remediation roadmap based on gap analysis",
                        "roadmap": roadmap_result.get("roadmap"),
                        "message_id": message.message_id
                    }
                else:
                    return {
                        "success": False,
                        "error": "Failed to perform gap analysis for roadmap generation",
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

if __name__ == "__main__":
    # Simple test when run directly
    print("Testing Gap Analysis Agent...")
    agent = GapAnalysisAgent()
    
    result = agent.analyze_compliance_gaps("bulk", limit=10)
    print("Test result:", result["success"])