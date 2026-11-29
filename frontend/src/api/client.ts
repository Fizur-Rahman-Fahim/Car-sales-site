import axios, {
  type AxiosError,
  type AxiosInstance,
  type InternalAxiosRequestConfig,
} from "axios";

export const AUTH_EXPIRED_EVENT = "carsales:auth-expired";

interface RetriableRequestConfig extends InternalAxiosRequestConfig {
  _authRetry?: boolean;
}

interface CsrfResponse {
  csrf_token: string;
}

let csrfToken = "";
let csrfRequest: Promise<string> | null = null;
let refreshRequest: Promise<void> | null = null;

export const api: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
  withCredentials: true,
  headers: { Accept: "application/json" },
});

async function getCsrfToken(): Promise<string> {
  if (csrfToken) return csrfToken;
  if (!csrfRequest) {
    csrfRequest = api
      .get<CsrfResponse>("/auth/csrf")
      .then(({ data }) => {
        csrfToken = data.csrf_token;
        return csrfToken;
      })
      .finally(() => {
        csrfRequest = null;
      });
  }
  return csrfRequest;
}

api.interceptors.request.use(async (config) => {
  const method = config.method?.toLowerCase();
  if (method && ["post", "put", "patch", "delete"].includes(method)) {
    config.headers.set("X-CSRFToken", await getCsrfToken());
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetriableRequestConfig | undefined;
    const isAuthEndpoint = config?.url?.includes("/auth/");
    if (
      error.response?.status !== 401 ||
      !config ||
      config._authRetry ||
      isAuthEndpoint
    ) {
      return Promise.reject(error);
    }

    config._authRetry = true;
    if (!refreshRequest) {
      refreshRequest = api
        .post("/auth/refresh")
        .then(() => undefined)
        .finally(() => {
          refreshRequest = null;
        });
    }

    try {
      await refreshRequest;
      return await api.request(config);
    } catch (refreshError) {
      window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
      return Promise.reject(refreshError);
    }
  },
);

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as
      | { error?: { message?: string }; detail?: string }
      | undefined;
    return data?.error?.message ?? data?.detail ?? "Something went wrong.";
  }
  return error instanceof Error ? error.message : "Something went wrong.";
}

export function getApiFieldErrors(error: unknown): Record<string, string> {
  if (!axios.isAxiosError(error)) return {};
  const details = (
    error.response?.data as
      | { error?: { details?: Record<string, unknown> } }
      | undefined
  )?.error?.details;
  if (!details || typeof details !== "object") return {};

  return Object.fromEntries(
    Object.entries(details)
      .filter(([, value]) => Array.isArray(value) && value.length > 0)
      .map(([key, value]) => [key, String((value as unknown[])[0])]),
  );
}
