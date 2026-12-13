import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import type { Airport, Booking, FlightOffer, User } from './api';
import { messages } from './i18n';

const JFK: Airport = {
  id: 1,
  iata_code: 'JFK',
  name: 'John F. Kennedy International',
  city: 'New York',
  country: 'USA',
};
const LHR: Airport = {
  id: 2,
  iata_code: 'LHR',
  name: 'London Heathrow',
  city: 'London',
  country: 'United Kingdom',
};

const USER: User = {
  id: 1,
  email: 'ada@example.com',
  first_name: 'Ada',
  last_name: 'Lovelace',
  is_active: true,
  role: 'customer',
  created_at: '2026-01-01 00:00:00',
};

function offer(
  id: string,
  airline: string,
  departure: string,
  minutes: number,
  price: number,
): FlightOffer {
  return {
    id,
    source: 'sample',
    airline,
    origin_airport: JFK,
    destination_airport: LHR,
    departure_datetime: `2099-01-01T${departure}:00`,
    arrival_datetime: `2099-01-02T${departure}:00`,
    duration_minutes: minutes,
    price,
    currency: 'USD',
    cabin_class: 'economy',
    stops: 0,
  };
}

const CHEAP_LATE = offer('a1', 'SkyBridge', '19:00', 420, 540);
const PRICEY_EARLY = {
  ...offer('b2', 'Meridian Air', '08:30', 435, 610),
  stops: 1,
};

const BOOKING: Booking = {
  id: 1,
  user_id: 1,
  booking_reference: 'FG-TEST1234',
  provider: 'sample',
  flight_offer_id: CHEAP_LATE.id,
  airline: 'SkyBridge',
  origin: 'JFK',
  destination: 'LHR',
  departure_datetime: CHEAP_LATE.departure_datetime,
  arrival_datetime: CHEAP_LATE.arrival_datetime,
  duration_minutes: 420,
  stops: 0,
  travel_date: '2099-01-01',
  passenger_count: 1,
  total_price: 540,
  currency: 'USD',
  status: 'confirmed',
  created_at: '2026-01-01 00:00:00',
  passengers: [{ first_name: 'Ada', last_name: 'Lovelace' }],
  notice: 'Virtual booking for demonstration. Not valid for air travel.',
};

function reply(data: unknown, status = 200) {
  return Promise.resolve({
    ok: status < 400,
    status,
    json: () => Promise.resolve(data),
  });
}

interface Options {
  flights?: FlightOffer[] | 'error';
  bookings?: Booking[];
  loginStatus?: number;
  registerStatus?: number;
  bookingStatus?: number;
  me?: User;
  airportError?: boolean;
  announcement?: string;
}

function mockApi(options: Options = {}) {
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string, init?: RequestInit) => {
      const method = init?.method ?? 'GET';
      if (url.startsWith('/api/airports/search')) {
        if (options.airportError) return Promise.reject(new Error('offline'));
        const query =
          new URLSearchParams(url.split('?')[1]).get('query')?.toLowerCase() ??
          '';
        return reply(
          [JFK, LHR].filter((airport) =>
            `${airport.city} ${airport.name} ${airport.iata_code}`
              .toLowerCase()
              .includes(query),
          ),
        );
      }
      if (url.startsWith('/api/flights')) {
        if (options.flights === 'error') return reply({}, 500);
        return reply(options.flights ?? []);
      }
      if (url === '/api/login' && method === 'POST') {
        const status = options.loginStatus ?? 200;
        return status >= 400
          ? reply({}, status)
          : reply({ token: 'token-1', user: USER });
      }
      if (url === '/api/users' && method === 'POST') {
        const status = options.registerStatus ?? 200;
        return status >= 400 ? reply({}, status) : reply(USER);
      }
      if (url === '/api/me') {
        return options.me ? reply(options.me) : reply({}, 401);
      }
      if (url === '/api/logout') {
        return reply(null, 204);
      }
      if (url === '/api/bookings' && method === 'POST') {
        const status = options.bookingStatus ?? 200;
        return status >= 400 ? reply({}, status) : reply(BOOKING);
      }
      if (url === '/api/bookings' && method === 'GET') {
        return reply(options.bookings ?? []);
      }
      if (url === '/api/content') {
        return reply({ body: options.announcement ?? '' });
      }
      return reply({}, 404);
    }),
  );
}

async function renderApp() {
  render(<App />);
  return screen.findByRole('heading', { level: 1 });
}

async function chooseAirport(label: string, airport: Airport) {
  const input = screen.getByLabelText(label);
  fireEvent.focus(input);
  fireEvent.change(input, { target: { value: airport.iata_code } });
  const option = await screen.findByRole('option', {
    name: new RegExp(`${airport.city} \\(${airport.iata_code}\\)`),
  });
  fireEvent.click(option);
}

async function searchJfkToLhr() {
  await renderApp();
  await chooseAirport('From', JFK);
  await chooseAirport('To', LHR);
  fireEvent.change(screen.getByLabelText('Departure date'), {
    target: { value: '2099-01-01' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Search flights' }));
}

function fillAuth(email = 'ada@example.com', password = 'password123') {
  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: email },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: password },
  });
}

function submitAuth() {
  const form = screen.getByLabelText('Email').closest('form');
  if (!form) throw new Error('auth form not found');
  fireEvent.submit(form);
}

function openSignIn() {
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
}

function fillPassenger(index: number, firstName: string, lastName: string) {
  fireEvent.change(screen.getByLabelText(`Passenger ${index} First name`), {
    target: { value: firstName },
  });
  fireEvent.change(screen.getByLabelText(`Passenger ${index} Last name`), {
    target: { value: lastName },
  });
}

describe('App', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.clear();
    document.documentElement.lang = '';
    document.documentElement.dir = '';
  });

  it('shows the brand, headline and airport choices', async () => {
    mockApi();
    await renderApp();
    expect(screen.getByRole('link', { name: 'FLIGHTGO' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      messages.en.title,
    );
    await chooseAirport('From', JFK);
    expect(screen.getByLabelText('From')).toHaveValue('New York (JFK)');
    expect(screen.getByText(messages.en.notice)).toBeInTheDocument();
  });

  it('shows the site announcement when one is published', async () => {
    mockApi({ announcement: 'Winter schedule now live.' });
    await renderApp();
    expect(
      await screen.findByText('Winter schedule now live.'),
    ).toBeInTheDocument();
  });

  it('lists results cheapest first and sorts on request', async () => {
    mockApi({ flights: [PRICEY_EARLY, CHEAP_LATE] });
    await searchJfkToLhr();
    await screen.findAllByRole('listitem');
    expect(screen.getAllByRole('listitem')[0]).toHaveTextContent('SkyBridge');
    expect(screen.getAllByRole('listitem')[0]).toHaveTextContent('$540.00');
    expect(screen.getAllByRole('listitem')[0]).toHaveTextContent('Non-stop');
    expect(screen.getAllByRole('listitem')[1]).toHaveTextContent('Stops: 1');

    fireEvent.change(screen.getByLabelText('Sort by'), {
      target: { value: 'departure' },
    });
    expect(screen.getAllByRole('listitem')[0]).toHaveTextContent(
      'Meridian Air',
    );

    fireEvent.change(screen.getByLabelText('Sort by'), {
      target: { value: 'duration' },
    });
    expect(screen.getAllByRole('listitem')[0]).toHaveTextContent('SkyBridge');
  });

  it('shows the total price for several passengers', async () => {
    mockApi({ flights: [CHEAP_LATE] });
    await renderApp();
    fireEvent.change(screen.getByLabelText('Passengers'), {
      target: { value: '2' },
    });
    await chooseAirport('From', JFK);
    await chooseAirport('To', LHR);
    fireEvent.change(screen.getByLabelText('Departure date'), {
      target: { value: '2099-01-01' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Search flights' }));
    expect(await screen.findByRole('listitem')).toHaveTextContent(
      'Total: $1,080.00',
    );
  });

  it('shows an empty state', async () => {
    mockApi({ flights: [] });
    await searchJfkToLhr();
    expect(await screen.findByText(messages.en.empty)).toBeInTheDocument();
  });

  it('shows an error state when the search fails', async () => {
    mockApi({ flights: 'error' });
    await searchJfkToLhr();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.error,
    );
  });

  it('validates the search form', async () => {
    mockApi();
    await renderApp();
    fireEvent.click(screen.getByRole('button', { name: 'Search flights' }));
    expect(screen.getByRole('alert')).toHaveTextContent(messages.en.chooseAll);

    await chooseAirport('From', JFK);
    await chooseAirport('To', JFK);
    fireEvent.change(screen.getByLabelText('Departure date'), {
      target: { value: '2099-01-01' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Search flights' }));
    expect(screen.getByRole('alert')).toHaveTextContent(
      messages.en.differentAirports,
    );
  });

  it('switches to Arabic with right-to-left layout', async () => {
    mockApi();
    await renderApp();
    expect(document.documentElement.dir).toBe('ltr');

    fireEvent.change(screen.getByLabelText('Language'), {
      target: { value: 'ar' },
    });
    expect(document.documentElement.dir).toBe('rtl');
    expect(document.documentElement.lang).toBe('ar');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      messages.ar.title,
    );
  });

  it('signs in, books a flight and shows it in the history', async () => {
    mockApi({
      flights: [CHEAP_LATE],
      me: USER,
      bookings: [BOOKING],
    });
    await searchJfkToLhr();
    await screen.findByRole('listitem');
    fireEvent.click(screen.getByRole('button', { name: 'Select' }));
    expect(
      await screen.findByRole('heading', { name: 'Sign in to book' }),
    ).toBeInTheDocument();

    fillAuth();
    submitAuth();
    expect(
      await screen.findByRole('heading', { name: 'Passenger details' }),
    ).toBeInTheDocument();

    fillPassenger(1, 'Ada', 'Lovelace');
    fireEvent.click(screen.getByRole('button', { name: 'Confirm booking' }));
    expect(
      await screen.findByRole('heading', { name: 'Booking confirmed' }),
    ).toBeInTheDocument();
    expect(screen.getByText('FG-TEST1234')).toBeInTheDocument();
    expect(screen.getByText(messages.en.virtualNotice)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'View my bookings' }));
    expect(
      await screen.findByRole('heading', { name: 'My bookings' }),
    ).toBeInTheDocument();
    expect(screen.getByText('FG-TEST1234')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument();
  });

  it('registers a new account', async () => {
    mockApi({ me: USER });
    await renderApp();
    openSignIn();
    fireEvent.click(
      screen.getByRole('button', { name: 'No account? Register' }),
    );
    expect(
      screen.getByRole('heading', { name: 'Create your account' }),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('First name'), {
      target: { value: 'Ada' },
    });
    fireEvent.change(screen.getByLabelText('Last name'), {
      target: { value: 'Lovelace' },
    });
    fillAuth();
    submitAuth();
    expect(
      await screen.findByRole('button', { name: 'Sign out' }),
    ).toBeInTheDocument();
  });

  it('reports bad credentials and taken emails', async () => {
    mockApi({ loginStatus: 401 });
    await renderApp();
    openSignIn();
    fillAuth();
    submitAuth();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.invalidCredentials,
    );

    mockApi({ registerStatus: 409 });
    fireEvent.click(
      screen.getByRole('button', { name: 'No account? Register' }),
    );
    fireEvent.change(screen.getByLabelText('First name'), {
      target: { value: 'Ada' },
    });
    fireEvent.change(screen.getByLabelText('Last name'), {
      target: { value: 'Lovelace' },
    });
    fillAuth();
    submitAuth();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.emailTaken,
    );
  });

  it('validates passenger names and handles booking failures', async () => {
    localStorage.setItem('flightgo.token', 'token-1');
    mockApi({
      flights: [CHEAP_LATE],
      me: USER,
      bookingStatus: 500,
    });
    await searchJfkToLhr();
    await screen.findByText('Ada');
    fireEvent.click(screen.getByRole('button', { name: 'Select' }));
    await screen.findByRole('heading', { name: 'Passenger details' });

    fireEvent.click(screen.getByRole('button', { name: 'Confirm booking' }));
    expect(screen.getByRole('alert')).toHaveTextContent(
      messages.en.passengerNames,
    );

    fillPassenger(1, 'Ada', 'Lovelace');
    fireEvent.click(screen.getByRole('button', { name: 'Confirm booking' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.bookingError,
    );
  });
});
