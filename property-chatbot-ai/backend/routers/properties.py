"""
Properties router for managing property listings and recommendations
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
import json
from datetime import datetime

from ..database import get_db, Property, Lead
from ..config import settings

router = APIRouter()


class PropertyCreate(BaseModel):
    title: str
    description: str
    address: str
    city: str
    state: str
    zip_code: str
    price: float
    bedrooms: int
    bathrooms: float
    square_feet: int
    property_type: str
    images: Optional[List[str]] = []
    features: Optional[List[str]] = []


class PropertyUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    price: Optional[float] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[float] = None
    square_feet: Optional[int] = None
    property_type: Optional[str] = None
    status: Optional[str] = None
    images: Optional[List[str]] = None
    features: Optional[List[str]] = None


class PropertyResponse(BaseModel):
    id: int
    title: str
    description: str
    address: str
    city: str
    state: str
    zip_code: str
    price: float
    bedrooms: int
    bathrooms: float
    square_feet: int
    property_type: str
    status: str
    images: List[str]
    features: List[str]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_db_model(cls, db_property: Property):
        return cls(
            id=db_property.id,
            title=db_property.title,
            description=db_property.description,
            address=db_property.address,
            city=db_property.city,
            state=db_property.state,
            zip_code=db_property.zip_code,
            price=db_property.price,
            bedrooms=db_property.bedrooms,
            bathrooms=db_property.bathrooms,
            square_feet=db_property.square_feet,
            property_type=db_property.property_type,
            status=db_property.status,
            images=json.loads(db_property.images) if db_property.images else [],
            features=json.loads(db_property.features) if db_property.features else [],
            created_at=db_property.created_at,
            updated_at=db_property.updated_at,
        )


@router.post("/", response_model=PropertyResponse)
async def create_property(property_data: PropertyCreate, db: Session = Depends(get_db)):
    """Create a new property listing"""
    
    # Convert lists to JSON strings for storage
    images_json = json.dumps(property_data.images) if property_data.images else "[]"
    features_json = json.dumps(property_data.features) if property_data.features else "[]"
    
    # Create new property
    db_property = Property(
        **property_data.dict(exclude={"images", "features"}),
        images=images_json,
        features=features_json
    )
    
    db.add(db_property)
    db.commit()
    db.refresh(db_property)
    
    return PropertyResponse.from_db_model(db_property)


@router.get("/", response_model=List[PropertyResponse])
async def get_properties(
    skip: int = 0,
    limit: int = 100,
    city: Optional[str] = None,
    state: Optional[str] = None,
    property_type: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_bedrooms: Optional[int] = None,
    max_bedrooms: Optional[int] = None,
    status: Optional[str] = Query(default="available"),
    db: Session = Depends(get_db)
):
    """Get properties with optional filtering"""
    
    query = db.query(Property)
    
    # Apply filters
    if city:
        query = query.filter(Property.city.ilike(f"%{city}%"))
    if state:
        query = query.filter(Property.state.ilike(f"%{state}%"))
    if property_type:
        query = query.filter(Property.property_type == property_type)
    if min_price:
        query = query.filter(Property.price >= min_price)
    if max_price:
        query = query.filter(Property.price <= max_price)
    if min_bedrooms:
        query = query.filter(Property.bedrooms >= min_bedrooms)
    if max_bedrooms:
        query = query.filter(Property.bedrooms <= max_bedrooms)
    if status:
        query = query.filter(Property.status == status)
    
    properties = query.offset(skip).limit(limit).all()
    
    return [PropertyResponse.from_db_model(prop) for prop in properties]


@router.get("/{property_id}", response_model=PropertyResponse)
async def get_property(property_id: int, db: Session = Depends(get_db)):
    """Get a specific property by ID"""
    
    property_obj = db.query(Property).filter(Property.id == property_id).first()
    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")
    
    return PropertyResponse.from_db_model(property_obj)


@router.put("/{property_id}", response_model=PropertyResponse)
async def update_property(
    property_id: int,
    property_update: PropertyUpdate,
    db: Session = Depends(get_db)
):
    """Update a property listing"""
    
    property_obj = db.query(Property).filter(Property.id == property_id).first()
    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")
    
    # Update fields
    update_data = property_update.dict(exclude_unset=True)
    
    # Handle lists that need JSON conversion
    if "images" in update_data:
        update_data["images"] = json.dumps(update_data["images"])
    if "features" in update_data:
        update_data["features"] = json.dumps(update_data["features"])
    
    for field, value in update_data.items():
        setattr(property_obj, field, value)
    
    db.commit()
    db.refresh(property_obj)
    
    return PropertyResponse.from_db_model(property_obj)


@router.delete("/{property_id}")
async def delete_property(property_id: int, db: Session = Depends(get_db)):
    """Delete a property listing"""
    
    property_obj = db.query(Property).filter(Property.id == property_id).first()
    if not property_obj:
        raise HTTPException(status_code=404, detail="Property not found")
    
    db.delete(property_obj)
    db.commit()
    
    return {"message": "Property deleted successfully"}


@router.get("/recommend/{lead_id}")
async def recommend_properties(
    lead_id: int,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get property recommendations for a specific lead"""
    
    # Get lead information
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    # Build query based on lead preferences
    query = db.query(Property).filter(Property.status == "available")
    
    # Apply lead preferences as filters
    if lead.budget_min and lead.budget_max:
        query = query.filter(
            Property.price >= lead.budget_min,
            Property.price <= lead.budget_max
        )
    elif lead.budget_max:
        query = query.filter(Property.price <= lead.budget_max)
    
    if lead.location_preference:
        query = query.filter(
            Property.city.ilike(f"%{lead.location_preference}%") |
            Property.state.ilike(f"%{lead.location_preference}%")
        )
    
    if lead.property_type:
        query = query.filter(Property.property_type == lead.property_type)
    
    if lead.bedrooms:
        query = query.filter(Property.bedrooms >= lead.bedrooms)
    
    if lead.bathrooms:
        query = query.filter(Property.bathrooms >= lead.bathrooms)
    
    # Order by price and limit results
    properties = query.order_by(Property.price).limit(limit).all()
    
    # Calculate match scores (simple scoring system)
    recommendations = []
    for prop in properties:
        score = calculate_match_score(lead, prop)
        recommendations.append({
            "property": PropertyResponse.from_db_model(prop),
            "match_score": score,
            "match_reasons": get_match_reasons(lead, prop)
        })
    
    # Sort by match score
    recommendations.sort(key=lambda x: x["match_score"], reverse=True)
    
    return {
        "lead_id": lead_id,
        "recommendations": recommendations,
        "total_found": len(recommendations)
    }


def calculate_match_score(lead: Lead, property_obj: Property) -> float:
    """Calculate a match score between a lead and a property"""
    score = 0.0
    max_score = 0.0
    
    # Budget match (30% weight)
    max_score += 30
    if lead.budget_min and lead.budget_max:
        if lead.budget_min <= property_obj.price <= lead.budget_max:
            score += 30
        elif property_obj.price < lead.budget_min:
            # Penalty for being too cheap (might be suspicious)
            score += 15
    elif lead.budget_max:
        if property_obj.price <= lead.budget_max:
            score += 30
    
    # Location match (25% weight)
    max_score += 25
    if lead.location_preference:
        location_lower = lead.location_preference.lower()
        if (location_lower in property_obj.city.lower() or 
            location_lower in property_obj.state.lower()):
            score += 25
    
    # Property type match (20% weight)
    max_score += 20
    if lead.property_type and lead.property_type == property_obj.property_type:
        score += 20
    
    # Bedroom match (15% weight)
    max_score += 15
    if lead.bedrooms:
        if property_obj.bedrooms == lead.bedrooms:
            score += 15
        elif property_obj.bedrooms > lead.bedrooms:
            score += 10  # More bedrooms is usually good
    
    # Bathroom match (10% weight)
    max_score += 10
    if lead.bathrooms:
        if property_obj.bathrooms >= lead.bathrooms:
            score += 10
    
    # Return percentage score
    return (score / max_score) * 100 if max_score > 0 else 0


def get_match_reasons(lead: Lead, property_obj: Property) -> List[str]:
    """Get reasons why a property matches a lead"""
    reasons = []
    
    # Budget
    if lead.budget_min and lead.budget_max:
        if lead.budget_min <= property_obj.price <= lead.budget_max:
            reasons.append("Within your budget range")
    elif lead.budget_max and property_obj.price <= lead.budget_max:
        reasons.append("Within your budget")
    
    # Location
    if lead.location_preference:
        location_lower = lead.location_preference.lower()
        if location_lower in property_obj.city.lower():
            reasons.append(f"Located in {property_obj.city}")
    
    # Property type
    if lead.property_type == property_obj.property_type:
        reasons.append(f"Matches your preference for {property_obj.property_type}")
    
    # Bedrooms
    if lead.bedrooms and property_obj.bedrooms >= lead.bedrooms:
        if property_obj.bedrooms == lead.bedrooms:
            reasons.append(f"Has exactly {property_obj.bedrooms} bedrooms as requested")
        else:
            reasons.append(f"Has {property_obj.bedrooms} bedrooms (more than requested)")
    
    # Bathrooms
    if lead.bathrooms and property_obj.bathrooms >= lead.bathrooms:
        reasons.append(f"Has {property_obj.bathrooms} bathrooms")
    
    return reasons