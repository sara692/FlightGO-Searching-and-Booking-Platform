import type { Booking } from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  booking: Booking;
  lang: Lang;
  t: Messages;
  onViewBookings: () => void;
  onNewSearch: () => void;
}

export default function Confirmation({
  booking,
  lang,
  t,
  onViewBookings,
  onNewSearch,
}: Props) {
  const money = new Intl.NumberFormat(lang, {
    style: 'currency',
    currency: booking.currency,
  });
  const day = new Intl.DateTimeFormat(lang, { dateStyle: 'medium' });

  return (
    <section
      className="panel"
      aria-label={t.bookingConfirmed}
      aria-live="polite"
    >
      <h2>{t.bookingConfirmed}</h2>
      <p>
        {t.reference}:{' '}
        <strong className="num reference">{booking.booking_reference}</strong>
      </p>
      <p className="muted">
        {t.status}: {t.confirmed}
      </p>
      <div className="summary">
        <strong>{booking.airline}</strong>
        <span className="num">
          {booking.origin} {t.to} {booking.destination}
        </span>
        <span>{day.format(new Date(booking.departure_datetime))}</span>
        <span className="num">
          {t.total}: {money.format(booking.total_price)}
        </span>
      </div>
      <ul className="passenger-list">
        {booking.passengers.map((passenger, index) => (
          <li key={index}>
            {t.passenger} {index + 1}: {passenger.first_name}{' '}
            {passenger.last_name}
          </li>
        ))}
      </ul>
      <p className="muted">{t.virtualNotice}</p>
      <div className="actions">
        <button className="button" type="button" onClick={onViewBookings}>
          {t.viewBookings}
        </button>
        <button className="link-button" type="button" onClick={onNewSearch}>
          {t.backToSearch}
        </button>
      </div>
    </section>
  );
}
