# Product Specification — FLIGHTGO

## 1. Product Overview

**FLIGHTORA** is a responsive, bilingual flight-search and booking **website** for travelers who want to discover, compare, and manage flights around the world. It is intended to be a commercial product that can be customized and operated by a travel and tourism company.

The website must work across desktop, tablet, and mobile browsers. It is not a native Android or iOS application.

## 2. Product Goals

- Make worldwide flight discovery and comparison straightforward.
- Present flight options clearly, including airline, schedule, duration, stops, and price when supplied by the flight-data provider.
- Let customers create accounts and review their booking information.
- Don't Book flights its blue print so user can book and saved at our database but in real life nothing to be booked.
- Give authorized staff an administration area to manage website operations.
- Establish a maintainable foundation that can be extended with additional suppliers, markets, languages, and features.

## 3. Scope

### In scope

1. Public marketing and search website.
2. Arabic and English localization, including RTL for Arabic and LTR for English.
3. Flight search by origin, destination, departure date, return date where applicable, passenger count, and cabin class.
4. Flight results with sorting and filtering.
5. Flight and itinerary details.
6. Customer registration, login, logout, and profile management.
7. Booking creation and booking-status display, Don't connect with any Provider for booking it's just demo project.
8. Customer booking history and booking details.
9. Admin dashboard with role-based access.
10. Responsive, accessible user interface.

### Explicitly out of scope for this version

- Native Android or iOS applications.
- An in-house airline inventory or global distribution system (GDS).
- Building a payment gateway or integrating an online payment gateway. Payment collection is excluded from this project scope.
- Integrating with Acual flight providers
- Guaranteeing ticket issuance, refunds, exchanges, or cancellations unless the selected provider exposes and supports those operations.
- Loyalty programs, travel insurance, hotels, car rentals, and packages unless approved as later phases.

## 4. User Roles

- **Guest:** Search flights, view results and flight details. A guest may be prompted to sign in when a booking-related action requires an account.
- **Registered customer:** Manage profile and view their own bookings and ticket details.
- **Support agent:** Search bookings and assist customers within assigned permissions.
- **Administrator:** Manage users, roles, content, configuration, provider settings, and operational records.
- **Super administrator:** Manage administrator access and sensitive system configuration.

## 5. Core User Journeys

### Search flights

1. User chooses one-way, round-trip, or (if supported) multi-city.
2. User selects origin and destination airports/cities.
3. User selects travel dates, passenger counts, and cabin class.
4. Website validates the search and requests offers from the configured provider.
5. Website displays available results, loading states, empty states, and provider errors.

### Compare and select a flight

1. User reviews airline, departure/arrival times, airports, total duration, stops, baggage information when available, and displayed fare.
2. User sorts by price, duration, or departure time.
3. User filters by airline, stops, time range, and price where provider data supports those filters.
4. User opens an itinerary to review its segments and fare conditions.
5. User proceeds to the booking flow if the offer is still valid.

### Account and booking management

1. User registers or signs in.
2. User views and updates permitted profile fields.
3. User views their booking list and booking details.
4. User sees booking reference, passenger names, itinerary, ticket status, and provider-supplied documents/details when available.
5. User can request support for changes; self-service cancellation or modification is available only if supported and explicitly enabled.

### Administration

1. Staff member signs in through the admin route.
2. System checks role and permissions.
3. Staff views operational summaries and searches relevant records.
4. Staff manages permitted users, bookings, content, and settings.
5. Important actions are recorded in an audit log.

## 6. Functional Requirements

### Flight search and results

- Support airport/city autocomplete using a trusted airport data source or provider endpoint.
- Validate airport codes, dates, passenger counts, and route selection.
- Prevent invalid return dates earlier than departure dates.
- Support configurable passenger limits based on provider rules.
- Show currency and fare conditions clearly.
- Do not fabricate flight availability, prices, baggage allowances, or ticket status.
- Handle no results, provider timeouts, rate limits, and partial provider outages gracefully.

### Accounts

- Unique account email address.
- Secure password hashing and password-reset flow.
- Email verification can be enabled as a configurable requirement.
- Customers can only access their own profile and bookings.
- Administrative roles must not be self-assigned by public users.

### Bookings

- Store an internal booking record and the provider's reference identifiers.
- Track lifecycle states such as `draft`, `pending`, `confirmed`, `ticketed`, `failed`, `cancelled`, and `unknown`, adapting them to provider semantics.
- Allow users to select a flight from the available sample or predefined flight listings.
- Allow users to enter passenger details, select travel dates, and review their chosen itinerary.
- Generate a unique internal booking reference for every booking.
- Save all booking information directly in our application database.
- Display a booking confirmation page with the generated booking reference and itinerary details.
- Allow registered users to view their booking history and booking details.
- Allow users to cancel or delete eligible virtual bookings according to application rules.
- Booking confirmation is generated internally by our application, not by an airline.
- No real airline reservations or ticket issuance take place.
- No external flight booking API or provider integration is required.
- No external payment gateway or payment processing is required.
- Flight information, availability, and prices can be managed through the admin dashboard or predefined sample data.
- All booking records must persist in our own database.
- Clearly identify generated tickets and confirmations as virtual and not valid for actual air travel.

### Admin dashboard

- Overview of booking counts and statuses, users, and integration health.
- Search and filter bookings and users.
- View booking details with sensitive fields appropriately masked.
- Manage roles and permissions.
- Manage editable site content and basic configuration.
- View audit events and integration errors.
- Export operational data only for authorized roles and with privacy controls.

## 7. Non-functional Requirements

- **Responsive:** usable from small mobile screens through wide desktop displays.
- **Localization:** complete English and Arabic UI; correct RTL layout, date, number, and currency formatting.
- **Performance:** optimize assets, paginate large datasets, cache safe reference data, and avoid blocking the initial page render.
- **Availability:** graceful degradation when a flight provider is unavailable.
- **Security:** server-side authorization, secure sessions/tokens, input validation, rate limiting, secure headers, and secret management.
- **Privacy:** collect only necessary personal data; define retention and deletion policies before production.
- **Observability:** structured logs, error tracking, health checks, and integration monitoring.
- **Maintainability:** modular architecture, documented APIs, automated tests, and database migrations.

## 8. Data Entities

- User
- Role and Permission
- Airport
- FlightSearch (optional, with retention limits)
- FlightOffer / Itinerary / Segment
- Passenger
- Booking
- TicketDocument or TicketReference
- ContentPage / Banner
- AuditLog

Avoid storing full payment-card data. Payment processing is not part of this scope.

## 9. Integrations and Dependencies

Flight Searching require a commercial provider such as an airline API, GDS, consolidator, or travel-tech supplier. Select that most legal and known to display the available filgts based on user search. 

## 10. Acceptance Criteria

- A visitor can switch between Arabic and English; layout direction changes correctly.
- A visitor can submit a valid flight search and see provider-backed results or a clear empty/error state.
- Results display only values returned by the provider or derived safely from those values.
- A customer can register, sign in, and access only their own account and bookings.
- Admin routes are protected by server-side role checks.
- Key journeys work on mobile, tablet, and desktop browsers.
- Automated tests cover critical validation, authorization, search, and booking logic.
- No online payment gateway is implemented in this release.

## 11. Assumptions and Open Decisions

- Brand working name: **FLIGHTORA**. Confirm trademark and domain availability before public launch.
- The client will select and contract with a flight-data.
- Supported currencies, launch markets, passenger rules, and legal requirements will be confirmed before implementation.

