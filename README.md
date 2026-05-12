# Real Estate Explainer - Capstone Project

## Project Title and Purpose

**Real Estate Explainer** is a comprehensive web application designed to demystify real estate terminology and concepts for California residents, investors, and students. The platform provides an interactive, Wikipedia-style learning experience combined with data-driven house price predictions and county-level real estate analysis. It serves as both an educational tool and a practical resource for understanding California's diverse real estate markets.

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

### 3. **ML-Powered House Price Prediction**
- Scikit-learn Ridge regression model trained on real estate data
- Feature-based house price simulator with 11+ simulatable features
- County-specific price analysis and historical trend visualization
- Prediction ranges with percentile calculations (25th, 75th percentile, mean)
- Real-time model loading and inference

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
- **Django 4.2.0** - Web framework for Python
- **Django REST Framework 3.14.0** - RESTful API development
- **PostgreSQL** - Database with psycopg2-binary driver
- **Gunicorn 20.1.0** - WSGI application server
- **WhiteNoise 6.4.0** - Static file serving

### Machine Learning & Data Processing
- **Scikit-learn 1.2.0** - Machine learning algorithms and regression models
- **Pandas 2.0.0** - Data manipulation and analysis
- **NumPy 1.23.5** - Numerical computing

### Frontend
- HTML5, CSS3, JavaScript
- Bootstrap for responsive UI
- SVG for interactive county mapping
- AJAX for dynamic content loading

### DevOps & Deployment
- Docker & Docker Compose for containerization
- environment variables via python-decouple
- Pillow for image processing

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
- `simulator()` - County polygon and ML simulator interface
- `search_definitions()` - Definition search and filtering

## Challenges Faced and Solutions

### Challenge 1: Hardcoded Pages to Dynamic System
**Problem**: Initial implementation had 100+ hardcoded URL patterns and view functions, making it unmaintainable and difficult to add new content.

**Solution**: 
- Implemented dynamic URL routing using slug-based lookups
- Created universal container_detail view for any definition section
- Built database-driven navigation with hierarchical relationships
- Result: Adding new content now requires only database entries, no code changes

### Challenge 2: County Polygon Management
**Problem**: Interactive SVG polygon drawing with collision detection was complex; county data persistence and retrieval had inconsistencies.

**Solution**:
- Implemented client-side collision detection using SVG point geometry
- Created CountyPolygon model for persistence
- Added trim() and validation to prevent whitespace-related bugs
- Dynamically populated county dropdown from multiple sources (DB, ML model, defaults)
- Result: Smooth admin experience with robust data integrity

### Challenge 3: ML Model Integration
**Problem**: Integrating scikit-learn model with Django required careful memory management (singleton pattern) and handling missing dependencies.

**Solution**:
- Implemented singleton pattern for HousePricePredictor class
- Graceful fallback when ML dependencies unavailable
- Lazy loading of model at runtime
- Encapsulated ML logic in separate module for modularity
- Result: Robust integration without compromising app stability if model unavailable

### Challenge 4: User Progress Tracking
**Problem**: Tracking which definitions users have seen and managing bookmarks without cluttering the database.

**Solution**:
- Created UnseenDefinition model for efficient "new content" tracking
- Implemented batch view count updates
- Optimized queries with select_related and prefetch_related
- Result: Efficient tracking without performance degradation

### Challenge 5: Color-Coded Badge System
**Problem**: Ensuring consistent visual hierarchy across nested containers with inheritance rules.

**Solution**:
- Implemented get_display_color() method with inheritance logic
- Child containers inherit parent colors unless explicitly overridden
- Color choices stored as CONSTANT_CHOICES for consistency
- Result: Flexible yet maintainable visual system


## Installation & Setup

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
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
   DATABASE_URL=postgresql://user:password@localhost:5432/real_estate_db
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```

5. **Setup database**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

6. **Load initial definitions** (optional)
   ```bash
   python manage.py shell < load_definitions.py
   ```

7. **Run development server**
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
4. **Price Predictor**: Adjust property features to see price predictions
5. **County Comparison**: Compare statistics across multiple counties

## File Structure
```
Capstone-RE-repo/
├── manage.py
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
├── db.sqlite3
├── Model/
│   ├── ml/
│   │   ├── predictor.py
│   │   └── train_simple.py  
│   └── ModelData/
│       └── model_data_complete.csv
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


