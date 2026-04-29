import React, { useMemo, useState } from 'react';
import {
  Activity,
  BadgeAlert,
  BadgeCheck,
  Bot,
  Cable,
  MessageSquareText,
  RefreshCcw,
  Route,
  Send,
  Truck,
  Users,
} from 'lucide-react';
import { useRealtimeShowcase } from '../hooks/useRealtimeShowcase';

const statusStyles = {
  clean: 'bg-emerald-50 text-emerald-700 border border-emerald-200',
  needs_review: 'bg-amber-50 text-amber-700 border border-amber-200',
  rejected: 'bg-rose-50 text-rose-700 border border-rose-200',
};

const streamStyles = {
  live: 'bg-emerald-50 text-emerald-700 border border-emerald-200',
  connecting: 'bg-blue-50 text-blue-700 border border-blue-200',
  disconnected: 'bg-rose-50 text-rose-700 border border-rose-200',
};

const formatDateTime = (value) => {
  if (!value) {
    return 'No data yet';
  }

  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }

  return parsed.toLocaleString();
};

const RealtimeShowcase = () => {
  const { snapshot, loading, submitting, error, streamStatus, submitMessage, resetSession } = useRealtimeShowcase();
  const [form, setForm] = useState({
    sender: 'Realtime demo',
    date: new Date().toISOString().slice(0, 16),
    text: '',
    useLlm: false,
  });

  const statCards = useMemo(() => ([
    {
      title: 'Messages in session',
      value: snapshot.stats.totalMessages,
      icon: MessageSquareText,
      accent: 'bg-slate-900 text-white',
    },
    {
      title: 'Parsed offers',
      value: snapshot.stats.totalOffers,
      icon: Route,
      accent: 'bg-blue-600 text-white',
    },
    {
      title: 'Clean offers',
      value: snapshot.stats.cleanOffers,
      icon: BadgeCheck,
      accent: 'bg-emerald-600 text-white',
    },
    {
      title: 'Unique contacts',
      value: snapshot.stats.uniqueContacts,
      icon: Users,
      accent: 'bg-orange-500 text-white',
    },
  ]), [snapshot.stats]);

  const handleChange = (field) => (event) => {
    const value = field === 'useLlm' ? event.target.checked : event.target.value;
    setForm((current) => ({
      ...current,
      [field]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    try {
      await submitMessage({
        message: {
          from: form.sender.trim() || 'Realtime demo',
          date: form.date ? new Date(form.date).toISOString() : new Date().toISOString(),
          text: form.text,
        },
        useLlm: form.useLlm,
      });

      setForm((current) => ({
        ...current,
        text: '',
        date: new Date().toISOString().slice(0, 16),
      }));
    } catch {
      // Request state is already reflected by the hook.
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
        <div className="space-y-2">
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-900">Real Time Showcase</h1>
            <span className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ${streamStyles[streamStatus] || streamStyles.connecting}`}>
              <Cable size={14} className="mr-2" />
              {streamStatus === 'live' ? 'Live stream connected' : streamStatus === 'disconnected' ? 'Stream disconnected' : 'Connecting to stream'}
            </span>
          </div>
          <p className="max-w-3xl text-sm text-slate-600">
            Send a new Telegram-style message, parse it through the Python pipeline in realtime, and watch the live session
            stats update without relying on static export files.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600 shadow-sm">
            <div className="font-medium text-slate-900">Last update</div>
            <div>{formatDateTime(snapshot.lastUpdatedAt)}</div>
          </div>
          <button
            type="button"
            onClick={resetSession}
            className="inline-flex items-center rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-medium text-slate-700 shadow-sm transition hover:border-slate-300 hover:bg-slate-50"
          >
            <RefreshCcw size={16} className="mr-2" />
            Reset live session
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.title} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-500">{card.title}</p>
                  <p className="mt-3 text-3xl font-semibold text-slate-900">{card.value}</p>
                </div>
                <div className={`rounded-2xl p-3 ${card.accent}`}>
                  <Icon size={20} />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <form onSubmit={handleSubmit} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold text-slate-900">Push a fresh Telegram message</h2>
              <p className="mt-1 text-sm text-slate-500">
                This message goes to the new realtime endpoint, gets parsed by Python, and is added to the live session.
              </p>
            </div>
            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
              {snapshot.connection.liveClients} live client{snapshot.connection.liveClients === 1 ? '' : 's'}
            </span>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <label className="space-y-2 text-sm text-slate-600">
              <span className="font-medium text-slate-900">Sender</span>
              <input
                value={form.sender}
                onChange={handleChange('sender')}
                className="w-full rounded-2xl border border-slate-200 px-4 py-3 outline-none transition focus:border-blue-500"
                placeholder="Sender name"
              />
            </label>

            <label className="space-y-2 text-sm text-slate-600">
              <span className="font-medium text-slate-900">Message date</span>
              <input
                type="datetime-local"
                value={form.date}
                onChange={handleChange('date')}
                className="w-full rounded-2xl border border-slate-200 px-4 py-3 outline-none transition focus:border-blue-500"
              />
            </label>
          </div>

          <label className="mt-4 block space-y-2 text-sm text-slate-600">
            <span className="font-medium text-slate-900">Telegram message text</span>
            <textarea
              value={form.text}
              onChange={handleChange('text')}
              rows={8}
              className="w-full rounded-3xl border border-slate-200 px-4 py-4 outline-none transition focus:border-blue-500"
              placeholder="Example: Astana Almaty ref 20t 87061615227 350000 tg"
              required
            />
          </label>

          <div className="mt-4 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <label className="inline-flex items-center gap-3 rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={form.useLlm}
                onChange={handleChange('useLlm')}
                className="h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
              />
              <Bot size={16} />
              Enable Gemini fallback for low-confidence offers
            </label>

            <button
              type="submit"
              disabled={submitting || loading}
              className="inline-flex items-center justify-center rounded-2xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Send size={16} className="mr-2" />
              {submitting ? 'Processing message...' : 'Send to realtime showcase'}
            </button>
          </div>
        </form>

        <div className="space-y-6">
          <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2">
              <Activity size={18} className="text-blue-600" />
              <h2 className="text-lg font-semibold text-slate-900">Live session stats</h2>
            </div>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-sm text-slate-500">Average rate</div>
                <div className="mt-2 text-2xl font-semibold text-slate-900">
                  {snapshot.stats.averageRate ? snapshot.stats.averageRate.toLocaleString() : 0}
                </div>
              </div>
              <div className="rounded-2xl bg-slate-50 p-4">
                <div className="text-sm text-slate-500">Needs review</div>
                <div className="mt-2 text-2xl font-semibold text-slate-900">{snapshot.stats.needsReviewOffers}</div>
              </div>
            </div>
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2">
              <Route size={18} className="text-blue-600" />
              <h2 className="text-lg font-semibold text-slate-900">Top live routes</h2>
            </div>
            <div className="mt-5 space-y-3">
              {snapshot.stats.topRoutes.length === 0 && (
                <p className="text-sm text-slate-500">No routes parsed yet.</p>
              )}
              {snapshot.stats.topRoutes.map((route) => (
                <div key={route.route} className="rounded-2xl bg-slate-50 p-4">
                  <div className="font-medium text-slate-900">{route.route}</div>
                  <div className="mt-2 flex items-center justify-between text-sm text-slate-500">
                    <span>{route.count} offers</span>
                    <span>{route.avgRate ? `${route.avgRate.toLocaleString()} avg` : 'No rate yet'}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center gap-2">
              <Truck size={18} className="text-blue-600" />
              <h2 className="text-lg font-semibold text-slate-900">Truck type mix</h2>
            </div>
            <div className="mt-5 space-y-4">
              {snapshot.stats.truckTypeStats.length === 0 && (
                <p className="text-sm text-slate-500">Vehicle types will appear here after live parsing.</p>
              )}
              {snapshot.stats.truckTypeStats.map((item) => (
                <div key={item.type} className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-slate-900">{item.type}</span>
                    <span className="text-slate-500">{item.count} offers</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100">
                    <div className="h-2 rounded-full bg-blue-600" style={{ width: `${item.percentage}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <MessageSquareText size={18} className="text-blue-600" />
            <h2 className="text-lg font-semibold text-slate-900">Recent live messages</h2>
          </div>

          <div className="mt-5 space-y-4">
            {!loading && snapshot.recentMessages.length === 0 && (
              <p className="text-sm text-slate-500">No live messages yet. Send one from the panel above.</p>
            )}

            {snapshot.recentMessages.map((message) => (
              <article key={`${message.id}-${message.receivedAt}`} className="rounded-3xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-medium text-slate-900">{message.sender}</div>
                    <div className="text-xs text-slate-500">
                      {message.chatTitle || message.chatUsername ? `${message.chatTitle || ''}${message.chatTitle && message.chatUsername ? ' • ' : ''}${message.chatUsername ? `@${message.chatUsername}` : ''} • ` : ''}
                      {formatDateTime(message.receivedAt)}
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-slate-600">{message.offerCount} offers</span>
                    <span className="rounded-full bg-emerald-50 px-3 py-1 text-emerald-700">{message.statusCounts.clean} clean</span>
                    <span className="rounded-full bg-amber-50 px-3 py-1 text-amber-700">{message.statusCounts.needsReview} review</span>
                    <span className="rounded-full bg-rose-50 px-3 py-1 text-rose-700">{message.statusCounts.rejected} rejected</span>
                  </div>
                </div>
                <p className="mt-4 whitespace-pre-wrap text-sm leading-6 text-slate-600">{message.rawText}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <BadgeAlert size={18} className="text-blue-600" />
            <h2 className="text-lg font-semibold text-slate-900">Latest parsed offers</h2>
          </div>

          <div className="mt-5 space-y-4">
            {!loading && snapshot.recentOffers.length === 0 && (
              <p className="text-sm text-slate-500">Offers will appear here after the first parsed message.</p>
            )}

            {snapshot.recentOffers.map((offer) => (
              <article key={offer.id} className="rounded-3xl border border-slate-200 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="font-medium text-slate-900">
                      {offer.normalizedRoute || 'Route still unresolved'}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {offer.sender || 'Unknown sender'} • {formatDateTime(offer.date)}
                    </div>
                  </div>
                  <span className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${statusStyles[offer.status] || statusStyles.needs_review}`}>
                    {offer.status}
                  </span>
                </div>

                <div className="mt-4 grid gap-3 text-sm text-slate-600 sm:grid-cols-2">
                  <div>
                    <span className="font-medium text-slate-900">Price:</span>{' '}
                    {offer.price ? `${offer.price} ${offer.currency || ''}`.trim() : 'N/A'}
                  </div>
                  <div>
                    <span className="font-medium text-slate-900">Vehicle:</span> {offer.vehicleType || 'N/A'}
                  </div>
                  <div>
                    <span className="font-medium text-slate-900">Phone:</span> {offer.phone || 'N/A'}
                  </div>
                  <div>
                    <span className="font-medium text-slate-900">Contact:</span> {offer.contact || 'N/A'}
                  </div>
                </div>

                {offer.reviewReasons.length > 0 && (
                  <div className="mt-4 rounded-2xl bg-amber-50 px-4 py-3 text-sm text-amber-800">
                    {offer.reviewReasons.join(' ')}
                  </div>
                )}
              </article>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
};

export default RealtimeShowcase;
