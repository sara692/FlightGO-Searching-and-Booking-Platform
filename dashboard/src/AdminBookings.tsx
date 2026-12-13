import { useEffect, useState, type FormEvent } from 'react';
import { fetchAdminBookings, type AdminBooking } from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  token: string;
  lang: Lang;
  t: Messages;
}

export default function AdminBookings({ token, lang, t }: Props) {
  const [bookings, setBookings] = useState<AdminBooking[]>([]);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState<'loading' | 'done' | 'error'>('loading');

  const number = new Intl.NumberFormat(lang);
  const day = new Intl.DateTimeFormat(lang, { dateStyle: 'medium' });

  function load(search: string) {
    setStatus('loading');
    fetchAdminBookings(token, search)
      .then((data) => {
        setBookings(data);
        setStatus('done');
      })
      .catch(() => setStatus('error'));
  }

  useEffect(() => {
    load('');
    // The token identifies the session; searches are triggered by the form.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  function search(event: FormEvent) {
    event.preventDefault();
    load(query);
  }

  return (
    <section className="admin-section" aria-label={t.admin.navBookings}>
      <form className="admin-search" onSubmit={search} role="search">
        <label className="field">
          <span>{t.admin.searchBookings}</span>
          <input
            className="control"
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <button className="button" type="submit">
          {t.admin.searchBookings}
        </button>
      </form>
      {status === 'loading' && (
        <p className="message" role="status">
          {t.loading}
        </p>
      )}
      {status === 'error' && (
        <p className="message error" role="alert">
          {t.admin.loadError}
        </p>
      )}
      {status === 'done' && bookings.length === 0 && (
        <p className="message" role="status">
          {t.admin.emptyBookings}
        </p>
      )}
      {status === 'done' && bookings.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">{t.reference}</th>
                <th scope="col">{t.email}</th>
                <th scope="col">{t.from}</th>
                <th scope="col">{t.to}</th>
                <th scope="col">{t.departureDate}</th>
                <th scope="col">{t.passengers}</th>
                <th scope="col">{t.total}</th>
                <th scope="col">{t.status}</th>
              </tr>
            </thead>
            <tbody>
              {bookings.map((booking) => (
                <tr key={booking.id}>
                  <td className="num">{booking.booking_reference}</td>
                  <td>{booking.customer_email}</td>
                  <td>{booking.origin}</td>
                  <td>{booking.destination}</td>
                  <td>{day.format(new Date(booking.departure_datetime))}</td>
                  <td className="num">
                    {number.format(booking.passenger_count)}
                  </td>
                  <td className="num">
                    {new Intl.NumberFormat(lang, {
                      style: 'currency',
                      currency: booking.currency,
                    }).format(booking.total_price)}
                  </td>
                  <td>{booking.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
