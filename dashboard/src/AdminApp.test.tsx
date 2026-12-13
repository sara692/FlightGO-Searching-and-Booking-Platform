import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import AdminApp from './AdminApp';
import type {
  AdminBooking,
  AdminUser,
  AuditEvent,
  Overview,
  User,
} from './api';
import { messages } from './i18n';

const ADMIN: User = {
  id: 1,
  email: 'admin@flightgo.test',
  first_name: 'FlightGO',
  last_name: 'Admin',
  is_active: true,
  role: 'super_admin',
  created_at: '2026-01-01 00:00:00',
};

const SUPPORT: User = {
  ...ADMIN,
  id: 3,
  email: 'support@flightgo.test',
  role: 'support',
};

const CUSTOMER: User = {
  id: 2,
  email: 'ada@example.com',
  first_name: 'Ada',
  last_name: 'Lovelace',
  is_active: true,
  role: 'customer',
  created_at: '2026-01-01 00:00:00',
};

const ADMIN_USER: AdminUser = {
  ...CUSTOMER,
  booking_count: 1,
  total_spend: 540,
};

const BOOKING: AdminBooking = {
  id: 1,
  user_id: 2,
  customer_email: 'ada@example.com',
  booking_reference: 'FG-TEST1234',
  provider: 'sample',
  flight_offer_id: 'a1',
  airline: 'SkyBridge',
  origin: 'JFK',
  destination: 'LHR',
  departure_datetime: '2099-01-01T19:00:00',
  arrival_datetime: '2099-01-02T02:00:00',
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

const OVERVIEW: Overview = {
  users: 2,
  active_users: 2,
  staff: 1,
  bookings: 1,
  revenue: 540,
  currency: 'USD',
  bookings_by_status: { confirmed: 1 },
};

const EVENT: AuditEvent = {
  id: 1,
  actor_email: 'admin@flightgo.test',
  action: 'user.update',
  target: 'ada@example.com',
  detail: 'role=support active=true',
  created_at: '2026-12-11 10:00:00',
};

function reply(data: unknown, status = 200) {
  return Promise.resolve({
    ok: status < 400,
    status,
    json: () => Promise.resolve(data),
  });
}

interface Options {
  me?: User;
  login?: User;
  loginStatus?: number;
  overviewStatus?: number;
  usersStatus?: number;
  updateStatus?: number;
  bookingsStatus?: number;
  auditStatus?: number;
  contentStatus?: number;
  saveStatus?: number;
}

function mockApi(options: Options = {}) {
  let current = ADMIN_USER;
  vi.stubGlobal(
    'fetch',
    vi.fn((url: string, init?: RequestInit) => {
      const method = init?.method ?? 'GET';
      if (url === '/api/me') {
        return options.me ? reply(options.me) : reply({}, 401);
      }
      if (url === '/api/login' && method === 'POST') {
        const status = options.loginStatus ?? 200;
        return status >= 400
          ? reply({}, status)
          : reply({ token: 'admin-token', user: options.login ?? ADMIN });
      }
      if (url === '/api/logout') {
        return reply(null, 204);
      }
      if (url.startsWith('/api/admin/overview')) {
        return options.overviewStatus
          ? reply({}, options.overviewStatus)
          : reply(OVERVIEW);
      }
      if (url.startsWith('/api/admin/users/') && method === 'PATCH') {
        if (options.updateStatus) return reply({}, options.updateStatus);
        const update = JSON.parse(String(init?.body)) as {
          role: AdminUser['role'];
          is_active: boolean;
        };
        current = { ...current, ...update };
        return reply(current);
      }
      if (url.startsWith('/api/admin/users')) {
        return options.usersStatus
          ? reply({}, options.usersStatus)
          : reply([current]);
      }
      if (url.startsWith('/api/admin/bookings')) {
        if (options.bookingsStatus) return reply({}, options.bookingsStatus);
        return reply(url.includes('nothing') ? [] : [BOOKING]);
      }
      if (url.startsWith('/api/admin/audit')) {
        return options.auditStatus
          ? reply({}, options.auditStatus)
          : reply([EVENT]);
      }
      if (url === '/api/content' && method === 'GET') {
        return options.contentStatus
          ? reply({}, options.contentStatus)
          : reply({ body: 'Winter schedule now live.' });
      }
      if (url === '/api/admin/content' && method === 'PUT') {
        return options.saveStatus
          ? reply({}, options.saveStatus)
          : reply(JSON.parse(String(init?.body)));
      }
      return reply({}, 404);
    }),
  );
}

function signIn() {
  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'admin@flightgo.test' },
  });
  fireEvent.change(screen.getByLabelText('Password'), {
    target: { value: 'admin-password' },
  });
  fireEvent.submit(screen.getByLabelText('Email').closest('form') as Element);
}

describe('AdminApp', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.clear();
    document.documentElement.lang = '';
    document.documentElement.dir = '';
  });

  it('signs a staff member in and shows the overview', async () => {
    mockApi({ login: ADMIN });
    render(<AdminApp />);
    expect(
      await screen.findByRole('heading', { name: messages.en.admin.title }),
    ).toBeInTheDocument();

    signIn();

    expect(await screen.findByText('$540.00')).toBeInTheDocument();
    expect(screen.getByText(messages.en.admin.metricStaff)).toBeInTheDocument();
    expect(screen.getByText('confirmed')).toBeInTheDocument();
    expect(localStorage.getItem('flightgo.admin.token')).toBe('admin-token');
  });

  it('refuses a customer account', async () => {
    mockApi({ login: CUSTOMER });
    render(<AdminApp />);
    await screen.findByRole('heading', { name: messages.en.admin.title });
    signIn();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.wrongRole,
    );
    expect(localStorage.getItem('flightgo.admin.token')).toBeNull();
  });

  it('reports wrong credentials', async () => {
    mockApi({ loginStatus: 401 });
    render(<AdminApp />);
    await screen.findByRole('heading', { name: messages.en.admin.title });
    signIn();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.invalidCredentials,
    );
  });

  it('loads a stored session and manages users, bookings, content and audit', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: ADMIN });
    render(<AdminApp />);

    expect(await screen.findByText('$540.00')).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navUsers }),
    );
    expect(await screen.findByText('ada@example.com')).toBeInTheDocument();

    fireEvent.change(
      screen.getByLabelText(`${messages.en.admin.role} ada@example.com`),
      { target: { value: 'support' } },
    );
    expect(
      await screen.findByRole('option', {
        name: messages.en.admin.roleSupport,
      }),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.disable }),
    );
    expect(
      await screen.findByRole('button', { name: messages.en.admin.enable }),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navBookings }),
    );
    expect(await screen.findByText('FG-TEST1234')).toBeInTheDocument();
    expect(screen.getByText('ada@example.com')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(messages.en.admin.searchBookings), {
      target: { value: 'nothing' },
    });
    fireEvent.submit(
      screen
        .getByLabelText(messages.en.admin.searchBookings)
        .closest('form') as Element,
    );
    expect(
      await screen.findByText(messages.en.admin.emptyBookings),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navContent }),
    );
    const area = await screen.findByLabelText(messages.en.admin.announcement);
    expect(area).toHaveValue('Winter schedule now live.');
    fireEvent.change(area, { target: { value: 'New notice.' } });
    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.save }),
    );
    expect(
      await screen.findByText(messages.en.admin.saved),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navAudit }),
    );
    expect(await screen.findByText('user.update')).toBeInTheDocument();
    expect(screen.getByText('role=support active=true')).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.signOut }),
    );
    expect(
      await screen.findByRole('heading', { name: messages.en.admin.title }),
    ).toBeInTheDocument();
    expect(localStorage.getItem('flightgo.admin.token')).toBeNull();
  });

  it('hides admin-only tabs from support agents', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: SUPPORT });
    render(<AdminApp />);
    await screen.findByText('$540.00');
    expect(
      screen.queryByRole('button', { name: messages.en.admin.navAudit }),
    ).toBeNull();
    expect(
      screen.queryByRole('button', { name: messages.en.admin.navContent }),
    ).toBeNull();
  });

  it('shows load errors', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({
      me: ADMIN,
      overviewStatus: 500,
      contentStatus: 500,
      saveStatus: 500,
    });
    render(<AdminApp />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.loadError,
    );
  });

  it('lets a support agent read users without editing them', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: SUPPORT });
    render(<AdminApp />);
    await screen.findByText('$540.00');
    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navUsers }),
    );
    expect(await screen.findByText('ada@example.com')).toBeInTheDocument();
    expect(
      screen.getByText(messages.en.admin.roleCustomer),
    ).toBeInTheDocument();
    expect(
      screen.queryByLabelText(`${messages.en.admin.role} ada@example.com`),
    ).toBeNull();
    expect(
      screen.getByRole('button', { name: messages.en.admin.disable }),
    ).toBeDisabled();
  });

  it('reports a refused role change', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: ADMIN, updateStatus: 403 });
    render(<AdminApp />);
    await screen.findByText('$540.00');
    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navUsers }),
    );
    await screen.findByText('ada@example.com');
    fireEvent.change(
      screen.getByLabelText(`${messages.en.admin.role} ada@example.com`),
      { target: { value: 'support' } },
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.noAccess,
    );
  });

  it('reports user, booking and audit load errors', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({
      me: ADMIN,
      usersStatus: 500,
      bookingsStatus: 500,
      auditStatus: 500,
    });
    render(<AdminApp />);
    await screen.findByText('$540.00');

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navUsers }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.loadError,
    );

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navBookings }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.loadError,
    );

    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navAudit }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.loadError,
    );
  });

  it('reports content load and save errors', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: ADMIN, contentStatus: 500 });
    render(<AdminApp />);
    await screen.findByText('$540.00');
    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navContent }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.loadError,
    );
  });

  it('reports a failed content save', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: ADMIN, saveStatus: 500 });
    render(<AdminApp />);
    await screen.findByText('$540.00');
    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.navContent }),
    );
    const area = await screen.findByLabelText(messages.en.admin.announcement);
    fireEvent.change(area, { target: { value: 'New notice.' } });
    fireEvent.click(
      screen.getByRole('button', { name: messages.en.admin.save }),
    );
    expect(await screen.findByRole('alert')).toHaveTextContent(
      messages.en.admin.saveError,
    );
  });

  it('switches the admin area to Arabic', async () => {
    localStorage.setItem('flightgo.admin.token', 'admin-token');
    mockApi({ me: ADMIN });
    render(<AdminApp />);
    await screen.findByText('$540.00');
    fireEvent.change(screen.getByLabelText(messages.en.language), {
      target: { value: 'ar' },
    });
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      messages.ar.admin.title,
    );
    expect(document.documentElement.dir).toBe('rtl');
  });
});
