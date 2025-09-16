"""
Database configuration and models for Property Chatbot AI
"""
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func
from datetime import datetime

from .config import settings

# Database setup
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Models
class Lead(Base):
    __tablename__ = "leads"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    phone = Column(String)
    budget_min = Column(Float)
    budget_max = Column(Float)
    location_preference = Column(String)
    property_type = Column(String)  # apartment, house, condo, etc.
    bedrooms = Column(Integer)
    bathrooms = Column(Integer)
    additional_requirements = Column(Text)
    status = Column(String, default="new")  # new, contacted, qualified, converted
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    interactions = relationship("ChatInteraction", back_populates="lead")
    visits = relationship("PropertyVisit", back_populates="lead")


class Property(Base):
    __tablename__ = "properties"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    description = Column(Text)
    address = Column(String)
    city = Column(String, index=True)
    state = Column(String, index=True)
    zip_code = Column(String)
    price = Column(Float, index=True)
    bedrooms = Column(Integer)
    bathrooms = Column(Float)
    square_feet = Column(Integer)
    property_type = Column(String, index=True)  # apartment, house, condo, etc.
    status = Column(String, default="available")  # available, sold, pending
    images = Column(Text)  # JSON string of image URLs
    features = Column(Text)  # JSON string of features
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    visits = relationship("PropertyVisit", back_populates="property")


class ChatInteraction(Base):
    __tablename__ = "chat_interactions"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    message = Column(Text)
    response = Column(Text)
    intent = Column(String)  # greeting, property_inquiry, schedule_visit, etc.
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    lead = relationship("Lead", back_populates="interactions")


class PropertyVisit(Base):
    __tablename__ = "property_visits"
    
    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    property_id = Column(Integer, ForeignKey("properties.id"))
    scheduled_date = Column(DateTime)
    status = Column(String, default="scheduled")  # scheduled, completed, cancelled
    notes = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    lead = relationship("Lead", back_populates="visits")
    property = relationship("Property", back_populates="visits")