import { useState, type FormEvent } from 'react';
import { ApiError, login, register, type AuthSession } from './api';
import type { Messages } from './i18n';

interface Props {
  onAuthenticated: (session: AuthSession) => void;
  onClose: () => void;
  t: Messages;
}

export default function AuthPanel({ onAuthenticated, onClose, t }: Props) {
  const [registering, setRegistering] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    const attempt = registering
      ? register({
          email,
          password,
          first_name: firstName,
          last_name: lastName,
        }).then(() => login(email, password))
      : login(email, password);
    attempt
      .then(onAuthenticated)
      .catch((reason: unknown) => {
        if (reason instanceof ApiError && reason.status === 409) {
          setError(t.emailTaken);
        } else if (reason instanceof ApiError && reason.status === 401) {
          setError(t.invalidCredentials);
        } else {
          setError(t.authError);
        }
      })
      .finally(() => setBusy(false));
  }

  return (
    <section className="panel auth-panel" aria-label={t.account}>
      <div className="panel-head">
        <h2>{registering ? t.registerTitle : t.signInTitle}</h2>
        <button className="link-button" type="button" onClick={onClose}>
          {t.close}
        </button>
      </div>
      <p className="muted">{t.signInHint}</p>
      <form className="form-grid" onSubmit={onSubmit} noValidate>
        {registering && (
          <>
            <label className="field">
              <span>{t.firstName}</span>
              <input
                className="control"
                autoComplete="given-name"
                value={firstName}
                onChange={(event) => setFirstName(event.target.value)}
              />
            </label>
            <label className="field">
              <span>{t.lastName}</span>
              <input
                className="control"
                autoComplete="family-name"
                value={lastName}
                onChange={(event) => setLastName(event.target.value)}
              />
            </label>
          </>
        )}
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
            autoComplete={registering ? 'new-password' : 'current-password'}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        <button className="button" type="submit" disabled={busy}>
          {registering ? t.register : t.signIn}
        </button>
      </form>
      {error && (
        <p className="message error" role="alert">
          {error}
        </p>
      )}
      <button
        className="link-button"
        type="button"
        onClick={() => {
          setRegistering(!registering);
          setError(null);
        }}
      >
        {registering ? t.haveAccount : t.noAccount}
      </button>
    </section>
  );
}
