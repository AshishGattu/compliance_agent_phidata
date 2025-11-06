#!/usr/bin/env python3
"""
MongoDB Field Standardization Script
Fixes field name inconsistencies across collections
"""

import os
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class FieldStandardizer:
    """Standardizes field names across MongoDB collections"""
    
    def __init__(self):
        self.mongo_url = os.getenv("MONGODB_URL")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        
        # Initialize MongoDB client
        self.client = MongoClient(self.mongo_url)
        self.db = self.client[self.database_name]
        
        print(f"Connected to MongoDB: {self.database_name}")
    
    def standardize_controls_collection(self):
        """Standardize controls collection field names"""
        print("\n1. Standardizing controls collection...")
        
        controls = self.db.controls
        
        # Get all documents to check current field names
        sample_doc = controls.find_one()
        if not sample_doc:
            print("No documents found in controls collection")
            return
        
        print(f"Current fields: {list(sample_doc.keys())}")
        
        # Standardization mapping
        field_mapping = {
            # Keep controlID as primary (your MongoDB standard)
            # Add control_id as alias for agent compatibility
            "departmentID": "department_id"  # Optional: standardize to snake_case
        }
        
        # Update all documents to add standardized fields
        count = 0
        for doc in controls.find():
            updates = {}
            
            # Add control_id field that mirrors controlID
            if "controlID" in doc and "control_id" not in doc:
                updates["control_id"] = doc["controlID"]
            
            # Add department_id field
            if "departmentID" in doc and "department_id" not in doc:
                updates["department_id"] = doc["departmentID"]
            
            # Ensure consistent date formatting
            if "createdAt" in doc and isinstance(doc["createdAt"], str):
                try:
                    # Convert string dates to datetime objects
                    updates["created_at"] = datetime.fromisoformat(doc["createdAt"])
                except:
                    updates["created_at"] = datetime.now()
            
            if "updatedAt" in doc and isinstance(doc["updatedAt"], str):
                try:
                    updates["updated_at"] = datetime.fromisoformat(doc["updatedAt"])
                except:
                    updates["updated_at"] = datetime.now()
            
            if updates:
                controls.update_one({"_id": doc["_id"]}, {"$set": updates})
                count += 1
        
        print(f"✓ Updated {count} documents in controls collection")
    
    def standardize_servicenow_collection(self):
        """Standardize ServiceNow collection field names"""
        print("\n2. Standardizing ServiceNow collection...")
        
        servicenow = self.db.ServiceNow
        
        # Check current structure
        sample_doc = servicenow.find_one()
        if not sample_doc:
            print("No documents found in ServiceNow collection")
            return
        
        print(f"Current fields: {list(sample_doc.keys())}")
        
        count = 0
        for doc in servicenow.find():
            updates = {}
            
            # Standardize field names for agent compatibility
            field_mappings = {
                "TicketId": "ticket_id",
                "UserId": "user_id", 
                "ApprovalManager": "approval_manager",
                "ApprovalDate": "approval_date",
                "ExpiryDate": "expiry_date",
                "Resource": "resource",
                "Action": "action",
                "Status": "status"
            }
            
            for old_field, new_field in field_mappings.items():
                if old_field in doc and new_field not in doc:
                    updates[new_field] = doc[old_field]
            
            # Ensure proper date formatting
            date_fields = ["ApprovalDate", "ExpiryDate"]
            for field in date_fields:
                if field in doc and isinstance(doc[field], str):
                    try:
                        # Parse the date format from your data: 2025-04-14T00:00:00.000+00:00
                        date_obj = datetime.fromisoformat(doc[field].replace('+00:00', ''))
                        updates[field.lower().replace('date', '_date')] = date_obj
                    except:
                        updates[field.lower().replace('date', '_date')] = datetime.now()
            
            if updates:
                servicenow.update_one({"_id": doc["_id"]}, {"$set": updates})
                count += 1
        
        print(f"✓ Updated {count} documents in ServiceNow collection")
    
    def standardize_real_controls_collection(self):
        """Standardize real_controls collection"""
        print("\n3. Standardizing real_controls collection...")
        
        real_controls = self.db.real_controls
        
        count = 0
        for doc in real_controls.find():
            updates = {}
            
            # Add control_id field if missing
            if "controlID" in doc and "control_id" not in doc:
                updates["control_id"] = doc["controlID"]
            
            # Standardize other fields
            if "departmentID" in doc and "department_id" not in doc:
                updates["department_id"] = doc["departmentID"]
            
            if updates:
                real_controls.update_one({"_id": doc["_id"]}, {"$set": updates})
                count += 1
        
        print(f"✓ Updated {count} documents in real_controls collection")
    
    def add_missing_indexes(self):
        """Add indexes for standardized fields"""
        print("\n4. Adding indexes for standardized fields...")
        
        # Controls collection indexes
        controls = self.db.controls
        try:
            controls.create_index("control_id")
            controls.create_index("department_id") 
            print("✓ Added indexes to controls collection")
        except Exception as e:
            print(f"Index creation warning: {e}")
        
        # ServiceNow collection indexes
        servicenow = self.db.ServiceNow
        try:
            servicenow.create_index("ticket_id")
            servicenow.create_index("user_id")
            servicenow.create_index("approval_manager")
            print("✓ Added indexes to ServiceNow collection")
        except Exception as e:
            print(f"Index creation warning: {e}")
    
    def verify_standardization(self):
        """Verify that standardization was successful"""
        print("\n5. Verifying standardization...")
        
        # Check controls
        controls_sample = self.db.controls.find_one()
        if controls_sample:
            has_control_id = "control_id" in controls_sample
            has_controlID = "controlID" in controls_sample
            print(f"Controls - Has control_id: {has_control_id}, Has controlID: {has_controlID}")
        
        # Check ServiceNow
        sn_sample = self.db.ServiceNow.find_one()
        if sn_sample:
            has_ticket_id = "ticket_id" in sn_sample
            has_TicketId = "TicketId" in sn_sample
            print(f"ServiceNow - Has ticket_id: {has_ticket_id}, Has TicketId: {has_TicketId}")
        
        print("✓ Verification complete")
    
    def run_full_standardization(self):
        """Run complete standardization process"""
        print("=" * 60)
        print("MongoDB Field Standardization")
        print("=" * 60)
        
        try:
            self.standardize_controls_collection()
            self.standardize_servicenow_collection()
            self.standardize_real_controls_collection()
            self.add_missing_indexes()
            self.verify_standardization()
            
            print("\n" + "=" * 60)
            print("✓ STANDARDIZATION COMPLETE")
            print("=" * 60)
            
        except Exception as e:
            print(f"Standardization failed: {e}")
            raise

def main():
    """Run the standardization script"""
    standardizer = FieldStandardizer()
    standardizer.run_full_standardization()

if __name__ == "__main__":
    main()