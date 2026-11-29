import axios, {
  AxiosError,
  AxiosHeaders,
  type AxiosAdapter,
  type AxiosResponse,
} from "axios";
import { afterEach, describe, expect, it, vi } from "vitest";

import { api, getApiFieldErrors } from "./client";

function response(
  config: Parameters<AxiosAdapter>[0],
  data: unknown,
  status = 200,
): AxiosResponse {
  return {
    config,
    data,
    headers: new AxiosHeaders(),
    status,
    statusText: status === 200 ? "OK" : "Unauthorized",
  };
}

function unauthorized(config: Parameters<AxiosAdapter>[0]) {
  return new AxiosError(
    "Unauthorized",
    AxiosError.ERR_BAD_REQUEST,
    config,
    undefined,
    response(config, { detail: "Unauthorized" }, 401),
  );
}

const originalAdapter = api.defaults.adapter;

afterEach(() => {
  api.defaults.adapter = originalAdapter;
  vi.restoreAllMocks();
});

describe("API client", () => {
  it("shares one refresh request between concurrent 401 responses", async () => {
    let privateAttempts = 0;
    let refreshAttempts = 0;
    api.defaults.adapter = (async (config) => {
      if (config.url === "/auth/csrf") {
        return response(config, { csrf_token: "test-csrf-token" });
      }
      if (config.url === "/auth/refresh") {
        refreshAttempts += 1;
        return response(config, {});
      }
      if (config.url === "/private") {
        privateAttempts += 1;
        if (privateAttempts <= 2) throw unauthorized(config);
        return response(config, { ok: true });
      }
      throw new Error(`Unexpected request: ${config.url}`);
    }) as AxiosAdapter;

    const [first, second] = await Promise.all([
      api.get<{ ok: boolean }>("/private"),
      api.get<{ ok: boolean }>("/private"),
    ]);

    expect(first.data.ok).toBe(true);
    expect(second.data.ok).toBe(true);
    expect(refreshAttempts).toBe(1);
    expect(privateAttempts).toBe(4);
  });

  it("extracts safe field messages from the standard API error shape", () => {
    const error = Object.assign(new Error("Invalid input"), {
      isAxiosError: true,
      response: {
        data: { error: { details: { email: ["Enter a valid email."] } } },
      },
    });

    expect(axios.isAxiosError(error)).toBe(true);
    expect(getApiFieldErrors(error)).toEqual({ email: "Enter a valid email." });
  });
});
