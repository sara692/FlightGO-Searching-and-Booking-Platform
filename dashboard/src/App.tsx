import { useEffect, useState, type FormEvent } from 'react';
import './App.css';
import AirportPicker from './AirportPicker';
import AuthPanel from './AuthPanel';
import BookingForm from './BookingForm';
import BookingsList from './BookingsList';
import Confirmation from './Confirmation';
import FlightCard from './FlightCard';
import {
  fetchBookings,
  fetchContent,
  fetchMe,
  logout,
  searchFlights,
  type Airport,
  type AuthSession,
  type Booking,
  type FlightOffer,
} from './api';
import { messages, type Lang } from './i18n';

type SortKey = 'price' | 'duration' | 'departure';
type Status = 'idle' | 'loading' | 'done' | 'error';
type View = 'search' | 'booking' | 'confirmation' | 'bookings';

const SESSION_KEY = 'flightgo.token';

const SORTERS: Record<SortKey, (a: FlightOffer, b: FlightOffer) => number> = {
  price: (a, b) => a.price - b.price,
  duration: (a, b) => a.duration_minutes - b.duration_minutes,
  departure: (a, b) => a.departure_datetime.localeCompare(b.departure_datetime),
};

const PASSENGER_OPTIONS = Array.from({ length: 9 }, (_, index) => index + 1);

export default function App() {
  const [lang, setLang] = useState<Lang>('en');
  const [origin, setOrigin] = useState<Airport | null>(null);
  const [destination, setDestination] = useState<Airport | null>(null);
  const [date, setDate] = useState('');
  const [passengers, setPassengers] = useState(1);
  const [sort, setSort] = useState<SortKey>('price');
  const [flights, setFlights] = useState<FlightOffer[]>([]);
  const [status, setStatus] = useState<Status>('idle');
  const [formError, setFormError] = useState<string | null>(null);
  const [view, setView] = useState<View>('search');
  const [session, setSession] = useState<AuthSession | null>(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [pendingOffer, setPendingOffer] = useState<FlightOffer | null>(null);
  const [selectedOffer, setSelectedOffer] = useState<FlightOffer | null>(null);
  const [confirmation, setConfirmation] = useState<Booking | null>(null);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [bookingsStatus, setBookingsStatus] = useState<
    'loading' | 'done' | 'error'
  >('loading');
  const [announcement, setAnnouncement] = useState('');

  const t = messages[lang];
  const today = new Date().toLocaleDateString('en-CA');

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  }, [lang]);

  useEffect(() => {
    const token = localStorage.getItem(SESSION_KEY);
    if (!token) return;
    fetchMe(token)
      .then((user) => setSession({ token, user }))
      .catch(() => localStorage.removeItem(SESSION_KEY));
  }, []);

  useEffect(() => {
    fetchContent()
      .then((content) => setAnnouncement(content.body))
      .catch(() => undefined);
  }, []);

  function goToSearch() {
    setView('search');
    setAuthOpen(false);
    setSelectedOffer(null);
    setConfirmation(null);
  }

  function openAuth(offer: FlightOffer | null) {
    setPendingOffer(offer);
    setAuthOpen(true);
  }

  function onAuthenticated(next: AuthSession) {
    localStorage.setItem(SESSION_KEY, next.token);
    setSession(next);
    setAuthOpen(false);
    if (pendingOffer) {
      setSelectedOffer(pendingOffer);
      setPendingOffer(null);
      setView('booking');
    }
  }

  function signOut() {
    if (session) {
      logout(session.token).catch(() => undefined);
    }
    localStorage.removeItem(SESSION_KEY);
    setSession(null);
    setBookings([]);
    goToSearch();
  }

  function openBookings() {
    if (!session) return;
    setView('bookings');
    setAuthOpen(false);
    setBookingsStatus('loading');
    fetchBookings(session.token)
      .then((items) => {
        setBookings(items);
        setBookingsStatus('done');
      })
      .catch(() => setBookingsStatus('error'));
  }

  function startBooking(offer: FlightOffer) {
    if (!session) {
      openAuth(offer);
      return;
    }
    setSelectedOffer(offer);
    setView('booking');
  }

  function onBooked(booking: Booking) {
    setConfirmation(booking);
    setSelectedOffer(null);
    setView('confirmation');
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!origin || !destination || !date) {
      setFormError(t.chooseAll);
      return;
    }
    if (origin.iata_code === destination.iata_code) {
      setFormError(t.differentAirports);
      return;
    }
    setFormError(null);
    setStatus('loading');
    searchFlights(origin.iata_code, destination.iata_code, date)
      .then((offers) => {
        setFlights(offers);
        setStatus('done');
      })
      .catch(() => setStatus('error'));
  }

  const sorted = [...flights].sort(SORTERS[sort]);

  return (
    <div className="app">
      <header className="header">
        <a className="wordmark" href="#search" onClick={goToSearch}>
          FLIGHTGO
        </a>
        <nav aria-label="Primary">
          <button className="nav-button" type="button" onClick={goToSearch}>
            {t.nav}
          </button>
          {session && (
            <button className="nav-button" type="button" onClick={openBookings}>
              {t.myBookings}
            </button>
          )}
        </nav>
        <div className="account">
          {session ? (
            <>
              <span className="muted">{session.user.first_name}</span>
              <button className="nav-button" type="button" onClick={signOut}>
                {t.signOut}
              </button>
            </>
          ) : (
            <button
              className="nav-button"
              type="button"
              onClick={() => openAuth(null)}
            >
              {t.signIn}
            </button>
          )}
          <select
            className="control"
            aria-label={t.language}
            value={lang}
            onChange={(event) => setLang(event.target.value as Lang)}
          >
            <option value="en">English</option>
            <option value="ar">العربية</option>
          </select>
        </div>
      </header>

      <main>
        {announcement && (
          <p className="announcement" role="status">
            {announcement}
          </p>
        )}
        {authOpen && (
          <AuthPanel
            onAuthenticated={onAuthenticated}
            onClose={() => {
              setAuthOpen(false);
              setPendingOffer(null);
            }}
            t={t}
          />
        )}

        {view === 'search' && (
          <>
            <section className="hero" id="search">
              <h1>{t.title}</h1>
              <p className="muted">{t.subtitle}</p>
              <form className="search-panel" onSubmit={onSubmit} noValidate>
                <AirportPicker
                  label={t.from}
                  selected={origin}
                  onSelect={setOrigin}
                  placeholder={t.searchAirport}
                  t={t}
                />
                <AirportPicker
                  label={t.to}
                  selected={destination}
                  onSelect={setDestination}
                  placeholder={t.searchAirport}
                  t={t}
                />
                <label className="field">
                  <span>{t.departureDate}</span>
                  <input
                    className="control"
                    type="date"
                    aria-label={t.departureDate}
                    min={today}
                    value={date}
                    onChange={(event) => setDate(event.target.value)}
                  />
                </label>
                <label className="field">
                  <span>{t.passengers}</span>
                  <select
                    className="control"
                    aria-label={t.passengers}
                    value={passengers}
                    onChange={(event) =>
                      setPassengers(Number(event.target.value))
                    }
                  >
                    {PASSENGER_OPTIONS.map((count) => (
                      <option key={count} value={count}>
                        {new Intl.NumberFormat(lang).format(count)}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  className="button"
                  type="submit"
                  disabled={status === 'loading'}
                >
                  {t.search}
                </button>
              </form>
              {formError && (
                <p className="message error" role="alert">
                  {formError}
                </p>
              )}
            </section>

            <section className="results" aria-live="polite">
              {status === 'loading' && (
                <p className="message" role="status">
                  {t.searching}
                </p>
              )}
              {status === 'error' && (
                <p className="message error" role="alert">
                  {t.error}
                </p>
              )}
              {status === 'done' && flights.length === 0 && (
                <p className="message" role="status">
                  {t.empty}
                </p>
              )}
              {status === 'done' && flights.length > 0 && (
                <>
                  <div className="results-bar">
                    <h2>{t.results}</h2>
                    <label className="field inline">
                      <span>{t.sortBy}</span>
                      <select
                        className="control"
                        value={sort}
                        onChange={(event) =>
                          setSort(event.target.value as SortKey)
                        }
                      >
                        <option value="price">{t.sortPrice}</option>
                        <option value="duration">{t.sortDuration}</option>
                        <option value="departure">{t.sortDeparture}</option>
                      </select>
                    </label>
                  </div>
                  <ul className="cards">
                    {sorted.map((offer) => (
                      <FlightCard
                        key={offer.id}
                        offer={offer}
                        lang={lang}
                        passengers={passengers}
                        t={t}
                        onBook={() => startBooking(offer)}
                      />
                    ))}
                  </ul>
                </>
              )}
            </section>
          </>
        )}

        {view === 'booking' && selectedOffer && session && (
          <BookingForm
            offer={selectedOffer}
            count={passengers}
            token={session.token}
            lang={lang}
            t={t}
            onBooked={onBooked}
            onCancel={goToSearch}
          />
        )}

        {view === 'confirmation' && confirmation && (
          <Confirmation
            booking={confirmation}
            lang={lang}
            t={t}
            onViewBookings={openBookings}
            onNewSearch={goToSearch}
          />
        )}

        {view === 'bookings' && (
          <BookingsList
            bookings={bookings}
            status={bookingsStatus}
            lang={lang}
            t={t}
          />
        )}
      </main>

      <footer className="footer">
        <span className="wordmark">FLIGHTGO</span>
        <p className="muted">{t.notice}</p>
      </footer>
    </div>
  );
}
