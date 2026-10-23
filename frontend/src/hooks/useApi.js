import { useState, useEffect, useCallback, useRef } from 'react';

export function useApi(fetchFn, pollInterval = null, deps = []) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const intervalRef = useRef(null);

  const execute = useCallback(async () => {
    try {
      const res = await fetchFn();
      setData(res.data !== undefined ? res.data : res);
      setError(null);
    } catch (err) {
      setError(err.message || 'API request failed');
    } finally {
      setLoading(false);
    }
  }, deps);

  useEffect(() => {
    execute();

    if (pollInterval && pollInterval > 0) {
      intervalRef.current = setInterval(execute, pollInterval);
      return () => {
        if (intervalRef.current) clearInterval(intervalRef.current);
      };
    }
  }, [execute, pollInterval]);

  return { data, loading, error, refetch: execute };
}
