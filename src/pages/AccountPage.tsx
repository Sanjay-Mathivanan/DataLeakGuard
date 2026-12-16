import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { changePassword, getAccountHistory, getDatasets, getModels } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { formatDateTime, ListPagination, shortIdentifier } from '../components/common/ListPagination';

export const AccountPage: React.FC = () => {
  const { user, updateProfile, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState(user?.name ?? '');
  const [email, setEmail] = useState(user?.email ?? '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [events, setEvents] = useState<Array<Record<string, unknown>>>([]);
  const [entityNames, setEntityNames] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  const [activityPage, setActivityPage] = useState(1);
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    try { return window.localStorage.getItem('dlcv.workspace.theme') === 'dark' ? 'dark' : 'light'; }
    catch { return 'light'; }
  });
  const activityPageSize = 10;

  const changeTheme = (next: 'light' | 'dark') => {
    setTheme(next);
    window.dispatchEvent(new CustomEvent('dlcv:theme-change', { detail: next }));
  };

  useEffect(() => {
    const onThemeChange = (event: Event) => {
      const next = (event as CustomEvent<unknown>).detail;
      if (next === 'light' || next === 'dark') setTheme(next);
    };
    window.addEventListener('dlcv:theme-change', onThemeChange);
    return () => window.removeEventListener('dlcv:theme-change', onThemeChange);
  }, []);

  useEffect(() => {
    if (!user) return;
    setName(user.name);
    setEmail(user.email);
    getAccountHistory()
      .then(setEvents)
      .catch(() => setError('Account history could not be loaded.'));
    void Promise.all([
      getDatasets().catch(() => []),
      getModels().catch(() => []),
    ]).then(([datasets, models]) => setEntityNames(Object.fromEntries([
      ...datasets.map((dataset) => [dataset.id, dataset.name] as const),
      ...models.map((model) => [model.id, model.name] as const),
    ])));
  }, [user]);

  const saveProfile = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    setMessage('');
    try {
      await updateProfile(name, email);
      setMessage('Profile updated.');
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Profile update failed.');
    } finally {
      setSaving(false);
    }
  };

  const savePassword = async (event: React.FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    setMessage('');
    try {
      await changePassword(currentPassword, newPassword);
      setMessage('Password changed. Your current session was revoked; sign in again.');
      setCurrentPassword('');
      setNewPassword('');
      await refreshUser();
      navigate('/login');
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Password change failed.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <header><h1 className="text-2xl font-bold text-slate-900">Settings</h1><p className="mt-1 text-xs text-slate-500">Profile, password and activity.</p>
          </header>
      {(error || message) && <p role={error ? 'alert' : 'status'} className={`rounded-lg p-3 text-xs ${error ? 'bg-rose-50 text-rose-800' : 'bg-emerald-50 text-emerald-800'}`}>{error || message}</p>}
      <nav aria-label="Account sections" className="flex flex-wrap gap-4"><a className="text-link" href="#profile">Profile</a><a className="text-link" href="#password">Password</a><a className="text-link" href="#activity">Activity history</a></nav>
      <div className="grid lg:grid-cols-2 gap-5">
        <form id="profile" onSubmit={saveProfile} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold">Account profile</h2>
          <label className="block text-xs">Display name<input value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} className="mt-1 w-full rounded-lg border border-slate-200 p-2" /></label>
          <label className="block text-xs">Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={320} className="mt-1 w-full rounded-lg border border-slate-200 p-2" /></label>
          <p className="text-[11px] text-slate-500">Account created: {user?.createdAt ? new Date(user.createdAt).toLocaleString() : 'Unavailable'}</p>
          <button disabled={saving} className="rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50 button-primary">Save profile</button>
        </form>
        <form id="password" onSubmit={savePassword} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold">Change password</h2>
          <label className="block text-xs">Current password<input type="password" autoComplete="current-password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} required className="mt-1 w-full rounded-lg border border-slate-200 p-2" /></label>
          <label className="block text-xs">New password (at least 12 characters)<input type="password" autoComplete="new-password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} minLength={12} required className="mt-1 w-full rounded-lg border border-slate-200 p-2" /></label>
          <button disabled={saving} className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 disabled:opacity-50">Change password</button>
        </form>
      </div>
      <section className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5">
        <h2 className="text-sm font-semibold">Workspace appearance</h2>
        <p className="mt-1 text-xs text-slate-600">Theme preference is saved on this device. You can also switch it from the application header.</p>
        <fieldset className="mt-3 flex flex-wrap gap-3"><legend className="sr-only">Workspace theme</legend>
          {(['light', 'dark'] as const).map(option => <label key={option} className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-lg border border-[var(--line)] px-3 text-sm capitalize">
            <input type="radio" name="workspace-theme" value={option} checked={theme === option} onChange={() => changeTheme(option)} />{option} theme
          </label>)}
        </fieldset>
      </section>
      <section id="activity" className="rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-100 p-5"><h2 className="text-sm font-semibold">Account history</h2><p className="mt-1 text-xs text-slate-500">Events recorded since persistent activity tracking was enabled.</p></div>
        {events.length === 0 ? <p className="p-5 text-sm text-slate-500">No recorded account events.</p> : <div className="divide-y divide-slate-100">
          {events.slice((activityPage - 1) * activityPageSize, activityPage * activityPageSize).map((item, index) => {
            const relatedId = String(item.datasetId ?? item.modelArtifactId ?? item.modelId ?? '');
            const related = String(item.datasetName ?? item.modelName ?? entityNames[relatedId] ?? relatedId);
            return <article key={String(item.id ?? index)} className="flex flex-wrap items-start justify-between gap-3 px-4 py-3">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-slate-800">{String(item.eventType ?? 'Activity').replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())}</p>
                {related && <p className="mt-0.5 truncate text-sm text-slate-600">{String(item.datasetName ?? item.modelName ?? shortIdentifier(related))}</p>}
                <time className="mt-0.5 block text-xs text-slate-500">{formatDateTime(item.createdAt ? String(item.createdAt) : null)}</time>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-sm text-slate-700">{String(item.outcome ?? 'Status unavailable').replaceAll('_', ' ')}</span>
                <details><summary className="text-xs">Details</summary><pre className="mt-2 max-w-[min(80vw,32rem)] overflow-auto whitespace-pre-wrap break-words rounded bg-slate-50 p-3 text-xs">{JSON.stringify(item, null, 2)}</pre></details>
              </div>
            </article>;
          })}
          <ListPagination page={activityPage} pages={Math.max(1, Math.ceil(events.length / activityPageSize))} total={events.length} onPage={setActivityPage} />
        </div>}
      </section>
    </div>
  );
};
