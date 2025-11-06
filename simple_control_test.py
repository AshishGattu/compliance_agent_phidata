#!/usr/bin/env python3
"""
Simple test for Control Management Agent
"""

import os
from pymongo import MongoClient
from dotenv import load_dotenv

print("Starting Control Management Agent Test...")

try:
    # Load environment
    load_dotenv()
    print("✓ Environment loaded")
    
    # Check MongoDB connection
    mongo_url = os.getenv("MONGODB_URL")
    if not mongo_url:
        print("❌ MONGODB_URL not found in environment")
        exit(1)
    
    print(f"✓ MongoDB URL found")
    
    # Test MongoDB connection
    client = MongoClient(mongo_url)
    db = client["csvDB"]
    
    # Test collection access
    controls_collection = db["controls"]
    count = controls_collection.count_documents({})
    print(f"✓ Connected to MongoDB: {count} controls found")
    
    # Test a simple query
    sample_control = controls_collection.find_one({"controlID": {"$exists": True}})
    if sample_control:
        print(f"✓ Sample control found: {sample_control.get('controlID', 'Unknown')}")
        print(f"  Name: {sample_control.get('controlName', 'Unknown')}")
    else:
        print("❌ No controls with controlID found")
    
    # Test Groq API key
    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key and groq_key != "your_groq_api_key_here":
        print("✓ GROQ_API_KEY configured")
    else:
        print("❌ GROQ_API_KEY not configured")
    
    print("\n=== Basic connectivity test complete ===")
    print("Ready to test full Control Management Agent")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()