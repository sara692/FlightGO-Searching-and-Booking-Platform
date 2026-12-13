import { useEffect, useState, type FormEvent } from 'react';
import {
  ApiError,
  fetchAdminUsers,
  updateAdminUser,
  type AdminUser,
  type AdminUserUpdate,
  type Role,
} from './api';
import type { Lang, Messages } from './i18n';

interface Props {
  token: string;
  lang: Lang;
  t: Messages;
  role: Role;
}

export default function AdminUsers({ token, lang, t, role }: Props) {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState<'loading' | 'done' | 'error'>('loading');
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState<number | null>(null);

  const number = new Intl.NumberFormat(lang);
  const money = (currency: string) =>
    new Intl.NumberFormat(lang, { style: 'currency', currency });
  const canEdit = role === 'admin' || role === 'super_admin';

  function load(search: string) {
    setStatus('loading');
    fetchAdminUsers(token, search)
      .then((data) => {
        setUsers(data);
        setStatus('done');
      })
      .catch(() => setStatus('error'));
  }

  useEffect(() => {
    load('');
    // The token identifies the session; searches are triggered by the form.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  function search(event: FormEvent) {
    event.preventDefault();
    load(query);
  }

  function change(user: AdminUser, update: AdminUserUpdate) {
    setError(null);
    setSaving(user.id);
    updateAdminUser(token, user.id, update)
      .then((next) =>
        setUsers((current) =>
          current.map((item) => (item.id === next.id ? next : item)),
        ),
      )
      .catch((reason: unknown) => {
        setError(
          reason instanceof ApiError && reason.status === 403
            ? t.admin.noAccess
            : t.admin.saveError,
        );
      })
      .finally(() => setSaving(null));
  }

  function roleLabel(value: Role): string {
    const labels: Record<Role, string> = {
      customer: t.admin.roleCustomer,
      support: t.admin.roleSupport,
      admin: t.admin.roleAdmin,
      super_admin: t.admin.roleSuperAdmin,
    };
    return labels[value];
  }

  return (
    <section className="admin-section" aria-label={t.admin.navUsers}>
      <form className="admin-search" onSubmit={search} role="search">
        <label className="field">
          <span>{t.admin.searchUsers}</span>
          <input
            className="control"
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </label>
        <button className="button" type="submit">
          {t.admin.searchUsers}
        </button>
      </form>
      {error && (
        <p className="message error" role="alert">
          {error}
        </p>
      )}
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
      {status === 'done' && users.length === 0 && (
        <p className="message" role="status">
          {t.admin.emptyUsers}
        </p>
      )}
      {status === 'done' && users.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">{t.firstName}</th>
                <th scope="col">{t.email}</th>
                <th scope="col">{t.admin.role}</th>
                <th scope="col">{t.admin.active}</th>
                <th scope="col">{t.admin.bookingCount}</th>
                <th scope="col">{t.admin.spend}</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.id}>
                  <td>
                    {user.first_name} {user.last_name}
                  </td>
                  <td>{user.email}</td>
                  <td>
                    {canEdit ? (
                      <select
                        className="control"
                        aria-label={`${t.admin.role} ${user.email}`}
                        value={user.role}
                        disabled={saving === user.id}
                        onChange={(event) =>
                          change(user, {
                            role: event.target.value as Role,
                            is_active: user.is_active,
                          })
                        }
                      >
                        <option value="customer">{t.admin.roleCustomer}</option>
                        <option value="support">{t.admin.roleSupport}</option>
                        <option value="admin">{t.admin.roleAdmin}</option>
                        <option value="super_admin">
                          {t.admin.roleSuperAdmin}
                        </option>
                      </select>
                    ) : (
                      roleLabel(user.role)
                    )}
                  </td>
                  <td>
                    <button
                      className="link-button"
                      type="button"
                      disabled={!canEdit || saving === user.id}
                      onClick={() =>
                        change(user, {
                          role: user.role,
                          is_active: !user.is_active,
                        })
                      }
                    >
                      {user.is_active ? t.admin.disable : t.admin.enable}
                    </button>
                    {!user.is_active && (
                      <span className="tag"> {t.admin.disabled}</span>
                    )}
                  </td>
                  <td className="num">{number.format(user.booking_count)}</td>
                  <td className="num">
                    {money('USD').format(user.total_spend)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
