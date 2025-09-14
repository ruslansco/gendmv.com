# GenDMV Django SaaS - AI Developer Instructions

## 1. Project Overview & Architecture

This is a **product-first Django SaaS platform** for automated website generation and deployment. The architecture follows Django conventions with a focus on subscription management, automated workflows, and a multi-step project creation wizard.

### Core Application Structure
- **Main app name**: `gendmv/` - Contains all core business logic, models, views, and services.
- **Configuration**: `conf/` - Django settings, URL routing, and environment variables.
- **Frontend Stack**: `theme/` - Tailwind CSS with Alpine.js components for a lightweight, dynamic UI.

### Key Business Models
The core of the data model is the relationship between users, their subscriptions, and the websites they create:
- `User` (Custom AbstractUser) → `UserSubscription` → `Project` → `ProjectFeatureSelection`
- `Project` also relates to `ProjectType`, `Template`, and `Features`.

**Critical Patterns**:
- All major models inherit from `TimestampAbstract` (uuid, created_date, updated_date).
- UUID primary keys are used throughout.
- JSON fields are used to store dynamic metadata (e.g., pricing, feature configs).
- Custom managers provide business-specific queries (`User.objects.active_subscribers()`).


## 2. Development & Deployment Workflows

### Virtual Environment (REQUIRED)
Always activate the virtual environment before running any commands:
```bash
source venv/bin/activate
```

### Running the Application
```bash
# Start Django server
python manage.py runserver

# Start Tailwind CSS compilation (REQUIRED for UI)
python manage.py tailwind start

# Start Celery worker for background tasks
celery -A gendmv worker -l info
```

### Critical Management Commands (Core Business Logic)
These commands are essential for platform setup and maintenance:

```bash
# Setup initial data (run this for new installations)
# Creates default features, templates, plans, and other static data
python manage.py run_command create_features create_project_types create_groups create_template_categories create_templates assign_recommended_templates update_domain_pricing

# Generate a website (the core business function)
# Takes a project's UUID and triggers the site generation process
python manage.py generate_website <project_uuid>

# Health monitoring and maintenance
python manage.py system_health_check  # Checks status of key services
python manage.py project_health_check  # Checks status of all live projects

# Subscription monitoring
python manage.py monitor_subscriptions  # Track subscription renewals and payments
```

## 3. Core Project Patterns

### The Multi-Step Project Creation Wizard
Projects are created through a **6-step wizard** (`views.py:1400-2000`):
1. Project type selection
2. Organization details  
3. Feature selection & pricing
4. Template selection
5. Payment processing (Stripe)
6. Order confirmation

**Key pattern**: Each step uses `_handle_step_X()` functions that validate, save partial data, and update `project.current_step` and `project.completed_steps`.

### Subscription & Pricing Architecture
- **Tiered plans**: Starter ($9), Pro ($19), E-Commerce ($49)
- **Hybrid pricing**: A mix of one-time and recurring costs based on selected features.
- **Usage tracking**: `FeatureUsage` model tracks consumption against plan limits
- **Business services**: `business_services.py` contains `UsageTrackingService`, `SubscriptionBillingService`, `FeatureSelectionService`

### Group-Based Authorization Pattern
Uses Django groups extensively with custom decorator:
```python
@group_required('admin', 'support', 'enterprise', 'pro', 'basic', 'free')
def some_view(request):
    # View logic
```

**Groups**: `admin`, `support`, `enterprise`, `pro`, `basic`, `free`

### Stripe Integration Patterns
- **Webhook handling**: `views.py:3200+` with comprehensive event processing
- **Payment flows**: Logic supports both one-time charges and recurring subscription billing
- **Transaction tracking**: `PaymentTransaction` model manages all transaction data and statuses

### Frontend Data Flow
- **JSON-heavy**: Most forms submit JSON to API endpoints
- **Dynamic choices**: Backend serializes model data to JSON for frontend consumption
- **Pattern**: `utils.get_existing_*()` functions transform DB queries to frontend-ready JSON

## 4. Service Layer Architecture

### Business Services (`business_services.py`)
- **UsageTrackingService**: Monitor feature consumption against limits
- **FeatureSelectionService**: Smart feature recommendations and pricing
- **SubscriptionBillingService**: Handle monthly billing calculations
- **PlanUpgradeService**: Manage subscription changes

### Utility Services
- **Email service**: `email_service.py` with template-based sending
- **API calls**: `api_calls.py` for external integrations (domain checking, etc.)
- **Validation**: `validator.py` with user-tier-specific limits

### Background Tasks (Celery)
Located in `tasks.py`:
- Email sending (verification, notifications)
- Domain availability checking
- Location detection via GeoIP2
- Website generation (triggers Django management command)

### Website Generation Process
The core business function that generates static websites:
1. **Trigger**: `python manage.py generate_website <project_uuid>`
2. **Process**: Copies template files, injects dynamic content, generates HTML
3. **Output**: Static files in `media/projects/<uuid>/` with live URLs
4. **Status tracking**: Updates `project.generation_status` and `completion_progress`
5. **File structure**: Creates index.html, styles.css, and other assets based on template

## 5. Key Development Practices

### Adding New Features
1. Create model in `models.py` with proper relationships
2. Add business logic to appropriate service class
3. Create forms in `forms.py` following validation patterns
4. Implement views with proper group authorization
5. Add management commands if needed for setup/maintenance

### Working with Forms
- **Step forms**: `Step1Form`, `Step2Form`, etc. for project creation wizard
- **Validation patterns**: Use `RecaptchaFormMixin` for public forms  
- **Owner injection**: Forms accept `owner` parameter for user-scoped creation
- **JSON submission**: Most forms process JSON data via AJAX endpoints
- **Form validation**: Comprehensive server-side validation with client-side feedback

### API & View Patterns
- **Group authorization**: All views use `@group_required()` decorator
- **JSON responses**: Standard format with `success`, `error`, and data fields
- **Error handling**: Comprehensive try-catch with specific error types
- **User scoping**: Always filter queries by `owner=request.user` for security

### Database Migrations
Models are extensive (2400+ lines). When modifying:
1. Always use `makemigrations` and review generated migrations
2. Consider data migrations for complex changes
3. Test with existing project data

### Testing Approach
- Use admin dashboard (`/administration/dashboard/`) for system monitoring
- Management commands include `--dry-run` options
- Health check commands provide system status

## 6. Integration Points

### External Services
- **Stripe**: Payment processing with webhook validation
- **OpenAI**: AI chat functionality (usage-limited by subscription tier)
- **GeoIP2**: Location detection for analytics
- **Domain APIs**: Real-time domain availability checking

### Frontend Stack & UI/UX Standards
- **Tailwind CSS**: Utility-first styling with custom design system (requires compilation via django-tailwind package)
- **Alpine.js**: Lightweight reactive components for dynamic interactions
- **JSON APIs**: Most forms communicate via JSON endpoints
- **Design System**: Build sophisticated UI/UX according to established industry standards and app conventions

**UI/UX Design Principles**:
- **Professional Design System**: Use the established color palette (`primary: #4361ee`, `secondary: #805dca`, `success: #00ab55`, etc.)
- **Responsive Design**: Mobile-first approach with sophisticated breakpoint management
- **Dark Mode Support**: Full dark/light theme system with `$store.app.theme` state management
- **Smooth Animations**: Use transition classes (`transition-all duration-300`) and sophisticated hover effects
- **Component Consistency**: Follow established component patterns (`.panel`, `.btn`, `.form-input` classes)
- **Accessibility**: Implement proper ARIA labels, focus states, and keyboard navigation
- **Visual Hierarchy**: Use gradient text (`bg-gradient-to-r from-cyan-500 to-gray-500 bg-clip-text text-transparent`)
- **Modern Interactions**: Implement micro-animations, hover transforms (`group-hover:scale-110 transition-transform`)

**Key UI Patterns**:
- Sidebar with collapsible/hover states (`.collapsible-vertical` layouts)
- Theme customizer with real-time preview capabilities
- Notification dropdowns with filtering and status management
- Multi-step forms with progress indicators and smooth transitions
- Dashboard cards with shadow effects and proper spacing (`.panel` class)
- Gradient buttons and sophisticated form styling

## 7. Security & Permissions Patterns

### Authentication Flow
- Custom User model with group-based permissions
- Token-based password reset flows
- Activity tracking middleware
- Impersonation support for admin users

### Data Protection
- User-scoped queries throughout (e.g., `Project.objects.filter(owner=request.user)`)
- UUID-based URLs prevent enumeration
- Comprehensive input validation in forms

This codebase emphasizes **automated business processes**, **subscription management**, and **user-tier restrictions**. Always consider subscription limits when adding features and maintain the multi-step project creation flow.

## Key Files to Check Before Changes
- `models.py` (2400+ lines) - Core data models and business logic
- `views.py` (3500+ lines) - Main view logic and API endpoints  
- `forms.py` (1500+ lines) - Form validation and processing
- `business_services.py` - Subscription and usage tracking services
- `utils.py` - Helper functions for data transformation
- `tasks.py` - Celery background tasks
