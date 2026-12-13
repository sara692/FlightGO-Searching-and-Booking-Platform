import { useEffect, useState, type FormEvent } from 'react';
import { fetchContent, saveContent } from './api';
import type { Messages } from './i18n';

interface Props {
  token: string;
  t: Messages;
}

export default function AdminContent({ token, t }: Props) {
  const [body, setBody] = useState('');
  const [status, setStatus] = useState<'loading' | 'done' | 'error'>('loading');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    fetchContent()
      .then((content) => {
        setBody(content.body);
        setStatus('done');
      })
      .catch(() => setStatus('error'));
  }, []);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    setMessage(null);
    setSaving(true);
    saveContent(token, body)
      .then(() => setMessage(t.admin.saved))
      .catch(() => setMessage(t.admin.saveError))
      .finally(() => setSaving(false));
  }

  return (
    <section className="admin-section" aria-label={t.admin.navContent}>
      <h2>{t.admin.announcement}</h2>
      <p className="muted">{t.admin.announcementHint}</p>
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
      {status === 'done' && (
        <form className="admin-content-form" onSubmit={onSubmit}>
          <label className="field">
            <span>{t.admin.announcement}</span>
            <textarea
              className="control"
              rows={4}
              value={body}
              onChange={(event) => setBody(event.target.value)}
            />
          </label>
          <button className="button" type="submit" disabled={saving}>
            {t.admin.save}
          </button>
        </form>
      )}
      {message && (
        <p
          className={message === t.admin.saved ? 'message' : 'message error'}
          role={message === t.admin.saved ? 'status' : 'alert'}
        >
          {message}
        </p>
      )}
    </section>
  );
}
