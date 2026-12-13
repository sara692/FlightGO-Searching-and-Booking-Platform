import { useEffect, useState } from 'react';
import AdminAudit from './AdminAudit';
import AdminBookings from './AdminBookings';
import AdminContent from './AdminContent';
import AdminOverview from './AdminOverview';
import AdminSignIn from './AdminSignIn';
import AdminUsers from './AdminUsers';
import { fetchMe, isAdmin, isStaff, logout, type AuthSession } from './api';
import { messages, type Lang, type Messages } from './i18n';
import './App.css';

type Tab = 'overview' | 'users' | 'bookings' | 'content' | 'audit';

const ADMIN_KEY = 'flightgo.admin.token';

export default function AdminApp() {
  const [lang, setLang] = useState<Lang>('en');
  const [session, setSession] = useState<AuthSession | null>(null);
  const [checking, setChecking] = useState(true);
  const [tab, setTab] = useState<Tab>('overview');

  const t = messages[lang];

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  }, [lang]);

  useEffect(() => {
    const token = localStorage.getItem(ADMIN_KEY);
    if (!token) {
      setChecking(false);
      return;
    }
    fetchMe(token)
      .then((user) => {
        if (isStaff(user.role)) {
          setSession({ token, user });
        } else {
          localStorage.removeItem(ADMIN_KEY);
        }
      })
      .catch(() => localStorage.removeItem(ADMIN_KEY))
      .finally(() => setChecking(false));
  }, []);

  function onAuthenticated(next: AuthSession) {
    localStorage.setItem(ADMIN_KEY, next.token);
    setSession(next);
    setTab('overview');
  }

  function signOut() {
    if (session) logout(session.token).catch(() => undefined);
    localStorage.removeItem(ADMIN_KEY);
    setSession(null);
  }

  if (checking) {
    return (
      <main className="admin-signin">
        <p className="message" role="status">
          {t.loading}
        </p>
      </main>
    );
  }

  if (!session) {
    return (
      <div className="app">
        <AdminHeader
          lang={lang}
          onLang={setLang}
          t={t}
          session={null}
          onSignOut={signOut}
        />
        <AdminSignIn onAuthenticated={onAuthenticated} t={t} />
        <footer className="footer">
          <p className="muted">{t.notice}</p>
        </footer>
      </div>
    );
  }

  const tabs: Tab[] = ['overview', 'users', 'bookings'];
  if (isAdmin(session.user.role)) tabs.push('content', 'audit');

  return (
    <div className="app">
      <AdminHeader
        lang={lang}
        onLang={setLang}
        t={t}
        session={session}
        onSignOut={signOut}
      />
      <main className="admin-main">
        <div className="admin-intro">
          <h1>{t.admin.title}</h1>
          <p className="muted">{t.admin.subtitle}</p>
        </div>
        <nav className="admin-tabs" aria-label={t.admin.title}>
          {tabs.map((item) => (
            <button
              key={item}
              className="nav-button"
              type="button"
              aria-current={tab === item ? 'page' : undefined}
              onClick={() => setTab(item)}
            >
              {tabLabel(item, t)}
            </button>
          ))}
        </nav>
        {tab === 'overview' && (
          <AdminOverview token={session.token} lang={lang} t={t} />
        )}
        {tab === 'users' && (
          <AdminUsers
            token={session.token}
            lang={lang}
            t={t}
            role={session.user.role}
          />
        )}
        {tab === 'bookings' && (
          <AdminBookings token={session.token} lang={lang} t={t} />
        )}
        {tab === 'content' && <AdminContent token={session.token} t={t} />}
        {tab === 'audit' && (
          <AdminAudit token={session.token} lang={lang} t={t} />
        )}
      </main>
      <footer className="footer">
        <p className="muted">{t.notice}</p>
      </footer>
    </div>
  );
}

function tabLabel(tab: Tab, t: Messages): string {
  const labels = {
    overview: t.admin.navOverview,
    users: t.admin.navUsers,
    bookings: t.admin.navBookings,
    content: t.admin.navContent,
    audit: t.admin.navAudit,
  };
  return labels[tab];
}

interface HeaderProps {
  lang: Lang;
  onLang: (lang: Lang) => void;
  t: Messages;
  session: AuthSession | null;
  onSignOut: () => void;
}

function AdminHeader({ lang, onLang, t, session, onSignOut }: HeaderProps) {
  return (
    <header className="header">
      <a className="wordmark" href="/">
        FLIGHTGO
      </a>
      <nav aria-label="Primary">
        <span className="muted">{t.admin.title}</span>
      </nav>
      <div className="account">
        {session && (
          <>
            <span className="muted">{session.user.email}</span>
            <button className="nav-button" type="button" onClick={onSignOut}>
              {t.admin.signOut}
            </button>
          </>
        )}
        <select
          className="control"
          aria-label={t.language}
          value={lang}
          onChange={(event) => onLang(event.target.value as Lang)}
        >
          <option value="en">English</option>
          <option value="ar">العربية</option>
        </select>
      </div>
    </header>
  );
}
