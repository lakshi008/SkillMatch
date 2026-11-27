export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(
  /\/$/,
  "",
);

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

/**
 * Free API hosts sleep when idle and take up to about a minute to wake. While waking,
 * requests fail at the network level or return 502/503/504 (or a non-JSON holding page).
 * Those are retried with backoff, and window events let <WakeBanner> explain the wait.
 */
const RETRY_DELAYS_MS = [2000, 4000, 8000, 12000, 16000, 20000, 25000];
const WAKING_STATUS = new Set([0, 502, 503, 504]);

function announce(state: "waking" | "awake") {
  if (typeof window !== "undefined") window.dispatchEvent(new Event(`sm-api-${state}`));
}

const sleep = (ms: number, signal?: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const t = setTimeout(resolve, ms);
    signal?.addEventListener("abort", () => {
      clearTimeout(t);
      reject(new DOMException("Aborted", "AbortError"));
    });
  });

async function parseError(res: Response): Promise<ApiError> {
  let detail = `Request failed (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") detail = body.detail;
    else if (Array.isArray(body.detail))
      detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    else if (typeof body.error === "string") detail = body.error;
  } catch {
    /* non-JSON error body */
  }
  if (res.status === 429) detail = "Too many requests. Wait a minute and try again.";
  return new ApiError(detail, res.status);
}

async function request<T>(path: string, init: RequestInit): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    let status = 0;
    try {
      const res = await fetch(`${API_URL}${path}`, init);
      status = res.status;
      const isJson = (res.headers.get("content-type") || "").includes("application/json");
      if (res.ok && isJson) {
        if (attempt > 0) announce("awake");
        return (await res.json()) as T;
      }
      // Real errors (400, 404, 422, 429...) fail immediately; only "still booting" retries.
      const booting = WAKING_STATUS.has(status) || (res.ok && !isJson);
      if (!booting) throw await parseError(res);
    } catch (e) {
      if ((e as Error).name === "AbortError" || e instanceof ApiError) throw e;
      status = 0; // network failure (or CORS failure while the host is still booting)
    }
    if (attempt >= RETRY_DELAYS_MS.length) {
      announce("awake");
      throw new ApiError(
        status === 0
          ? `Can't reach the SkillMatch API at ${API_URL}. Check that it is running.`
          : `The API isn't responding right now (${status}). Try again shortly.`,
        status,
      );
    }
    announce("waking");
    await sleep(RETRY_DELAYS_MS[attempt], init.signal ?? undefined);
  }
}

export function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  return request<T>(path, { signal, headers: { Accept: "application/json" } });
}

export function apiPost<T>(
  path: string,
  body: FormData | object,
  signal?: AbortSignal,
): Promise<T> {
  const isForm = body instanceof FormData;
  return request<T>(path, {
    method: "POST",
    signal,
    body: isForm ? body : JSON.stringify(body),
    headers: isForm
      ? { Accept: "application/json" }
      : { "Content-Type": "application/json", Accept: "application/json" },
  });
}
