/** Talks to the Python API. Errors carry the plain message the server wrote. */
import { useCallback, useEffect, useState } from "react";

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => {
    throw new Error("The server could not be reached. Check your connection and try again");
  });
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = (data as { detail?: unknown } | null)?.detail;
    throw new Error(typeof detail === "string" ? detail : "Something went wrong. Try again");
  }
  return data as T;
}

export function message(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Try again";
}

/** Loads data for a page, and loads it again when `reload` is called. */
export function useApi<T>(path: string) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((v) => v + 1), []);

  useEffect(() => {
    let current = true;
    api<T>(path).then(
      (value) => {
        if (current) {
          setData(value);
          setError(null);
        }
      },
      (problem: unknown) => {
        if (current) setError(message(problem));
      },
    );
    return () => {
      current = false;
    };
  }, [path, version]);

  return { data, error, reload };
}
