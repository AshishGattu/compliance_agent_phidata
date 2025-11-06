#!/usr/bin/env python3
"""
Production A2A Message Broker using Redis
Handles message routing, persistence, and retry logic for all agents
"""

import os
import json
import asyncio
import uuid
from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

import redis
from redis.exceptions import ConnectionError, TimeoutError
from pydantic import BaseModel, Field

class MessagePriority(Enum):
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4

class MessageStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"

class A2AMessage(BaseModel):
    """Enhanced A2A Message with routing and persistence"""
    message_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_agent: str
    target_agent: str
    message_type: str
    payload: Dict[str, Any]
    priority: MessagePriority = MessagePriority.NORMAL
    correlation_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    requires_response: bool = True
    response_timeout: int = 30
    retry_count: int = 0
    max_retries: int = 3
    status: MessageStatus = MessageStatus.PENDING
    routing_key: Optional[str] = None

class MessageBroker:
    """Production message broker with Redis backend"""
    
    def __init__(self, redis_host: str = "localhost", redis_port: int = 6379, redis_db: int = 0):
        self.redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            decode_responses=True,
            socket_timeout=30,
            health_check_interval=30
        )
        
        # Message queues by priority
        self.priority_queues = {
            MessagePriority.CRITICAL: "queue:critical",
            MessagePriority.HIGH: "queue:high", 
            MessagePriority.NORMAL: "queue:normal",
            MessagePriority.LOW: "queue:low"
        }
        
        # Agent-specific queues
        self.agent_queues = {}
        
        # Message handlers
        self.message_handlers: Dict[str, Callable] = {}
        
        # Dead letter queue
        self.dead_letter_queue = "queue:dead_letter"
        
        print("Message Broker initialized with Redis backend")
    
    def register_agent(self, agent_id: str) -> None:
        """Register an agent with the message broker"""
        queue_name = f"agent:{agent_id}"
        self.agent_queues[agent_id] = queue_name
        print(f"Registered agent: {agent_id} -> {queue_name}")
    
    def register_handler(self, message_type: str, handler: Callable) -> None:
        """Register a message handler for specific message types"""
        self.message_handlers[message_type] = handler
        print(f"Registered handler for message type: {message_type}")
    
    async def publish_message(self, message: A2AMessage) -> bool:
        """Publish message to appropriate queues"""
        try:
            # Set routing key if not provided
            if not message.routing_key:
                message.routing_key = f"{message.source_agent}.{message.target_agent}.{message.message_type}"
            
            # Serialize message
            message_data = message.json()
            
            # Determine target queue
            target_queue = self.agent_queues.get(message.target_agent)
            if not target_queue:
                print(f"Warning: No queue found for agent {message.target_agent}")
                target_queue = "queue:default"
            
            # Priority queue
            priority_queue = self.priority_queues[message.priority]
            
            # Store message in persistence layer
            message_key = f"message:{message.message_id}"
            self.redis_client.setex(
                message_key,
                timedelta(hours=24),  # TTL for message persistence
                message_data
            )
            
            # Add to priority queue
            self.redis_client.lpush(priority_queue, message.message_id)
            
            # Add to agent-specific queue
            self.redis_client.lpush(target_queue, message.message_id)
            
            # Set expiration if specified
            if message.expires_at:
                self.redis_client.expireat(message_key, message.expires_at)
            
            # Update message status
            await self._update_message_status(message.message_id, MessageStatus.PENDING)
            
            print(f"Published message {message.message_id} to {target_queue}")
            return True
            
        except Exception as e:
            print(f"Failed to publish message {message.message_id}: {e}")
            return False
    
    async def consume_messages(self, agent_id: str, timeout: int = 1) -> Optional[A2AMessage]:
        """Consume messages for a specific agent"""
        try:
            agent_queue = self.agent_queues.get(agent_id)
            if not agent_queue:
                return None
            
            # Block and wait for message
            result = self.redis_client.brpop(agent_queue, timeout=timeout)
            
            if not result:
                return None
            
            queue_name, message_id = result
            
            # Retrieve message data
            message_key = f"message:{message_id}"
            message_data = self.redis_client.get(message_key)
            
            if not message_data:
                print(f"Message {message_id} not found in persistence layer")
                return None
            
            # Deserialize message
            message = A2AMessage.parse_raw(message_data)
            
            # Update status to processing
            await self._update_message_status(message_id, MessageStatus.PROCESSING)
            
            return message
            
        except ConnectionError:
            print("Redis connection error during message consumption")
            return None
        except Exception as e:
            print(f"Error consuming messages for {agent_id}: {e}")
            return None
    
    async def send_message(self, message: A2AMessage, wait_for_response: bool = False) -> Optional[Dict[str, Any]]:
        """Send message and optionally wait for response"""
        
        # Publish the message
        success = await self.publish_message(message)
        if not success:
            return None
        
        # If no response required, return immediately
        if not wait_for_response or not message.requires_response:
            return {"message_id": message.message_id, "status": "sent"}
        
        # Wait for response
        response = await self._wait_for_response(message.message_id, message.response_timeout)
        return response
    
    async def send_response(self, original_message_id: str, response_data: Dict[str, Any], source_agent: str) -> bool:
        """Send response to an original message"""
        
        # Get original message to extract source agent
        original_message_data = self.redis_client.get(f"message:{original_message_id}")
        if not original_message_data:
            print(f"Original message {original_message_id} not found")
            return False
        
        original_message = A2AMessage.parse_raw(original_message_data)
        
        # Create response message
        response_message = A2AMessage(
            source_agent=source_agent,
            target_agent=original_message.source_agent,
            message_type=f"{original_message.message_type}_response",
            payload=response_data,
            correlation_id=original_message_id,
            requires_response=False
        )
        
        return await self.publish_message(response_message)
    
    async def _wait_for_response(self, message_id: str, timeout: int) -> Optional[Dict[str, Any]]:
        """Wait for response to a message"""
        
        response_key = f"response:{message_id}"
        
        # Poll for response
        for _ in range(timeout):
            response_data = self.redis_client.get(response_key)
            if response_data:
                # Clean up response
                self.redis_client.delete(response_key)
                return json.loads(response_data)
            
            await asyncio.sleep(1)
        
        print(f"Response timeout for message {message_id}")
        return None
    
    async def _update_message_status(self, message_id: str, status: MessageStatus) -> None:
        """Update message status"""
        status_key = f"status:{message_id}"
        status_data = {
            "status": status.value,
            "updated_at": datetime.now().isoformat()
        }
        self.redis_client.setex(status_key, timedelta(hours=24), json.dumps(status_data))
    
    async def handle_message_failure(self, message: A2AMessage, error: str) -> None:
        """Handle message processing failure with retry logic"""
        
        message.retry_count += 1
        
        if message.retry_count <= message.max_retries:
            # Retry message
            print(f"Retrying message {message.message_id} (attempt {message.retry_count})")
            
            # Add delay before retry (exponential backoff)
            delay = 2 ** message.retry_count
            await asyncio.sleep(delay)
            
            await self.publish_message(message)
        else:
            # Move to dead letter queue
            print(f"Moving message {message.message_id} to dead letter queue after {message.max_retries} failures")
            
            dead_letter_data = {
                "message": message.dict(),
                "error": error,
                "failed_at": datetime.now().isoformat()
            }
            
            self.redis_client.lpush(self.dead_letter_queue, json.dumps(dead_letter_data))
            await self._update_message_status(message.message_id, MessageStatus.FAILED)
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get statistics about message queues"""
        
        stats = {
            "priority_queues": {},
            "agent_queues": {},
            "dead_letter_count": self.redis_client.llen(self.dead_letter_queue),
            "total_messages": 0
        }
        
        # Priority queue stats
        for priority, queue_name in self.priority_queues.items():
            count = self.redis_client.llen(queue_name)
            stats["priority_queues"][priority.name] = count
            stats["total_messages"] += count
        
        # Agent queue stats
        for agent_id, queue_name in self.agent_queues.items():
            count = self.redis_client.llen(queue_name)
            stats["agent_queues"][agent_id] = count
        
        return stats
    
    def cleanup_expired_messages(self) -> int:
        """Clean up expired messages and return count of cleaned messages"""
        
        cleaned_count = 0
        current_time = datetime.now()
        
        # Find expired messages
        pattern = "message:*"
        for key in self.redis_client.scan_iter(match=pattern):
            message_data = self.redis_client.get(key)
            if not message_data:
                continue
            
            try:
                message = A2AMessage.parse_raw(message_data)
                if message.expires_at and current_time > message.expires_at:
                    # Remove expired message
                    self.redis_client.delete(key)
                    await self._update_message_status(message.message_id, MessageStatus.EXPIRED)
                    cleaned_count += 1
            except Exception as e:
                print(f"Error processing message {key}: {e}")
                # Remove corrupted message
                self.redis_client.delete(key)
                cleaned_count += 1
        
        if cleaned_count > 0:
            print(f"Cleaned up {cleaned_count} expired/corrupted messages")
        
        return cleaned_count

class AgentMessageProcessor:
    """Base class for agent message processing with broker integration"""
    
    def __init__(self, agent_id: str, message_broker: MessageBroker):
        self.agent_id = agent_id
        self.broker = message_broker
        self.running = False
        
        # Register with broker
        self.broker.register_agent(agent_id)
    
    async def start_processing(self) -> None:
        """Start processing messages from the broker"""
        self.running = True
        print(f"Starting message processing for agent: {self.agent_id}")
        
        while self.running:
            try:
                # Consume message
                message = await self.broker.consume_messages(self.agent_id, timeout=1)
                
                if message:
                    await self.process_message(message)
                    
            except Exception as e:
                print(f"Error in message processing loop for {self.agent_id}: {e}")
                await asyncio.sleep(1)
    
    async def process_message(self, message: A2AMessage) -> None:
        """Process a single message - to be implemented by specific agents"""
        try:
            print(f"Processing message {message.message_id} of type {message.message_type}")
            
            # Call agent-specific handler
            handler = self.broker.message_handlers.get(message.message_type)
            
            if handler:
                result = await handler(message)
                
                # Send response if required
                if message.requires_response:
                    await self.broker.send_response(message.message_id, result, self.agent_id)
                
                await self.broker._update_message_status(message.message_id, MessageStatus.COMPLETED)
            else:
                print(f"No handler found for message type: {message.message_type}")
                await self.broker._update_message_status(message.message_id, MessageStatus.FAILED)
                
        except Exception as e:
            print(f"Error processing message {message.message_id}: {e}")
            await self.broker.handle_message_failure(message, str(e))
    
    def stop_processing(self) -> None:
        """Stop message processing"""
        self.running = False
        print(f"Stopping message processing for agent: {self.agent_id}")

# Usage example for integration with existing agents
class PolicyAgentProcessor(AgentMessageProcessor):
    """Message processor for Policy Interpretation Agent"""
    
    def __init__(self, message_broker: MessageBroker, policy_agent):
        super().__init__("policy_interpretation_agent", message_broker)
        self.policy_agent = policy_agent
        
        # Register message handlers
        self.broker.register_handler("policy_interpretation_request", self.handle_policy_request)
        self.broker.register_handler("semantic_search_request", self.handle_search_request)
    
    async def handle_policy_request(self, message: A2AMessage) -> Dict[str, Any]:
        """Handle policy interpretation requests"""
        payload = message.payload
        
        result = self.policy_agent.interpret_policy(
            query=payload.get("query", ""),
            frameworks=payload.get("frameworks", []),
            control_id=payload.get("control_id")
        )
        
        return result
    
    async def handle_search_request(self, message: A2AMessage) -> Dict[str, Any]:
        """Handle semantic search requests"""
        payload = message.payload
        
        results = self.policy_agent.toolkit.semantic_search_policies(
            query=payload.get("search_query", ""),
            frameworks=payload.get("frameworks", []),
            max_results=payload.get("max_results", 5)
        )
        
        return {
            "success": True,
            "search_results": results,
            "query": payload.get("search_query", "")
        }