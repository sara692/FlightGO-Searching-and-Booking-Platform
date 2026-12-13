export interface Airport {
  id: number;
  iata_code: string;
  name: string;
  city: string;
  country: string;
}

export interface FlightOffer {
  id: string;
  source: string;
  airline: string;
  origin_airport: Airport;
  destination_airport: Airport;
  departure_datetime: string;
  arrival_datetime: string;
  duration_minutes: number;
  price: number;
  currency: string;
  cabin_class: string;
  stops: number;
}

export type Role = 'customer' | 'support' | 'admin' | 'super_admin';

export const STAFF_ROLES: Role[] = ['support', 'admin', 'super_admin'];
export const ADMIN_ROLES: Role[] = ['admin', 'super_admin'];

export function isStaff(role: Role): boolean {
  return STAFF_ROLES.includes(role);
}

export function isAdmin(role: Role): boolean {
  return ADMIN_ROLES.includes(role);
}

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  is_active: boolean;
  role: Role;
  created_at: string;
}

export interface AuthSession {
  token: string;
  user: User;
}

export interface Passenger {
  first_name: string;
  last_name: string;
}

export interface Booking {
  id: number;
  user_id: number;
  booking_reference: string;
  provider: string;
  flight_offer_id: string;
  airline: string;
  origin: string;
  destination: string;
  departure_datetime: string;
  arrival_datetime: string;
  duration_minutes: number;
  stops: number;
  travel_date: string;
  passenger_count: number;
  total_price: number;
  currency: string;
  status: string;
  created_at: string;
  passengers: Passenger[];
  notice: string;
}

export interface RegisterInput {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface AdminUser extends User {
  booking_count: number;
  total_spend: number;
}

export interface AdminBooking extends Booking {
  customer_email: string;
}

export interface Overview {
  users: number;
  active_users: number;
  staff: number;
  bookings: number;
  revenue: number;
  currency: string;
  bookings_by_status: Record<string, number>;
}

export interface AuditEvent {
  id: number;
  actor_email: string;
  action: string;
  target: string;
  detail: string;
  created_at: string;
}

export interface Content {
  body: string;
}

export interface AdminUserUpdate {
  role: Role;
  is_active: boolean;
}

export type BookingRequest = Pick<
  Booking,
  | 'flight_offer_id'
  | 'travel_date'
  | 'airline'
  | 'origin'
  | 'destination'
  | 'departure_datetime'
  | 'arrival_datetime'
  | 'duration_minutes'
  | 'stops'
  | 'currency'
> & {
  source: string;
  price: number;
  passengers: Passenger[];
};

export class ApiError extends Error {
  status: number;

  constructor(status: number) {
    super(`Request failed: ${status}`);
    this.status = status;
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) throw new ApiError(response.status);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function json(method: string, body: unknown, token?: string): RequestInit {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  return { method, headers, body: JSON.stringify(body) };
}

function authorized(token: string): RequestInit {
  return { headers: { Authorization: `Bearer ${token}` } };
}

export function searchAirports(query: string): Promise<Airport[]> {
  return request<Airport[]>(
    `/api/airports/search?${new URLSearchParams({ query })}`,
  );
}

export function searchFlights(
  origin: string,
  destination: string,
  departureDate: string,
): Promise<FlightOffer[]> {
  const params = new URLSearchParams({
    origin,
    destination,
    departure_date: departureDate,
  });
  return request<FlightOffer[]>(`/api/flights?${params}`);
}

export function register(input: RegisterInput): Promise<User> {
  return request<User>('/api/users', json('POST', input));
}

export function login(email: string, password: string): Promise<AuthSession> {
  return request<AuthSession>('/api/login', json('POST', { email, password }));
}

export function fetchMe(token: string): Promise<User> {
  return request<User>('/api/me', authorized(token));
}

export function logout(token: string): Promise<undefined> {
  return request<undefined>('/api/logout', {
    method: 'POST',
    ...authorized(token),
  });
}

export function fetchBookings(token: string): Promise<Booking[]> {
  return request<Booking[]>('/api/bookings', authorized(token));
}

export function createBooking(
  token: string,
  booking: BookingRequest,
): Promise<Booking> {
  return request<Booking>('/api/bookings', json('POST', booking, token));
}

function queryParam(value: string): string {
  return new URLSearchParams({ query: value }).toString();
}

export function fetchContent(): Promise<Content> {
  return request<Content>('/api/content');
}

export function fetchOverview(token: string): Promise<Overview> {
  return request<Overview>('/api/admin/overview', authorized(token));
}

export function fetchAdminUsers(
  token: string,
  query: string,
): Promise<AdminUser[]> {
  return request<AdminUser[]>(
    `/api/admin/users?${queryParam(query)}`,
    authorized(token),
  );
}

export function updateAdminUser(
  token: string,
  userId: number,
  update: AdminUserUpdate,
): Promise<AdminUser> {
  return request<AdminUser>(
    `/api/admin/users/${userId}`,
    json('PATCH', update, token),
  );
}

export function fetchAdminBookings(
  token: string,
  query: string,
): Promise<AdminBooking[]> {
  return request<AdminBooking[]>(
    `/api/admin/bookings?${queryParam(query)}`,
    authorized(token),
  );
}

export function fetchAuditEvents(token: string): Promise<AuditEvent[]> {
  return request<AuditEvent[]>('/api/admin/audit', authorized(token));
}

export function saveContent(token: string, body: string): Promise<Content> {
  return request<Content>('/api/admin/content', json('PUT', { body }, token));
}
