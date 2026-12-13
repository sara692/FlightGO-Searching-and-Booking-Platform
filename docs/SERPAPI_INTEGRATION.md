# FlightGO with SerpAPI Google Flights Provider

This version of FlightGO supports integration with SerpAPI's Google Flights endpoint for real flight search functionality, while maintaining virtual booking processes for demonstration purposes.

## How to Configure for SerpAPI

1. Get a free SerpAPI key from https://serpapi.com/
2. Set the following environment variable in your `.env` file:

```env
SERPAPI_API_KEY=your_serpapi_key_here
```

## What This Provides

- **Real-time Flight Searches:** Searches use actual Google Flights data from SerpAPI
- **Dynamic Pricing:** Real-time pricing from Google Flights
- **Authentic Route Network:** Access to Google's comprehensive flight network
- **Virtual Bookings:** All booking is still virtual (not connected to real reservations)
- **Google Flights Quality:** High-quality flight data with detailed flight information

## Data Flow

1. User performs flight search on dashboard
2. Request goes to `/api/flights` endpoint in backend
3. Backend checks for SerpAPI credentials
4. If available: Queries SerpAPI Google Flights API for real flight data
5. If SerpAPI unavailable or returns no results: Falls back to local mock data
6. Results are returned to frontend for display
7. All booking flow remains virtual but requires user authentication

## Configuration

The system automatically uses:
- `https://serpapi.com/search.json` as the endpoint
- `engine=google_flights` with `type=2` (one way)
- `departure_id`, `arrival_id`, `outbound_date`, `currency`, `adults` and `hl=en`
- `USD` and one adult for the dashboard search

## Important Notes

- Booking functionality remains virtual (no real reservation or payment)
- All bookings are stored in the database regardless of provider availability
- SerpAPI provides real-time flight information at the cost of API limits
- The system gracefully falls back to sample flights if the key is missing or SerpAPI is unavailable or rate limited
- Search results are returned straight from the provider and are not cached in our database; a booking stores a snapshot of the chosen offer

## Rate Limits and Costs

SerpAPI's free tier allows 100 searches/month. For production use, you'll need to upgrade to paid plans.

## Adding More Providers

To support different providers in the future, modify the `backend/provider.py` file and add detection logic for different provider types.