"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export function useScreenData<T>(scope: string | undefined, load: () => Promise<T>) {
  const revision = useRef(0);
  const [result, setResult] = useState<{ scope: string; data?: T; error?: string; isLoading: boolean }>();

  const refresh = useCallback(async () => {
    if (!scope) return;
    const request = ++revision.current;
    setResult(previous => ({
      scope, data: previous?.scope === scope ? previous.data : undefined, isLoading: true,
    }));
    try {
      const data = await load();
      if (revision.current === request) setResult({ scope, data, isLoading: false });
    } catch (cause) {
      if (revision.current === request) {
        const error = cause instanceof Error ? cause.message : "Unable to load this screen.";
        setResult(previous => ({ scope, data: previous?.data, error, isLoading: false }));
      }
    }
  }, [scope, load]);

  useEffect(() => {
    void refresh();
    return () => { revision.current += 1; };
  }, [refresh]);

  const current = result?.scope === scope ? result : undefined;
  return { data: current?.data, error: current?.error ?? null, isLoading: Boolean(scope) && (current?.isLoading ?? true), refresh };
}
