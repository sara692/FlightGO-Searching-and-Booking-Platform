import { useEffect, useState } from 'react';
import { fetchOverview, type Overview } from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  token: string;
  lang: Lang;
  t: Messages;
}

export default function AdminOverview({ token, lang, t }: Props) {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [status, setStatus] = useState<'loading' | 'done' | 'error'>('loading');

  useEffect(() => {
    fetchOverview(token)
      .then((data) => {
        setOverview(data);
        setStatus('done');
      })
      .catch(() => setStatus('error'));
  }, [token]);

  if (status === 'loading') {
    return (
      <p className="message" role="status">
        {t.loading}
      </p>
    );
  }

  if (status === 'error' || !overview) {
    return (
      <p className="message error" role="alert">
        {t.admin.loadError}
      </p>
    );
  }

  const money = new Intl.NumberFormat(lang, {
    style: 'currency',
    currency: overview.currency,
  });
  const number = new Intl.NumberFormat(lang);

  const metrics = [
    { label: t.admin.metricUsers, value: number.format(overview.users) },
    {
      label: t.admin.metricActive,
      value: number.format(overview.active_users),
    },
    { label: t.admin.metricStaff, value: number.format(overview.staff) },
    { label: t.admin.metricBookings, value: number.format(overview.bookings) },
    { label: t.admin.metricRevenue, value: money.format(overview.revenue) },
  ];
  const statuses = Object.entries(overview.bookings_by_status);

  return (
    <section className="admin-section" aria-label={t.admin.navOverview}>
      <ul className="metrics">
        {metrics.map((metric) => (
          <li className="metric" key={metric.label}>
            <span className="muted">{metric.label}</span>
            <strong className="num">{metric.value}</strong>
          </li>
        ))}
      </ul>
      <div className="panel">
        <h2>{t.admin.bookingsByStatus}</h2>
        {statuses.length === 0 ? (
          <p className="muted">{t.admin.emptyBookings}</p>
        ) : (
          <ul className="status-list">
            {statuses.map(([name, count]) => (
              <li key={name}>
                <span>{name}</span>
                <strong className="num">{number.format(count)}</strong>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
