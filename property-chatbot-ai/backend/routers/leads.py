"""
Leads router for managing lead capture and information
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, EmailStr
from datetime import datetime

from ..database import get_db, Lead
from ..config import settings

router = APIRouter()


class LeadCreate(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    location_preference: Optional[str] = None
    property_type: Optional[str] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    additional_requirements: Optional[str] = None


class LeadUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    location_preference: Optional[str] = None
    property_type: Optional[str] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    additional_requirements: Optional[str] = None
    status: Optional[str] = None


class LeadResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str]
    budget_min: Optional[float]
    budget_max: Optional[float]
    location_preference: Optional[str]
    property_type: Optional[str]
    bedrooms: Optional[int]
    bathrooms: Optional[int]
    additional_requirements: Optional[str]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


@router.post("/", response_model=LeadResponse)
async def create_lead(lead_data: LeadCreate, db: Session = Depends(get_db)):
    """Create a new lead"""
    
    # Check if lead with email already exists
    existing_lead = db.query(Lead).filter(Lead.email == lead_data.email).first()
    if existing_lead:
        raise HTTPException(status_code=400, detail="Lead with this email already exists")
    
    # Create new lead
    db_lead = Lead(**lead_data.dict())
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    
    return db_lead


@router.get("/", response_model=List[LeadResponse])
async def get_leads(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all leads with optional filtering"""
    
    query = db.query(Lead)
    
    if status:
        query = query.filter(Lead.status == status)
    
    leads = query.offset(skip).limit(limit).all()
    return leads


@router.get("/{lead_id}", response_model=LeadResponse)
async def get_lead(lead_id: int, db: Session = Depends(get_db)):
    """Get a specific lead by ID"""
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    return lead


@router.put("/{lead_id}", response_model=LeadResponse)
async def update_lead(
    lead_id: int,
    lead_update: LeadUpdate,
    db: Session = Depends(get_db)
):
    """Update a lead's information"""
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Update only provided fields
    update_data = lead_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(lead, field, value)
    
    db.commit()
    db.refresh(lead)
    
    return lead


@router.delete("/{lead_id}")
async def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    """Delete a lead"""
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    db.delete(lead)
    db.commit()
    
    return {"message": "Lead deleted successfully"}


@router.get("/{lead_id}/summary")
async def get_lead_summary(lead_id: int, db: Session = Depends(get_db)):
    """Get a comprehensive summary of a lead including interactions and visits"""
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Get interaction count
    interaction_count = len(lead.interactions)
    
    # Get visit count
    visit_count = len(lead.visits)
    
    # Get recent interactions (last 5)
    recent_interactions = sorted(
        lead.interactions,
        key=lambda x: x.created_at,
        reverse=True
    )[:5]
    
    # Get upcoming visits
    upcoming_visits = [
        visit for visit in lead.visits 
        if visit.scheduled_date > datetime.now() and visit.status == "scheduled"
    ]
    
    return {
        "lead": {
            "id": lead.id,
            "name": lead.name,
            "email": lead.email,
            "phone": lead.phone,
            "status": lead.status,
            "created_at": lead.created_at,
        },
        "preferences": {
            "budget_range": f"${lead.budget_min:,.0f} - ${lead.budget_max:,.0f}" if lead.budget_min and lead.budget_max else None,
            "location": lead.location_preference,
            "property_type": lead.property_type,
            "bedrooms": lead.bedrooms,
            "bathrooms": lead.bathrooms,
            "additional_requirements": lead.additional_requirements,
        },
        "activity": {
            "total_interactions": interaction_count,
            "total_visits": visit_count,
            "recent_interactions": [
                {
                    "message": interaction.message,
                    "response": interaction.response[:100] + "..." if len(interaction.response) > 100 else interaction.response,
                    "intent": interaction.intent,
                    "created_at": interaction.created_at,
                }
                for interaction in recent_interactions
            ],
            "upcoming_visits": [
                {
                    "id": visit.id,
                    "property_id": visit.property_id,
                    "scheduled_date": visit.scheduled_date,
                    "status": visit.status,
                }
                for visit in upcoming_visits
            ],
        },
    }


@router.post("/{lead_id}/qualify")
async def qualify_lead(lead_id: int, db: Session = Depends(get_db)):
    """Mark a lead as qualified"""
    
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    lead.status = "qualified"
    db.commit()
    
    return {"message": "Lead marked as qualified", "lead_id": lead_id}