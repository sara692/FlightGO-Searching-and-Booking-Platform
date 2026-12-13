import { useState, type FormEvent } from 'react';
import {
  createBooking,
  type Booking,
  type FlightOffer,
  type Passenger,
} from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  offer: FlightOffer;
  count: number;
  token: string;
  lang: Lang;
  t: Messages;
  onBooked: (booking: Booking) => void;
  onCancel: () => void;
}

export default function BookingForm({
  offer,
  count,
  token,
  lang,
  t,
  onBooked,
  onCancel,
}: Props) {
  const [names, setNames] = useState<Passenger[]>(() =>
    Array.from({ length: count }, () => ({ first_name: '', last_name: '' })),
  );
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const number = new Intl.NumberFormat(lang);
  const money = new Intl.NumberFormat(lang, {
    style: 'currency',
    currency: offer.currency,
  });
  const day = new Intl.DateTimeFormat(lang, { dateStyle: 'medium' });

  function update(index: number, field: keyof Passenger, value: string) {
    setNames((current) =>
      current.map((passenger, position) =>
        position === index ? { ...passenger, [field]: value } : passenger,
      ),
    );
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const passengers = names.map((passenger) => ({
      first_name: passenger.first_name.trim(),
      last_name: passenger.last_name.trim(),
    }));
    if (
      passengers.some(
        (passenger) => !passenger.first_name || !passenger.last_name,
      )
    ) {
      setError(t.passengerNames);
      return;
    }
    setError(null);
    setBusy(true);
    createBooking(token, {
      flight_offer_id: offer.id,
      travel_date: offer.departure_datetime.slice(0, 10),
      passengers,
      source: offer.source,
      airline: offer.airline,
      origin: offer.origin_airport.iata_code,
      destination: offer.destination_airport.iata_code,
      departure_datetime: offer.departure_datetime,
      arrival_datetime: offer.arrival_datetime,
      duration_minutes: offer.duration_minutes,
      stops: offer.stops,
      price: offer.price,
      currency: offer.currency,
    })
      .then(onBooked)
      .catch(() => setError(t.bookingError))
      .finally(() => setBusy(false));
  }

  return (
    <section className="panel" aria-label={t.bookingSummary}>
      <div className="panel-head">
        <h2>{t.bookingTitle}</h2>
        <button className="link-button" type="button" onClick={onCancel}>
          {t.backToSearch}
        </button>
      </div>
      <div className="summary">
        <strong>{offer.airline}</strong>
        <span className="num">
          {offer.origin_airport.iata_code} {t.to}{' '}
          {offer.destination_airport.iata_code}
        </span>
        <span>{day.format(new Date(offer.departure_datetime))}</span>
        <span className="num">
          {t.totalPrice}: {money.format(offer.price * count)}
        </span>
      </div>
      <form className="form-grid" onSubmit={onSubmit} noValidate>
        {names.map((passenger, index) => (
          <fieldset className="passenger" key={index}>
            <legend>
              {t.passenger} {number.format(index + 1)}
            </legend>
            <label className="field">
              <span>{t.firstName}</span>
              <input
                className="control"
                aria-label={`${t.passenger} ${index + 1} ${t.firstName}`}
                value={passenger.first_name}
                onChange={(event) =>
                  update(index, 'first_name', event.target.value)
                }
              />
            </label>
            <label className="field">
              <span>{t.lastName}</span>
              <input
                className="control"
                aria-label={`${t.passenger} ${index + 1} ${t.lastName}`}
                value={passenger.last_name}
                onChange={(event) =>
                  update(index, 'last_name', event.target.value)
                }
              />
            </label>
          </fieldset>
        ))}
        <button className="button" type="submit" disabled={busy}>
          {t.confirmBooking}
        </button>
      </form>
      {error && (
        <p className="message error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
