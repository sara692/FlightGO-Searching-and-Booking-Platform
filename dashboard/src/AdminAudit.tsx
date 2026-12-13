import { useEffect, useState } from 'react';
import { fetchAuditEvents, type AuditEvent } from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  token: string;
  lang: Lang;
  t: Messages;
}

export default function AdminAudit({ token, lang, t }: Props) {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [status, setStatus] = useState<'loading' | 'done' | 'error'>('loading');

  const when = new Intl.DateTimeFormat(lang, {
    dateStyle: 'medium',
    timeStyle: 'short',
  });

  useEffect(() => {
    fetchAuditEvents(token)
      .then((data) => {
        setEvents(data);
        setStatus('done');
      })
      .catch(() => setStatus('error'));
  }, [token]);

  return (
    <section className="admin-section" aria-label={t.admin.navAudit}>
      <h2>{t.admin.navAudit}</h2>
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
      {status === 'done' && events.length === 0 && (
        <p className="message" role="status">
          {t.admin.auditEmpty}
        </p>
      )}
      {status === 'done' && events.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">{t.admin.when}</th>
                <th scope="col">{t.admin.actor}</th>
                <th scope="col">{t.admin.action}</th>
                <th scope="col">{t.admin.target}</th>
                <th scope="col">{t.admin.detail}</th>
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <tr key={event.id}>
                  <td>{when.format(new Date(`${event.created_at}Z`))}</td>
                  <td>{event.actor_email}</td>
                  <td>{event.action}</td>
                  <td>{event.target}</td>
                  <td>{event.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
