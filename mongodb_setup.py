#!/usr/bin/env python3
"""
MongoDB setup for Control Management Agent
Creates databases and collections for compliance controls
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import CollectionInvalid
import json

from dotenv import load_dotenv

load_dotenv()

class MongoDBSetup:
    """MongoDB setup and configuration for compliance controls"""
    
    def __init__(self):
        # MongoDB connection using your Atlas cluster
        self.mongo_url = os.getenv("MONGODB_URL", "mongodb+srv://ashishgattu04:220904@cluster0.hjoszrr.mongodb.net/")
        self.database_name = os.getenv("MONGODB_DATABASE", "csvDB")
        self.controls_collection = os.getenv("MONGODB_CONTROLS_COLLECTION", "controls")
        self.real_controls_collection = os.getenv("MONGODB_REAL_CONTROLS_COLLECTION", "real_controls")
        self.servicenow_collection = os.getenv("MONGODB_SERVICENOW_COLLECTION", "ServiceNow")
        
        # Initialize client
        self.client = MongoClient(self.mongo_url)
        self.db = self.client[self.database_name]
        
        print(f"Connected to MongoDB Atlas: {self.database_name}")
        print(f"Collections: {self.controls_collection}, {self.real_controls_collection}, {self.servicenow_collection}")
    
    def check_connection(self) -> bool:
        """Check MongoDB Atlas connection"""
        try:
            # Ping MongoDB
            self.client.admin.command('ping')
            print("MongoDB Atlas connection: OK")
            
            # List existing collections
            existing_collections = self.db.list_collection_names()
            print(f"Existing collections: {existing_collections}")
            return True
        except Exception as e:
            print(f"MongoDB Atlas connection failed: {e}")
            return False
    
    def create_collections(self):
        """Create required collections in your Atlas cluster"""
        
        collections_to_create = [
            self.controls_collection,
            self.real_controls_collection,
            self.servicenow_collection,
            "compliancerecords",
            "control_versions",
            "control_mappings"
        ]
        
        existing_collections = self.db.list_collection_names()
        
        for collection_name in collections_to_create:
            if collection_name not in existing_collections:
                try:
                    collection = self.db.create_collection(collection_name)
                    print(f"Created collection: {collection_name}")
                except Exception as e:
                    print(f"Error creating {collection_name}: {e}")
            else:
                print(f"Collection exists: {collection_name}")
    
    def create_indexes(self):
        """Create indexes for efficient querying on your collections"""
        
        # Controls collection indexes
        controls = self.db[self.controls_collection]
        try:
            controls.create_index([("control_id", ASCENDING)], unique=True)
            controls.create_index([("domain", ASCENDING)])
            controls.create_index([("framework", ASCENDING)])
            controls.create_index([("status", ASCENDING)])
            controls.create_index([("created_date", DESCENDING)])
            print(f"Created indexes for {self.controls_collection}")
        except Exception as e:
            print(f"Index creation for {self.controls_collection}: {e}")
        
        # Real controls collection indexes
        real_controls = self.db[self.real_controls_collection]
        try:
            real_controls.create_index([("control_id", ASCENDING)], unique=True)
            real_controls.create_index([("implementation_status", ASCENDING)])
            real_controls.create_index([("last_updated", DESCENDING)])
            print(f"Created indexes for {self.real_controls_collection}")
        except Exception as e:
            print(f"Index creation for {self.real_controls_collection}: {e}")
        
        # ServiceNow collection indexes
        servicenow = self.db[self.servicenow_collection]
        try:
            servicenow.create_index([("ticket_id", ASCENDING)], unique=True)
            servicenow.create_index([("status", ASCENDING)])
            servicenow.create_index([("created_date", DESCENDING)])
            print(f"Created indexes for {self.servicenow_collection}")
        except Exception as e:
            print(f"Index creation for {self.servicenow_collection}: {e}")
    
    def insert_sample_controls(self):
        """Insert sample control data into your Atlas collections"""
        
        sample_controls = [
            {
                "control_id": "CTRL-001",
                "title": "Access Control Policy",
                "description": "Establish and maintain an access control policy that addresses user access management and authentication requirements.",
                "domain": "access_control",
                "framework": "iso_27001",
                "control_type": "policy",
                "status": "active",
                "owner": "Information Security Team",
                "implementation_guidance": "Define roles, responsibilities, and procedures for user access management including provisioning, modification, and deprovisioning.",
                "testing_procedures": ["Review access control policy document", "Verify policy approval and communication", "Test policy implementation"],
                "created_date": datetime.now(),
                "last_updated": datetime.now(),
                "version": "1.0"
            },
            {
                "control_id": "CTRL-021", 
                "title": "Multi-Factor Authentication",
                "description": "Implement multi-factor authentication for all privileged accounts and remote access to critical systems.",
                "domain": "access_control",
                "framework": "iso_27001",
                "control_type": "technical",
                "status": "active",
                "owner": "IT Security Team",
                "implementation_guidance": "Deploy MFA solutions for all administrative accounts and external access points. Configure MFA policies based on risk assessment.",
                "testing_procedures": ["Test MFA functionality", "Verify MFA bypass procedures", "Review MFA logs and monitoring"],
                "created_date": datetime.now(),
                "last_updated": datetime.now(),
                "version": "1.0"
            },
            {
                "control_id": "HR-001",
                "title": "Security Awareness Training",
                "description": "All personnel must complete annual information security awareness training appropriate to their role.",
                "domain": "human_resource_security",
                "framework": "iso_27001",
                "control_type": "administrative",
                "status": "active",
                "owner": "Human Resources",
                "implementation_guidance": "Develop role-based security awareness training program. Track completion and maintain training records.",
                "testing_procedures": ["Review training completion records", "Test training content effectiveness", "Verify training program updates"],
                "created_date": datetime.now(),
                "last_updated": datetime.now(),
                "version": "1.0"
            }
        ]
        
        # Insert into your controls collection
        try:
            result = self.db[self.controls_collection].insert_many(sample_controls)
            print(f"Inserted {len(result.inserted_ids)} sample controls into {self.controls_collection}")
        except Exception as e:
            print(f"Sample controls may already exist in {self.controls_collection}: {e}")
        
        # Create corresponding real_controls entries
        real_controls_data = []
        for control in sample_controls:
            real_control = {
                "control_id": control["control_id"],
                "implementation_status": "implemented",
                "implementation_details": f"Implemented {control['title']} according to organizational requirements",
                "evidence_location": f"Evidence/{control['control_id']}/",
                "responsible_party": control["owner"],
                "implementation_date": datetime.now(),
                "last_review_date": datetime.now(),
                "next_review_date": datetime(2024, 12, 31),
                "compliance_rating": "compliant",
                "gaps_identified": [],
                "remediation_plan": "",
                "last_updated": datetime.now()
            }
            real_controls_data.append(real_control)
        
        try:
            result = self.db[self.real_controls_collection].insert_many(real_controls_data)
            print(f"Inserted {len(result.inserted_ids)} real controls records into {self.real_controls_collection}")
        except Exception as e:
            print(f"Real controls may already exist in {self.real_controls_collection}: {e}")
    
    def get_collections_info(self) -> Dict[str, int]:
        """Get information about all collections in your Atlas database"""
        
        collections = {}
        for collection_name in self.db.list_collection_names():
            count = self.db[collection_name].count_documents({})
            collections[collection_name] = count
        
        return collections
    
    def setup_validation_schemas(self):
        """Set up document validation schemas for data integrity"""
        
        # Control validation schema
        control_schema = {
            "$jsonSchema": {
                "bsonType": "object",
                "required": ["control_id", "title", "description", "domain", "framework"],
                "properties": {
                    "control_id": {"bsonType": "string"},
                    "title": {"bsonType": "string"},
                    "description": {"bsonType": "string"},
                    "domain": {
                        "bsonType": "string",
                        "enum": [
                            "information_security_policy",
                            "organization_of_information_security",
                            "human_resource_security",
                            "asset_management",
                            "access_control",
                            "cryptography",
                            "physical_security",
                            "operations_security",
                            "communications_security"
                        ]
                    },
                    "framework": {
                        "bsonType": "string",
                        "enum": ["iso_27001", "rbi", "trm", "custom"]
                    },
                    "status": {
                        "bsonType": "string", 
                        "enum": ["active", "inactive", "draft", "deprecated"]
                    }
                }
            }
        }
        
        try:
            self.db.create_collection("controls_validated", validator=control_schema)
            print("Created validated controls collection")
        except CollectionInvalid:
            print("Validated controls collection already exists")


def main():
    """Setup MongoDB for Control Management Agent"""
    
    print("=" * 50)
    print("MongoDB Setup for Control Management Agent")
    print("=" * 50)
    
    # Check if MongoDB is running
    try:
        setup = MongoDBSetup()
        
        if not setup.check_connection():
            print("Please start MongoDB:")
            print("brew services start mongodb/brew/mongodb-community")
            print("# or")
            print("docker run -d -p 27017:27017 --name mongodb mongo:latest")
            return
        
        print("\n1. Creating collections...")
        setup.create_collections()
        
        print("\n2. Creating indexes...")
        setup.create_indexes()
        
        print("\n3. Setting up validation schemas...")
        setup.setup_validation_schemas()
        
        print("\n4. Inserting sample data...")
        setup.insert_sample_controls()
        
        print("\n5. Collection summary:")
        collections = setup.get_collections_info()
        for name, count in collections.items():
            print(f"  {name}: {count} documents")
        
        print("\n" + "=" * 50)
        print("MongoDB Setup Complete!")
        print("=" * 50)
        print("\nNext steps:")
        print("1. Build Control Management Agent")
        print("2. Test CRUD operations")
        print("3. Integrate with Policy Agent")
        
    except Exception as e:
        print(f"Setup failed: {e}")
        print("\nPlease ensure MongoDB is installed and running:")
        print("  macOS: brew install mongodb-community")
        print("  Docker: docker run -d -p 27017:27017 mongo:latest")

if __name__ == "__main__":
    main()