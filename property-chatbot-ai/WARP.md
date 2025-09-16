# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Development Commands

### Backend Development (Python/FastAPI)
```powershell
# Install Python dependencies
pip install -r requirements.txt

# Run development server
cd backend && python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Run single test
cd backend && python -m pytest tests/test_specific_file.py::test_function_name -v

# Run all tests
cd backend && python -m pytest tests/ -v

# Format code
cd backend && black .

# Lint code
cd backend && flake8 .
```

### Full Stack Development (Node.js scripts)
```powershell
# Install Node.js dependencies (for orchestration)
npm install

# Run both backend and frontend in development
npm run dev

# Build entire application
npm run build

# Run all tests (backend and frontend)
npm run test

# Lint all code
npm run lint
```

### Database Management
```powershell
# Create migration (when models change)
cd backend && alembic revision --autogenerate -m "Description of changes"

# Apply migrations
cd backend && alembic upgrade head

# Load sample property data
cd backend && python -c "from database import load_sample_data; load_sample_data()"
```

## Architecture Overview

### High-Level Architecture
This is a hybrid real estate chatbot application that combines structured lead capture with AI-powered property recommendations. The system follows a microservices-inspired architecture with clear separation between API backend and frontend interfaces.

### Core Components

**Backend (FastAPI)**
- **`backend/main.py`**: Main FastAPI application with CORS configuration and router registration
- **`backend/config.py`**: Centralized settings management using Pydantic BaseSettings
- **`backend/database.py`**: SQLAlchemy models and database session management

**API Routers** (in `backend/routers/`)
- **`chatbot.py`**: AI-powered chat interactions with intent classification and OpenAI integration
- **`leads.py`**: Lead management including creation, updates, and comprehensive summaries
- **`properties.py`**: Property CRUD operations and intelligent recommendation engine
- **`__init__.py`**: Router package initialization

**Data Models**
- **Lead**: Customer information with preferences and status tracking
- **Property**: Real estate listings with features and status management  
- **ChatInteraction**: Conversation history with intent classification
- **PropertyVisit**: Scheduled visits linking leads to properties

### AI Integration Architecture
The chatbot uses a two-tier approach:
1. **Intent Classification**: Rule-based keyword matching for common intents (greeting, property_inquiry, schedule_visit, etc.)
2. **Response Generation**: OpenAI GPT-3.5-turbo for natural language responses with fallback to template responses

### Database Design
Uses PostgreSQL with SQLAlchemy ORM:
- **Relationships**: Leads have one-to-many relationships with ChatInteractions and PropertyVisits
- **JSON Storage**: Property images and features stored as JSON strings for flexible schema
- **Timestamps**: All models include created_at/updated_at for audit trails

### Property Recommendation System
Sophisticated matching algorithm in `properties.py`:
- **Weighted Scoring**: Budget (30%), Location (25%), Property Type (20%), Bedrooms (15%), Bathrooms (10%)
- **Fuzzy Matching**: Location preferences match against city/state using case-insensitive partial matches
- **Match Reasons**: Explainable recommendations with specific reasons why properties match lead preferences

## Development Patterns

### Environment Configuration
- Copy `.env.example` to `.env` and configure all required variables
- Database URL format: `postgresql://username:password@localhost:5432/property_chatbot`
- OpenAI API key required for AI responses (fallback responses available)

### Testing Strategy
- Use pytest for backend testing with async support
- Test database operations with isolated transactions
- Mock external API calls (OpenAI, SendGrid) in tests

### Code Style
- Backend: Follow PEP 8 with Black formatting and Flake8 linting
- Use type hints throughout Python code
- Pydantic models for request/response validation

### Database Migrations
- Use Alembic for schema migrations
- Always create migrations for model changes before deployment
- Test migrations against sample data

### API Design
- RESTful endpoints with consistent response formats
- Use HTTP status codes appropriately
- Include comprehensive error handling with descriptive messages
- Implement pagination for list endpoints

## Technology Stack Context

### Backend Stack
- **FastAPI**: Modern async web framework with automatic OpenAPI documentation
- **SQLAlchemy**: ORM with declarative base and async session support
- **Pydantic**: Data validation and settings management
- **OpenAI**: GPT-3.5-turbo for natural language processing
- **Celery + Redis**: Background task processing for email automation
- **SendGrid**: Email service for automated communications

### Development Dependencies
- **Black**: Code formatter for consistent style
- **Flake8**: Linting for code quality
- **pytest**: Testing framework with async support
- **pre-commit**: Git hooks for automated quality checks

### Infrastructure
- **PostgreSQL**: Primary database for structured data
- **Redis**: Session storage and Celery message broker
- **Docker**: Containerization for consistent deployment

## Project-Specific Notes

### Lead Management
- Leads progress through status pipeline: new → contacted → qualified → converted
- Budget ranges are optional but improve recommendation accuracy
- Location preferences support partial matching for flexible user input

### Property Data
- Sample data available in `data/sample/properties.json`
- Images and features stored as JSON arrays for flexible schema
- Property status: available, sold, pending
- Support for multiple property types: apartment, house, condo, townhouse

### Chatbot Behavior
- Intent classification drives response selection
- Conversation history preserved per lead for context
- Suggestions provided based on detected intent
- Graceful degradation when OpenAI API unavailable

### Development Workflow
1. Set up environment variables from `.env.example`
2. Install dependencies with `pip install -r requirements.txt`
3. Run database migrations with Alembic
4. Load sample data for testing
5. Use `npm run dev` for full stack development
6. Test individual components before integration