"""
Chatbot router for handling chat interactions
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import openai
from datetime import datetime

from ..database import get_db, ChatInteraction, Lead
from ..config import settings

router = APIRouter()

# Configure OpenAI
openai.api_key = settings.OPENAI_API_KEY


class ChatMessage(BaseModel):
    message: str
    lead_id: Optional[int] = None


class ChatResponse(BaseModel):
    response: str
    intent: str
    lead_id: Optional[int] = None
    suggestions: Optional[List[str]] = None


class IntentClassifier:
    """Simple intent classification for chatbot messages"""
    
    INTENTS = {
        "greeting": ["hello", "hi", "hey", "good morning", "good afternoon"],
        "property_inquiry": ["looking for", "property", "house", "apartment", "buy", "rent"],
        "schedule_visit": ["visit", "schedule", "appointment", "tour", "see"],
        "budget_inquiry": ["budget", "price", "cost", "afford", "expensive"],
        "location_inquiry": ["location", "area", "neighborhood", "where", "address"],
        "contact_info": ["contact", "phone", "email", "call", "reach"],
    }
    
    @classmethod
    def classify_intent(cls, message: str) -> str:
        message_lower = message.lower()
        
        for intent, keywords in cls.INTENTS.items():
            if any(keyword in message_lower for keyword in keywords):
                return intent
        
        return "general"


@router.post("/message", response_model=ChatResponse)
async def chat_message(chat_data: ChatMessage, db: Session = Depends(get_db)):
    """Process a chat message and return AI response"""
    
    try:
        # Classify intent
        intent = IntentClassifier.classify_intent(chat_data.message)
        
        # Generate AI response
        ai_response = await generate_ai_response(chat_data.message, intent)
        
        # Store interaction in database
        interaction = ChatInteraction(
            lead_id=chat_data.lead_id,
            message=chat_data.message,
            response=ai_response,
            intent=intent
        )
        db.add(interaction)
        db.commit()
        
        # Generate suggestions based on intent
        suggestions = generate_suggestions(intent)
        
        return ChatResponse(
            response=ai_response,
            intent=intent,
            lead_id=chat_data.lead_id,
            suggestions=suggestions
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


async def generate_ai_response(message: str, intent: str) -> str:
    """Generate AI response using OpenAI"""
    
    system_prompt = """You are a helpful real estate chatbot assistant. Your role is to:
    1. Help potential clients find properties that match their needs
    2. Collect lead information (name, budget, location preferences, property type)
    3. Schedule property visits
    4. Provide property recommendations
    
    Be friendly, professional, and focus on understanding the client's needs.
    Keep responses concise but helpful."""
    
    try:
        if settings.OPENAI_API_KEY:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=200,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        else:
            # Fallback responses when OpenAI is not configured
            return generate_fallback_response(intent, message)
            
    except Exception as e:
        return generate_fallback_response(intent, message)


def generate_fallback_response(intent: str, message: str) -> str:
    """Generate fallback responses when AI is not available"""
    
    responses = {
        "greeting": "Hello! I'm here to help you find the perfect property. What are you looking for today?",
        "property_inquiry": "I'd be happy to help you find a property! Can you tell me more about what you're looking for? What's your budget range and preferred location?",
        "schedule_visit": "I'd love to schedule a property visit for you! Which property interests you, and what times work best for you?",
        "budget_inquiry": "Understanding your budget helps me find the best options for you. What price range are you comfortable with?",
        "location_inquiry": "Location is so important! Which areas or neighborhoods are you interested in?",
        "contact_info": "I'd like to stay in touch to help you find your perfect property. Could you share your contact information?",
        "general": "Thank you for your message! I'm here to help you with all your property needs. How can I assist you today?"
    }
    
    return responses.get(intent, responses["general"])


def generate_suggestions(intent: str) -> List[str]:
    """Generate follow-up suggestions based on intent"""
    
    suggestions_map = {
        "greeting": [
            "I'm looking for a house to buy",
            "I need an apartment to rent",
            "Show me properties in my budget"
        ],
        "property_inquiry": [
            "Schedule a property visit",
            "Tell me about the neighborhood",
            "What's included in the price?"
        ],
        "schedule_visit": [
            "What should I bring to the visit?",
            "Can I reschedule if needed?",
            "Are virtual tours available?"
        ],
        "budget_inquiry": [
            "Show me properties in my range",
            "What financing options are available?",
            "Are there any additional fees?"
        ],
        "location_inquiry": [
            "What amenities are nearby?",
            "How's the public transportation?",
            "Tell me about local schools"
        ],
        "general": [
            "I'm looking to buy a home",
            "I need rental information",
            "Schedule a property visit"
        ]
    }
    
    return suggestions_map.get(intent, suggestions_map["general"])


@router.get("/history/{lead_id}")
async def get_chat_history(lead_id: int, db: Session = Depends(get_db)):
    """Get chat history for a specific lead"""
    
    interactions = db.query(ChatInteraction).filter(
        ChatInteraction.lead_id == lead_id
    ).order_by(ChatInteraction.created_at).all()
    
    return {
        "lead_id": lead_id,
        "interactions": [
            {
                "id": interaction.id,
                "message": interaction.message,
                "response": interaction.response,
                "intent": interaction.intent,
                "created_at": interaction.created_at
            }
            for interaction in interactions
        ]
    }