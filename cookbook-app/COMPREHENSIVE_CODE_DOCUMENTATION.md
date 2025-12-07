# Comprehensive Cookbook Application Code Documentation

## Table of Contents
1. [Application Overview](#application-overview)
2. [Backend (app.py)](#backend-apppy)
3. [Frontend Templates](#frontend-templates)
4. [Styling (CSS)](#styling-css)
5. [Client-Side JavaScript](#client-side-javascript)
6. [Database Schema](#database-schema)
7. [File Structure](#file-structure)

## Application Overview

The Cookbook Application is a web-based platform built with Flask (Python) that allows users to share, discover, and manage recipes. The application features user authentication, recipe uploads with image cropping, commenting systems, voting mechanisms, and personalized user profiles.

### Core Technologies
- **Backend**: Flask (Python web framework)
- **Database**: SQLite with manual schema management
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Templating**: Jinja2
- **File Upload**: Werkzeug with custom image cropping
- **Authentication**: Session-based with SHA256 password hashing

---

## Backend (app.py)

### Flask Application Setup
```python
app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = 'cookbook-nea-temporary-placeholder-key-i-guess'
```
- Creates Flask application instance
- Sets static files directory for CSS, JS, images
- Sets templates directory for HTML files
- Secret key enables session management

### File Upload Configuration
```python
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
```
- Upload folder set to `static/uploads` for web accessibility
- Image file types restricted to common formats
- Maximum file size limited to 4MB
- Automatically creates upload directory if missing

### Database Schema Management

#### `ensure_schema()` Function
This function creates and maintains the database schema:

**Users Table**:
- `id`: Primary key auto-increment
- `name`: User's display name
- `age`: User's age (minimum 16 for registration)
- `email`: Unique identifier for login
- `occupation`: User's job status
- `dish_choice`: Preferred cooking category
- `diets`: Dietary restrictions/preferences (comma-separated)
- `bio`: User profile description
- `password_hash`: SHA256 hashed password
- `is_admin`: Admin privileges flag
- `profile_pic_filename`: Profile image filename
- `banner_color`: Customizable profile banner color
- `created_at`: Account creation timestamp

**Recipes Table**:
- `id`: Primary key auto-increment
- `user_id`: Foreign key to users table
- `recipe_name`: Recipe title
- `recipe_type`: Category (Starter, Main, Sides, Dessert)
- `ingredients`: JSON-encoded list of ingredients
- `prep_time`: Preparation time in minutes
- `instructions`: Step-by-step cooking instructions
- `image_filename`: Recipe image filename
- `description`: AI-generated description
- `rating`: Vote-based score (sum of likes/dislikes)
- `created_at`: Recipe creation timestamp

**Recipe Votes Table**:
- `id`: Primary key auto-increment
- `user_id`: Voter foreign key
- `recipe_id`: Recipe foreign key
- `vote`: Vote value (1 for like, -1 for dislike)
- Unique constraint prevents duplicate votes

**Comments Table**:
- `id`: Primary key auto-increment
- `user_id`: Commenter foreign key
- `recipe_id`: Recipe foreign key
- `rating`: Star rating (1-5)
- `comment`: Comment text
- `parent_comment_id`: For nested replies
- `created_at`: Comment timestamp

**Comment Votes Table**:
- `id`: Primary key auto-increment
- `user_id`: Voter foreign key
- `comment_id`: Comment foreign key
- `vote`: Vote value (1 for like, -1 for dislike)
- `created_at`: Vote timestamp

### AI Description Generator

#### `generate_description()` Function
```python
def generate_description(recipe_name, ingredients, recipe_type, prep_time):
```
This function creates engaging recipe descriptions using:
- **Intro variations**: Different opening statements based on recipe name and type
- **Body descriptions**: Varied middle sections about flavor and experience
- **Time categorization**: Quick (≤15 min), moderate (≤45 min), or slow (>45 min)
- **Ingredient highlights**: Features first 3 ingredients if available
- **Random selection**: Combines elements randomly for unique descriptions

### Route Handlers

#### Authentication Routes

**Home Route (`/`)**:
- Displays top 3 highest-rated recipes
- Serves as landing page for both guests and authenticated users
- Shows personalized greeting for logged-in users

**Register Route (`/register`)**:
- GET: Displays registration form
- POST: Processes new user registration
  - Validates required fields (name, age, email, password)
  - Enforces minimum age of 16
  - Hashes password with SHA256
  - Handles email uniqueness constraint
  - Stores user preferences and dietary information

**Login Route (`/login`)**:
- GET: Displays login form
- POST: Authenticates user credentials
  - Hashes submitted password and compares with stored hash
  - Creates session variables on successful login
  - Redirects to home page on success

**Logout Route (`/logout`)**:
- Clears all session data
- Redirects to home page

#### Recipe Management Routes

**Upload Recipe Routes (`/recipe-upload`, `/upload-recipe`)**:
- Both routes point to same handler for flexibility
- Requires user authentication
- Processes structured ingredient input (amount, unit, name)
- Handles optional image upload with secure filename generation
- Generates AI description automatically
- Stores ingredients as JSON array

**Discover Route (`/discover`)**:
- Lists all recipes in reverse chronological order
- Joins recipes with user data to show author information
- Displays recipe cards with images, prep time, and ratings

**Recipe Detail Route (`/recipe/<int:recipe_id>`)**:
- Shows complete recipe information
- Displays ingredients list, instructions, and preparation time
- Shows comments and nested replies
- Implements voting system for recipes
- Handles user vote status display

#### Comment System Routes

**Add Comment Route (`/add-comment/<int:recipe_id>`)**:
- Requires authentication
- Handles both top-level comments (with star ratings) and replies
- Top-level comments require star rating (1-5)
- Replies inherit context without rating requirement
- Supports nested comment structure

**Delete Comment Route (`/delete-comment/<int:comment_id>`)**:
- Requires authentication
- Users can only delete their own comments
- Removes comment from database
- Redirects back to recipe page

**Vote Comment Route (`/vote-comment/<int:comment_id>`)**:
- Requires authentication
- Allows like/dislike voting on comments
- Prevents duplicate votes (updates existing vote)
- Allows vote removal by clicking same option

#### Recipe Voting Routes

**Vote Recipe Route (`/recipe/<int:recipe_id>/vote/<action>`)**:
- Actions: "up" (like) or "down" (dislike)
- Updates recipe rating by adding/subtracting vote values
- Handles vote changes and vote removal
- Maintains vote history per user

#### User Profile Routes

**My Kitchen Route (`/my-kitchen`)**:
- Requires authentication
- Displays user's profile information and recipes
- Shows customizable banner color and profile picture
- Lists user's recipes with management options

**View Kitchen Route (`/kitchen/<int:user_id>`)**:
- Public view of another user's profile
- Shows user information and their recipes
- Read-only interface for browsing other users

**Profile Management Routes**:
- `/upload_profile_pic`: Handles profile picture uploads
- `/update_bio`: Updates user biography
- `/update_banner_color`: Changes profile banner color

#### Recipe Management Routes

**Edit Recipe Route (`/edit-recipe/<int:recipe_id>`)**:
- Requires authentication and ownership
- Pre-populates form with existing recipe data
- Handles ingredient parsing for editing
- Maintains same structure as upload form

**Update Recipe Route (`/update-recipe/<int:recipe_id>`)**:
- Processes recipe modifications
- Validates ownership before updating
- Handles optional image replacement
- Updates all recipe fields

**Delete Recipe Route (`/delete-recipe/<int:recipe_id>`)**:
- Requires authentication and ownership
- Removes recipe and associated data
- Deletes uploaded image file
- Cascades to remove comments and votes

#### Utility Routes

**Generate Description Route (`/generate-description`)**:
- AJAX endpoint for AI description generation
- Returns JSON response with generated description
- Used by frontend forms for dynamic content

**Surprise Me Route (`/surprise-me`)**:
- Selects random recipe from database
- Redirects to recipe detail page
- Provides discovery feature

**Admin Routes**:
- `/admin/clear-recipes`: Admin-only route to clear all recipes
- Requires admin flag in user account

---

## Frontend Templates

### Template Structure
All templates follow consistent structure:
1. HTML5 doctype declaration
2. Meta tags for responsive design
3. Page-specific title using Jinja2
4. CSS imports (page-specific + navigation)
5. Google Fonts integration
6. Semantic HTML structure
7. Footer with contact information

### Template Files

#### `home.html`
**Purpose**: Landing page and main dashboard

**Key Elements**:
- Hero section with logo and welcome message
- Conditional greeting based on login status
- Top picks section showing highest-rated recipes
- Mission statement explaining application purpose
- Floating action button for quick kitchen access

**Jinja2 Features**:
- `{{ session.get('user_name') }}`: Displays username if logged in
- `{% for recipe in top_recipes %}`: Iterates through featured recipes
- `{{ url_for() }}`: Generates proper Flask routes

#### `login.html` & `register.html`
**Purpose**: User authentication forms

**Key Elements**:
- Clean form design with proper validation
- Visual feedback for form states
- Responsive layout for mobile devices

**Form Fields**:
- **Login**: Email and password
- **Register**: Complete profile information including:
  - Personal details (name, age, email, password)
  - Occupation selection
  - Cooking preferences
  - Dietary restrictions (multiple selection)
  - Biography textarea

#### `recipe-upload.html`
**Purpose**: Recipe creation and editing interface

**Key Elements**:
- Dynamic ingredient input system
- Recipe type selection (radio buttons)
- Preparation time input
- Instructions textarea
- Optional image upload with cropping
- AI description generation button

**Dynamic Features**:
- JavaScript-powered ingredient row addition/removal
- Real-time form validation
- Image cropping interface integration
- AJAX description generation

#### `discover.html`
**Purpose**: Recipe browsing and discovery

**Key Elements**:
- Grid layout for recipe cards
- Recipe preview with image, name, type, and rating
- Author information display
- Responsive card layout

**Template Logic**:
- Iterates through all recipes from database
- Displays placeholder image if none uploaded
- Links to individual recipe pages

#### `recipe.html`
**Purpose**: Individual recipe display

**Key Elements**:
- Complete recipe information display
- Voting system (Love It/Not For Me buttons)
- Comments and replies system
- Interactive rating stars
- User profile integration

**Complex Features**:
- Nested comment threading
- Real-time vote status updates
- Comment voting system
- Reply functionality
- Author identification badges

#### `my-kitchen.html`
**Purpose**: Personal profile management

**Key Elements**:
- Customizable banner with color picker
- Profile picture upload
- Biography editing
- Recipe management (edit/delete)
- Personal recipe gallery

**Interactive Features**:
- Color picker for banner customization
- Profile picture cropping
- Inline bio editing
- Recipe management buttons

#### `view-kitchen.html`
**Purpose**: Public profile viewing

**Key Elements**:
- Read-only profile display
- User's recipe collection
- Public information only
- Navigation to recipe details

#### `edit-recipe.html`
**Purpose**: Recipe modification interface

**Key Elements**:
- Pre-populated form fields
- Ingredient editing with existing data
- Image replacement option
- Form validation

#### `forum.html`
**Purpose**: Future community features placeholder

**Key Elements**:
- Coming soon message
- Consistent navigation
- Placeholder for forum functionality

---

## Styling (CSS)

### CSS Architecture
The application uses a modular CSS approach with:
- Global variables for consistent theming
- Component-specific stylesheets
- Shared navigation styles
- Responsive design principles

### Color Scheme & Design Tokens
```css
:root {
  --bg: #FBF1DE;        /* Warm beige background */
  --text: #333333;      /* Dark text for readability */
  --brand-1: #2C6E49;   /* Primary green (dark) */
  --brand-2: #437A46;   /* Secondary green (lighter) */
  --card: #6A8D5A;      /* Card background green */
  --white: #FFFFFF;     /* Pure white for contrast */
}
```

### Main Stylesheets

#### `styles.css`
**Purpose**: Global styles and home page specific styling

**Key Components**:
- CSS reset and base typography
- Hero section with flexible layout
- Card components for recipe display
- Form styling for authentication
- Mission section with content card
- Floating action button (FAB)
- Footer styling

**Notable Features**:
- Responsive flexbox layouts
- Hover animations for interactive elements
- Consistent spacing using rem units
- Mobile-first responsive design

#### `navigation.css`
**Purpose**: Shared navigation styles across all pages

**Key Components**:
- Fixed header with flexbox layout
- Logo positioning and sizing
- Navigation links with hover effects
- Welcome message styling for authenticated users
- Underline animation on hover

**Navigation Structure**:
- Logo on left side
- Navigation links spread across right side
- Conditional content based on authentication status
- Responsive behavior for different screen sizes

#### `styles-kitchen.css`
**Purpose**: Profile page styling (my-kitchen and view-kitchen)

**Key Components**:
- Customizable banner with dynamic color support
- Profile picture display and upload interface
- Recipe card gallery with scrapbook aesthetic
- Interactive elements for profile management
- Bio editing interface

**Unique Features**:
- Dynamic banner color changing
- Scrapbook-style recipe cards with rotation effects
- Hover animations for cards
- Color picker integration
- Profile picture cropping support

#### `styles-recipe.css`
**Purpose**: Individual recipe page styling

**Key Components**:
- Two-column layout (content + sidebar)
- Voting buttons with satisfaction animations
- Comments system styling
- Star rating displays
- Reply threading visual hierarchy

**Interactive Features**:
- Animated voting buttons with ripple effects
- Floating heart animations for positive votes
- Comment hover effects
- Nested reply indentation
- User avatar displays

#### `styles-upload-recipe.css`
**Purpose**: Recipe creation and editing forms

**Key Components**:
- Gradient header design
- Form field styling with focus states
- Dynamic ingredient input rows
- AI description generation button
- File upload interface

**Form Features**:
- Structured ingredient inputs (amount, unit, name)
- Add/remove ingredient functionality
- Rich text areas for instructions
- Image preview and cropping
- Progress indicators

#### `styles-discover.css`
**Purpose**: Recipe discovery page

**Key Components**:
- Grid layout for recipe cards
- Hover effects for interactivity
- Responsive card sizing
- Clean typography
- Filter and search capabilities

---

## Client-Side JavaScript

### JavaScript Architecture
The application uses vanilla JavaScript with a modular approach:
- Main script for global functionality
- Specialized scripts for image cropping
- Form enhancement and validation
- Dynamic UI updates

### JavaScript Files

#### `script.js`
**Purpose**: Core JavaScript functionality

**Key Features**:
- Intersection Observer for fade-in animations
- Mobile navigation toggle functionality
- Scroll-based animations
- Global event handling

**Main Functions**:
```javascript
document.addEventListener('DOMContentLoaded', function () {
  // Fade-in animation observer
  const faders = document.querySelectorAll('.fade-in');
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
      }
    });
  }, { threshold: 0.1 });
```

#### `cropper.js`
**Purpose**: Image cropping functionality

**Key Features**:
- Custom image cropping implementation
- Aspect ratio constraints
- Mouse/touch interaction handling
- Canvas-based image processing

**ImageCropper Class**:
```javascript
class ImageCropper {
  constructor(container, options = {}) {
    this.container = container;
    this.options = {
      aspectRatio: options.aspectRatio || 1,
      viewMode: options.viewMode || 1,
      // ... other options
    };
  }
```

**Functionality**:
- Creates overlay for cropping interface
- Handles mouse events for drag and resize
- Provides crop box with visual handles
- Exports cropped image as canvas/blob

#### `crop-interface.js`
**Purpose**: Cropping interface integration

**Key Features**:
- Modal dialog for cropping
- File input enhancement
- Upload handler integration
- User experience improvements

**CropInterface Class**:
```javascript
class CropInterface {
  constructor() {
    this.cropper = null;
    this.currentFile = null;
    this.cropModal = null;
  }
```

**Integration Features**:
- Automatic modal creation
- File reader integration
- Cropped file generation
- Upload callback handling

### Page-Specific JavaScript

#### Recipe Upload Page
**Features**:
- Dynamic ingredient row management
- AI description generation
- Form validation
- Image cropping integration

**Ingredient Management**:
```javascript
function createIngredientRow() {
  const row = document.createElement('div');
  row.className = 'ingredient-row';
  // Create input fields for amount, unit, name
  // Add remove button functionality
}
```

#### Recipe Detail Page
**Features**:
- Voting animations
- Comment management
- Reply functionality
- Real-time UI updates

**Vote Animations**:
```javascript
function createLoveEffect() {
  // Creates floating hearts animation
  for (let i = 0; i < 5; i++) {
    setTimeout(() => {
      const heart = document.createElement('div');
      heart.innerHTML = '💖';
      // Animate floating effect
    }, i * 100);
  }
}
```

#### Profile Management
**Features**:
- Banner color picker
- Bio editing
- Profile picture upload
- Recipe management

**Color Picker Integration**:
```javascript
function updateBannerPreview(color) {
  document.getElementById('banner-color-hex').value = color;
  const banner = document.getElementById('banner-header');
  banner.style.setProperty('background-color', color, 'important');
}
```

---

## Database Schema

### Schema Design Principles
- Relational design with foreign key constraints
- Normalized structure to reduce redundancy
- Audit trails with timestamp fields
- Flexible JSON storage for complex data

### Table Relationships

**Users (1) → Recipes (Many)**:
- Users can create multiple recipes
- Recipe ownership tracked via user_id

**Users (1) → Comments (Many)**:
- Users can comment on multiple recipes
- Comment authorship tracked via user_id

**Recipes (1) → Comments (Many)**:
- Each recipe can have multiple comments
- Comments linked via recipe_id

**Comments (1) → Comments (Many)**:
- Support for nested replies
- Self-referencing via parent_comment_id

**Users + Recipes → Recipe Votes (Many-to-Many)**:
- Users can vote on multiple recipes
- Unique constraint prevents duplicate votes

**Users + Comments → Comment Votes (Many-to-Many)**:
- Users can vote on multiple comments
- Like/dislike system for comment quality

### Data Types and Constraints

**Text Fields**:
- `TEXT` for variable-length content
- `VARCHAR` equivalents for names and emails
- `JSON` storage for structured data (ingredients)

**Numeric Fields**:
- `INTEGER` for IDs, ratings, and time values
- `AUTOINCREMENT` primary keys
- Range constraints on ratings (1-5 for stars, ±1 for votes)

**Temporal Fields**:
- `DATETIME` with `DEFAULT CURRENT_TIMESTAMP`
- Automatic tracking of creation times
- Consistent timestamp format across tables

**File References**:
- Filename storage as `TEXT`
- No direct file storage in database
- File existence validation in application logic

### Database Evolution

**Schema Migrations**:
```python
try:
    cur.execute("ALTER TABLE comments ADD COLUMN parent_comment_id INTEGER")
except sqlite3.OperationalError:
    pass
```

**Backward Compatibility**:
- Graceful handling of schema changes
- Default values for new columns
- Non-breaking additions only

---

## File Structure

### Project Organization
```
cookbook-app/
├── app.py                 # Main Flask application
├── cookbook.db           # SQLite database file
├── static/               # Static assets
│   ├── styles.css        # Global styles
│   ├── navigation.css    # Navigation styles
│   ├── styles-*.css      # Page-specific styles
│   ├── script.js         # Core JavaScript
│   ├── cropper.js        # Image cropping
│   ├── crop-interface.js # Cropping UI
│   ├── logos/            # Application logos
│   ├── images/           # Static images
│   └── uploads/          # User-uploaded files
├── templates/            # Jinja2 templates
│   ├── home.html         # Landing page
│   ├── login.html        # Authentication
│   ├── register.html     # User registration
│   ├── discover.html     # Recipe browsing
│   ├── recipe.html       # Recipe details
│   ├── recipe-upload.html # Recipe creation
│   ├── my-kitchen.html   # Profile management
│   ├── view-kitchen.html # Public profiles
│   ├── edit-recipe.html  # Recipe editing
│   └── forum.html        # Future features
└── __pycache__/          # Python bytecode cache
```

### Asset Management

**Static Files**:
- CSS files organized by functionality
- JavaScript modules for specific features
- Image assets in organized subdirectories
- User uploads segregated in uploads folder

**Template Organization**:
- One template per major page/feature
- Consistent naming convention
- Shared components via Jinja2 inheritance
- Clear separation of concerns

**Upload Handling**:
- Secure filename generation with UUIDs
- File type validation
- Size limitations
- Organized storage structure

---

## Security Considerations

### Authentication Security
- Password hashing using SHA256
- Session-based authentication
- Secure session key (should be randomized in production)
- Login state validation on protected routes

### File Upload Security
- File type whitelist (images only)
- Filename sanitization
- Size limitations (4MB max)
- Upload directory outside web root consideration

### SQL Injection Prevention
- Parameterized queries throughout application
- No dynamic SQL construction
- Proper escaping of user input

### Cross-Site Scripting (XSS) Protection
- Jinja2 automatic escaping
- No direct HTML insertion from user input
- Proper output encoding

### Access Control
- Route-level authentication checks
- Ownership validation for user-generated content
- Admin privilege separation
- Session validation on sensitive operations

---

## Performance Considerations

### Database Optimization
- Efficient queries with proper JOINs
- Minimal data retrieval for list views
- Indexed fields for common lookups
- Connection management and cleanup

### Frontend Performance
- CSS and JavaScript minification potential
- Image optimization for uploads
- Responsive images with proper sizing
- Minimal DOM manipulation

### Caching Strategies
- Static file caching via web server
- Session data optimization
- Database query result caching potential
- CDN integration for static assets

---

This documentation provides a comprehensive overview of every component in the Cookbook application, from backend database design to frontend user interactions. Each section explains the purpose, implementation, and relationships between different parts of the codebase, making it easier for developers to understand, maintain, and extend the application.
