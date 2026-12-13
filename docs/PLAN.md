# Pilot Plan - FLIGHTGO

## Phase 1: Project Foundation and Setup
- [x] Set up the project structure with backend, dashboard, and agent directories
- [x] Configure development environment with uv and npm
- [x] Create basic FastAPI backend with health check endpoint
- [x] Implement basic React dashboard with health check page
- [x] Set up the UnderCover agent with LangChain integration
- [ ] Configure pre-commit hooks and testing environments
- [x] Verify all components work together through end-to-end tests

## Phase 2: Core Data Models and API
- [ ] Implement User, Role, and Permission models (User done, roles not built)
- [x] Implement Airport, FlightOffer, and Booking data models  
- [ ] Create CRUD APIs for core entities (create and read for users and bookings)
- [x] Set up SQLite database with proper relationships
- [x] Implement sign-in, sessions and booking ownership checks
- [x] Add user registration and login endpoints
- [x] Configure proper data validation and error handling

## Phase 3: Flight Search Functionality
- [x] Implement flight search API endpoint
- [x] Create airport autocomplete functionality
- [x] Add flight search form with validation
- [x] Implement flight results display with sorting and filtering
- [x] Create sample flight data for testing
- [x] Add date validation for search inputs
- [x] Implement proper error handling for searches

## Phase 4: Booking System
- [x] Create booking creation API endpoints
- [x] Implement booking management UI for customers
- [x] Add booking history and details views
- [x] Create booking confirmation display
- [x] Require sign-in before booking and prompt guests
- [x] Save passenger names with each booking
- [x] Implement virtual booking workflow (no real provider)
- [x] Add booking status tracking

## Phase 5: Admin Dashboard
- [x] Add a `role` column (`customer`, `support`, `admin`, `super_admin`) with a migration for existing databases; registration always creates customers
- [x] Seed a super administrator from `FLIGHTGO_ADMIN_EMAIL` and `FLIGHTGO_ADMIN_PASSWORD`
- [x] Protect `GET /api/users/{id}` so only the account owner or staff can read it
- [x] Add server-side role checks: staff endpoints for support agents, admin endpoints for administrators
- [x] Build the overview: user, active user, staff, booking and revenue totals plus bookings by status
- [x] Build user management: search by name or email, booking count and spend, change role, enable and disable accounts; disabling ends sessions
- [x] Build booking management: search all bookings by reference, customer, airline or route, with passenger names and owner email
- [x] Add an audit log written on staff sign-in, role and status changes, and content edits
- [x] Manage the public site announcement from the admin area
- [x] Add the `/admin` React route: staff sign-in, tabs, tables, filters, English and Arabic with RTL
- [x] Cover the endpoints and the admin UI with tests, including a Playwright admin journey

## Phase 6: Localization and UI
- [x] Implement Arabic and English localization
- [x] Create RTL/LTR layout handling
- [x] Add language selector component
- [x] Implement proper date/time and currency formatting
- [x] Apply brand colors and styling
- [x] Ensure responsive design for mobile and desktop
- [x] Test all UI components in both languages

## Phase 7: UnderCover Agent Integration
- [x] Implement UnderCover agent core functionality
- [x] Integrate with backend APIs for booking assistance
- [ ] Add agent command interface for flight booking help
- [x] Implement agent conversation handling
- [x] Create agent prompt engineering and instructions
- [ ] Add tracking and monitoring capabilities for agent interactions

## Phase 8: Testing and Validation
- [x] Run full test suite (linting, type checking, unit tests)
- [x] Execute end-to-end tests
- [ ] Verify all acceptance criteria are met
- [ ] Validate responsive design across devices
- [x] Test both Arabic and English locales
- [ ] Document final state and next steps
