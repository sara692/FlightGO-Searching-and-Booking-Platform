import type { FlightOffer } from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  offer: FlightOffer;
  lang: Lang;
  passengers: number;
  t: Messages;
  onBook: () => void;
}

export default function FlightCard({
  offer,
  lang,
  passengers,
  t,
  onBook,
}: Props) {
  const number = new Intl.NumberFormat(lang);
  const money = new Intl.NumberFormat(lang, {
    style: 'currency',
    currency: offer.currency,
  });
  const time = new Intl.DateTimeFormat(lang, {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  });
  const day = new Intl.DateTimeFormat(lang, { dateStyle: 'medium' });
  const departure = new Date(offer.departure_datetime);
  const arrival = new Date(offer.arrival_datetime);
  const hours = Math.floor(offer.duration_minutes / 60);
  const minutes = offer.duration_minutes % 60;

  return (
    <li className="card">
      <div className="card-airline">
        <strong>{offer.airline}</strong>
        <span className="muted">{day.format(departure)}</span>
      </div>
      <div className="card-route">
        <div className="card-stop">
          <strong className="num">{time.format(departure)}</strong>
          <span className="muted">{offer.origin_airport.iata_code}</span>
        </div>
        <div className="card-path">
          <span className="num">
            {number.format(hours)}
            {t.hours} {number.format(minutes)}
            {t.minutes}
          </span>
          <span className="muted">
            {offer.stops === 0
              ? t.nonstop
              : `${t.stops}: ${number.format(offer.stops)}`}
          </span>
        </div>
        <div className="card-stop">
          <strong className="num">{time.format(arrival)}</strong>
          <span className="muted">{offer.destination_airport.iata_code}</span>
        </div>
      </div>
      <div className="card-price">
        <strong className="num">{money.format(offer.price)}</strong>
        <span className="muted">{t.perPassenger}</span>
        {passengers > 1 && (
          <span className="num">
            {t.total}: {money.format(offer.price * passengers)}
          </span>
        )}
        <button className="button" type="button" onClick={onBook}>
          {t.select}
        </button>
      </div>
    </li>
  );
}
