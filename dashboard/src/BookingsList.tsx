import type { Booking } from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  bookings: Booking[];
  status: 'loading' | 'done' | 'error';
  lang: Lang;
  t: Messages;
}

export default function BookingsList({ bookings, status, lang, t }: Props) {
  const money = (currency: string) =>
    new Intl.NumberFormat(lang, { style: 'currency', currency });
  const day = new Intl.DateTimeFormat(lang, { dateStyle: 'medium' });

  return (
    <section className="panel" aria-label={t.myBookingsTitle}>
      <h2>{t.myBookingsTitle}</h2>
      {status === 'loading' && (
        <p className="message" role="status">
          {t.loading}
        </p>
      )}
      {status === 'error' && (
        <p className="message error" role="alert">
          {t.historyError}
        </p>
      )}
      {status === 'done' && bookings.length === 0 && (
        <p className="message" role="status">
          {t.noBookings}
        </p>
      )}
      {status === 'done' && bookings.length > 0 && (
        <ul className="cards">
          {bookings.map((booking) => (
            <li className="card booking-card" key={booking.id}>
              <div className="card-airline">
                <strong>{booking.airline}</strong>
                <span className="muted num">{booking.booking_reference}</span>
              </div>
              <div className="card-stop">
                <span className="num">
                  {booking.origin} {t.to} {booking.destination}
                </span>
                <span className="muted">
                  {day.format(new Date(booking.departure_datetime))}
                </span>
              </div>
              <div className="card-price">
                <strong className="num">
                  {money(booking.currency).format(booking.total_price)}
                </strong>
                <span className="muted">
                  {t.passengers}: {booking.passenger_count}
                </span>
                <span className="muted">
                  {t.status}: {t.confirmed}
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
