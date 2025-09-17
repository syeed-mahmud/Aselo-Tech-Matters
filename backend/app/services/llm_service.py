from openai import OpenAI
import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..models.conversation_model import ChatMessage, AutoFillResponse
from ..utils.error_handler import LLMException
from ..utils.logger import get_logger

logger = get_logger(__name__)


class LLMService:
    """Service for handling OpenRouter LLM API calls"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.model = os.getenv("OPENROUTER_MODEL", "openai/gpt-oss-120b:free")
        self.site_url = os.getenv("SITE_URL", "https://github.com/yourusername/aselo")
        self.site_name = os.getenv("SITE_NAME", "Aselo Backend")
        
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY environment variable not set")
            self.client = None
        else:
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=self.api_key,
            )
    
    async def _make_request(self, messages: List[Dict[str, str]], system_prompt: Optional[str] = None) -> str:
        """Make request to OpenRouter API using OpenAI SDK"""
        if not self.client:
            raise LLMException("OpenRouter API key not configured", 500, "LLM_CONFIG_ERROR")
        
        # Prepare messages for API
        api_messages = []
        
        if system_prompt:
            api_messages.append({"role": "system", "content": system_prompt})
        
        api_messages.extend(messages)
        
        try:
            completion = self.client.chat.completions.create(
                extra_headers={
                    "HTTP-Referer": self.site_url,
                    "X-Title": self.site_name,
                },
                model=self.model,
                messages=api_messages,
                temperature=0.7,
                max_tokens=1000,
                top_p=1,
                frequency_penalty=0,
                presence_penalty=0
            )
            
            if not completion.choices:
                raise LLMException("No response from LLM", 500, "LLM_NO_RESPONSE")
            
            return completion.choices[0].message.content
                
        except Exception as e:
            logger.error(f"OpenAI SDK error: {str(e)}")
            if "timeout" in str(e).lower():
                raise LLMException("LLM request timeout", 504, "LLM_TIMEOUT")
            elif "api" in str(e).lower() or "auth" in str(e).lower():
                raise LLMException(f"LLM API error: {str(e)}", 500, "LLM_API_ERROR")
            else:
                raise LLMException(f"Unexpected LLM error: {str(e)}", 500, "LLM_UNKNOWN_ERROR")
    
    def _prepare_conversation_context(self, messages: List[ChatMessage]) -> List[Dict[str, str]]:
        """Prepare conversation messages for LLM API"""
        api_messages = []
        
        for message in messages:
            role = "user" if message.sender == "user" else "assistant"
            api_messages.append({
                "role": role,
                "content": message.message
            })
        
        return api_messages
    
    async def generate_chat_response(self, messages: List[ChatMessage], user_message: str) -> str:
        """Generate bot response for chat conversation"""
        system_prompt = """You are a helpful AI assistant for Aselo, a platform that helps users fill out forms through conversation. 
        
        Your role is to:
        1. Have natural, friendly conversations with users
        2. Help gather information that might be useful for form filling
        3. Ask clarifying questions when needed
        4. Be concise but informative
        5. Guide the conversation toward collecting relevant user information (name, email, phone, address, etc.)
        
        Keep responses conversational and helpful. Don't be too formal or robotic."""
        
        # Prepare conversation history
        api_messages = self._prepare_conversation_context(messages)
        
        # Add the new user message
        api_messages.append({"role": "user", "content": user_message})
        
        try:
            response = await self._make_request(api_messages, system_prompt)
            logger.info(f"Generated chat response: {len(response)} characters")
            return response
        
        except LLMException:
            raise
        except Exception as e:
            raise LLMException(f"Failed to generate chat response: {str(e)}")
    
    async def extract_form_data(self, messages: List[ChatMessage]) -> AutoFillResponse:
        """Extract structured form data from conversation"""
        system_prompt = """Analyze the conversation and extract any relevant form data. 
        
        Look for:
        - Name (first name, last name, full name)
        - Email address
        - Phone number
        - Address (street, city, state, zip, country)
        - Any additional notes or relevant information
        
        Return the information in JSON format with these exact fields:
        {
            "name": "extracted name or null",
            "email": "extracted email or null", 
            "phone": "extracted phone or null",
            "address": "extracted address or null",
            "notes": "any additional relevant information or null"
        }
        
        If you can't find specific information, use null for that field. Be accurate and only extract information that was clearly mentioned."""
        
        # Prepare conversation for extraction
        api_messages = self._prepare_conversation_context(messages)
        
        # Add extraction request
        api_messages.append({
            "role": "user", 
            "content": "Please extract any form-relevant information from our conversation and return it in the specified JSON format."
        })
        
        try:
            response = await self._make_request(api_messages, system_prompt)
            
            # Try to parse JSON response
            try:
                # Clean up response (remove markdown formatting if present)
                cleaned_response = response.strip()
                if cleaned_response.startswith("```json"):
                    cleaned_response = cleaned_response[7:]
                if cleaned_response.endswith("```"):
                    cleaned_response = cleaned_response[:-3]
                cleaned_response = cleaned_response.strip()
                
                extracted_data = json.loads(cleaned_response)
                
                return AutoFillResponse(
                    name=extracted_data.get("name"),
                    email=extracted_data.get("email"),
                    phone=extracted_data.get("phone"),
                    address=extracted_data.get("address"),
                    notes=extracted_data.get("notes")
                )
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse LLM JSON response: {response}")
                raise LLMException(f"Invalid JSON response from LLM: {str(e)}")
        
        except LLMException:
            raise
        except Exception as e:
            raise LLMException(f"Failed to extract form data: {str(e)}")
    
    async def generate_summary(self, messages: List[ChatMessage]) -> str:
        """Generate conversation summary"""
        system_prompt = """Analyze the conversation and create a concise summary.
        
        Focus on:
        - Key topics discussed
        - Important information shared
        - User needs or requests
        - Any decisions made or actions planned
        
        Keep the summary brief but comprehensive, highlighting the most important points from the conversation."""
        
        # Prepare conversation for summarization
        api_messages = self._prepare_conversation_context(messages)
        
        # Add summarization request
        api_messages.append({
            "role": "user",
            "content": "Please provide a concise summary of our conversation, highlighting the key points and important information discussed."
        })
        
        try:
            response = await self._make_request(api_messages, system_prompt)
            logger.info(f"Generated summary: {len(response)} characters")
            return response
        
        except LLMException:
            raise
        except Exception as e:
            raise LLMException(f"Failed to generate summary: {str(e)}")


# Global LLM service instance
llm_service = LLMService()