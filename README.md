# Real Estate Explainer - Capstone Project

## Project Title and Purpose

**Real Estate Explainer** is a comprehensive web application designed to demystify real estate terminology and concepts for California residents, investors, and students. The platform provides an interactive, Wikipedia-style learning experience combined with an interactive county map and a property-value scenario simulator (currently driven by placeholder data). It serves as both an educational tool and a practical resource for understanding California's diverse real estate markets.

## Key Features Implemented

### 1. **Dynamic Definition System**
- Wikipedia-style hierarchical knowledge base with no hardcoded pages
- Dynamic containers (Estates, Deeds, Encumbrances, etc.) with nested sub-containers
- 90+ real estate definitions with color-coded badges and categories
- Full CRUD operations through admin panel for easy content management
- Automatic breadcrumb navigation and hierarchical displays

### 2. **Interactive County Simulator**
- SVG-based interactive California county map with collision detection
- Admin-only polygon drawing tool to map county boundaries
- Real-time county tracking and view analytics
- Zoom (0.4x-2x) and pan functionality for precise boundary drawing
- Dynamic county polygon persistence in database

### 3. **Property Value Simulator (placeholder data)**
- Feature-based scenario simulator with 8 adjustable features (mortgage rate, inflation, income, etc.)
- County-specific ranges, baseline values and available dates
- Prediction ranges with percentile values (25th, 75th percentile, mean) and confidence tiers
- All values come from a deterministic placeholder provider (`realestateexplainer/simulation/`); there is no machine learning model at the moment. The provider is the single place to plug a real model into later.

### 4. **User Authentication & Personalization**
- User registration and login system
- Personalized bookmarking and note-taking on definitions
- Learning progress tracking
- User profiles with customizable preferences
- Admin dashboard for content moderation

### 5. **Search & Discovery**
- Live search functionality for definitions
- Definition auto-complete suggestions
- View count tracking for popular content
- Advanced filtering by category and container

## Technologies, Libraries, and Frameworks

### Backend
- **Django 5.2 LTS** - Web framework for Python
- **SQLite** - Database (default, see `project/settings.py`)
- **Gunicorn** - WSGI application server
- **WhiteNoise** - Static file serving
- **python-decouple** - Settings from environment variables / `.env` (`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`)

### Frontend
- HTML5, CSS3, JavaScript
- Bootstrap for responsive UI
- SVG for interactive county mapping
- AJAX for dynamic content loading

### DevOps & Deployment
- Docker & Docker Compose for containerization
- Environment variables via python-decouple

## Project Architecture

### Database Models
1. **Container** - Hierarchical knowledge base sections (parent-child relationships)
2. **Definition** - Individual real estate terms and explanations
3. **CountyPolygon** - SVG polygon data for county boundaries
4. **CountySelection** - User county selection history
5. **User Profile Extensions** - Custom user data and preferences

### Dynamic URL Structure
```
/definitions/                    → All definitions/containers
/definitions/<slug>/             → Individual container detail
/container/<slug>/edit/          → Admin edit interface
/simulator/                      → Interactive county map and price simulator
```

### Key Views
- `definitions()` - Dynamic container list
- `container_detail(slug)` - Universal container rendering
- `edit_container(slug)` - Admin content management
- `simulator()` - County map and simulator interface (data via `simulation.get_provider()`)
- `search_definitions()` - Definition search and filtering


## Installation & Setup

### Prerequisites
- Python 3.10+ (Python 3.13 is used in the Dockerfile)
- Docker & Docker Compose (optional for deployment)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Capstone-RE-repo
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create .env file** (in project root)
   ```
   DEBUG=True
   SECRET_KEY=your-secret-key-here
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

5. **Setup database**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Run development server**
   ```bash
   python manage.py runserver
   ```

   Navigate to `http://localhost:8000`

## Usage Guide

### For Students/Learners
1. Navigate to `/definitions/` to browse all real estate concepts
2. Click on any category (Estates, Deeds, etc.) to explore definitions
3. Bookmark important definitions for later reference
4. Use the search bar to find specific terms
5. Track your learning progress in your profile

### For Admins
1. Access admin panel at `/admin`
2. Add new containers/sections in "Containers" section
3. Add definitions within containers
4. Use the simulator to draw county boundaries
5. Monitor user activity and learning analytics

### Interactive Simulator
1. Navigate to `/simulator/`
2. **County Map**: Click on counties to view details
3. **Drawing Mode**: (Admin only) Draw new county boundaries by clicking points
4. **Price Simulator**: Adjust property features to see (placeholder) price scenarios
5. **County Comparison**: Compare statistics across multiple counties

## File Structure
```
Capstone-RE-repo/
├── manage.py
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── db.sqlite3
├── project/                    
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── realestateexplainer/         
    ├── models.py                
    ├── views.py                 
    ├── urls.py                   
    ├── forms.py                 
    ├── admin.py                   
    ├── simulation/                # Simulator data layer (placeholder provider)
    │   ├── base.py                # SimulationProvider interface
    │   └── mock.py                # Deterministic placeholder data
    ├── tests.py
    ├── static/
    │   ├── css/
    │   │   └── styles.css
    │   └── js/
    │       ├── definition-autocomplete.js
    │       └── live-search.js
    ├── templates/
    │   ├── base.html
    │   ├── definitions.html
    │   ├── simulator.html
    │   ├── admin/                 
    │   ├── auth/                  
    │   ├── containers/            
    │   └── definitions/           
    └── migrations/                
```

---


