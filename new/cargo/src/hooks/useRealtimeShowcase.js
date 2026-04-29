import { startTransition, useCallback, useEffect, useMemo, useState } from 'react';

const API_BASE_URL = 'http://localhost:3001/api';

const emptySnapshot = {
  sessionStartedAt: null,
  lastUpdatedAt: null,
  totals: {
    messages: 0,
    offers: 0,
    clean: 0,
    needs_review: 0,
    rejected: 0,
    llm_attempted: 0,
    llm_applied: 0,
    llm_failed: 0,
  },
  stats: {
    totalMessages: 0,
    totalOffers: 0,
    cleanOffers: 0,
    needsReviewOffers: 0,
    rejectedOffers: 0,
    averageRate: 0,
    uniqueContacts: 0,
    topRoutes: [],
    truckTypeStats: [],
  },
  recentMessages: [],
  recentOffers: [],
  connection: {
    liveClients: 0,
  },
};

const apiRequest = async (endpoint, options = {}) => {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `HTTP ${response.status}`);
  }

  return response.json();
};

export const useRealtimeShowcase = () => {
  const [snapshot, setSnapshot] = useState(emptySnapshot);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [streamStatus, setStreamStatus] = useState('connecting');

  const applySnapshot = useCallback((payload) => {
    startTransition(() => {
      setSnapshot({
        ...emptySnapshot,
        ...payload,
        totals: {
          ...emptySnapshot.totals,
          ...(payload?.totals || {}),
        },
        stats: {
          ...emptySnapshot.stats,
          ...(payload?.stats || {}),
        },
        connection: {
          ...emptySnapshot.connection,
          ...(payload?.connection || {}),
        },
      });
    });
  }, []);

  const loadSnapshot = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const payload = await apiRequest('/realtime-showcase');
      applySnapshot(payload);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, [applySnapshot]);

  const submitMessage = useCallback(async (payload) => {
    setSubmitting(true);
    setError(null);

    try {
      const nextSnapshot = await apiRequest('/realtime-showcase/messages', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      applySnapshot(nextSnapshot);
      return nextSnapshot;
    } catch (requestError) {
      setError(requestError.message);
      throw requestError;
    } finally {
      setSubmitting(false);
    }
  }, [applySnapshot]);

  const resetSession = useCallback(async () => {
    setError(null);
    const nextSnapshot = await apiRequest('/realtime-showcase/reset', {
      method: 'POST',
    });
    applySnapshot(nextSnapshot);
  }, [applySnapshot]);

  useEffect(() => {
    loadSnapshot();

    const eventSource = new EventSource(`${API_BASE_URL}/realtime-showcase/stream`);
    setStreamStatus('connecting');

    const handleSnapshot = (event) => {
      try {
        const payload = JSON.parse(event.data);
        applySnapshot(payload);
        setStreamStatus('live');
        setLoading(false);
      } catch (parseError) {
        console.error('Unable to parse realtime snapshot', parseError);
      }
    };

    eventSource.addEventListener('snapshot', handleSnapshot);
    eventSource.onerror = () => {
      setStreamStatus('disconnected');
    };
    eventSource.onopen = () => {
      setStreamStatus('live');
    };

    return () => {
      eventSource.removeEventListener('snapshot', handleSnapshot);
      eventSource.close();
    };
  }, [applySnapshot, loadSnapshot]);

  const derived = useMemo(() => ({
    hasLiveData: snapshot.recentMessages.length > 0 || snapshot.recentOffers.length > 0,
  }), [snapshot.recentMessages.length, snapshot.recentOffers.length]);

  return {
    snapshot,
    loading,
    submitting,
    error,
    streamStatus,
    loadSnapshot,
    submitMessage,
    resetSession,
    ...derived,
  };
};

export default useRealtimeShowcase;
