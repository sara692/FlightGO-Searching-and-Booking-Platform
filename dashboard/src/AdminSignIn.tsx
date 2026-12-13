import { useState, type FormEvent } from 'react';
import { ApiError, isStaff, login, logout, type AuthSession } from './api';
import type { Messages } from './i18n';

interface Props {
  onAuthenticated: (session: AuthSession) => void;
  t: Messages;
}

export default function AdminSignIn({ onAuthenticated, t }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    login(email, password)
      .then((session) => {
        if (!isStaff(session.user.role)) {
          logout(session.token).catch(() => undefined);
          setError(t.admin.wrongRole);
          return;
        }
        onAuthenticated(session);
      })
      .catch((reason: unknown) => {
        if (reason instanceof ApiError && reason.status === 401) {
          setError(t.invalidCredentials);
        } else {
          setError(t.authError);
        }
      })
      .finally(() => setBusy(false));
  }

  return (
    <main className="admin-signin">
      <section className="panel" aria-label={t.admin.signInTitle}>
        <h1>{t.admin.title}</h1>
        <p className="muted">{t.admin.signInHint}</p>
        <form className="form-grid" onSubmit={onSubmit} noValidate>
          <label className="field">
            <span>{t.email}</span>
            <input
              className="control"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <label className="field">
            <span>{t.password}</span>
            <input
              className="control"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          <button className="button" type="submit" disabled={busy}>
            {t.admin.signInTitle}
          </button>
        </form>
        {error && (
          <p className="message error" role="alert">
            {error}
          </p>
        )}
      </section>
    </main>
  );
}
