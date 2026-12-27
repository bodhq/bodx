import { useAuthStore, type User } from "@bod/core";
import scenario from "./scenario.json";
import fixtures from "./fixtures.json";
import manifest from "./manifest.json";

export const schools = scenario.schools;
export const modes = ["normal", "slow", "denied", "error", "loading"] as const;
export type Mode = (typeof modes)[number];
export type Options = {
  school: number;
  account: number;
  rights: "granted" | "revoked";
  mode: Mode;
  locale: "cs" | "en";
};
export const defaults: Options = {
  school: 0,
  account: 0,
  rights: "revoked",
  mode: "normal",
  locale: "cs",
};
export const endpoint = "/api/v1/auth/me";
const original = window.fetch.bind(window);
let revision = 0;

export function activate(options: Options, record: (value: string) => void) {
  const current = ++revision;
  const { school, account, rights, mode, locale } = options;
  const permissions =
    rights === "granted"
      ? [
          ...Object.keys(
            ("permissions" in manifest && manifest.permissions) || {},
          ),
          ...fixtures.permissions,
        ]
      : [];
  const user: User = {
    ...schools[school]!.users[account]!,
    permissions,
    locale,
  };
  useAuthStore.getState().setSessionUser(user);
  window.fetch = async (input, init) => {
    const url = new URL(
      input instanceof Request ? input.url : String(input),
      location.href,
    );
    if (url.origin !== location.origin || !url.pathname.startsWith("/api/"))
      return original(input, init);
    const request = new Request(input, init);
    const known = url.pathname === endpoint && request.method === "GET";
    const key = url.pathname + url.search;
    const routes: Record<string, unknown[]> = fixtures.get;
    const simulated =
      request.method === "GET" &&
      Object.hasOwn(routes, key) &&
      school < routes[key]!.length;
    const status =
      mode === "denied"
        ? 403
        : mode === "error"
          ? 503
          : known
            ? 200
            : simulated
              ? rights === "granted"
                ? 200
                : 403
              : 404;
    if (mode === "slow")
      await new Promise((resolve) => setTimeout(resolve, 1000));
    request.signal.throwIfAborted();
    if (current !== revision) throw new DOMException("Aborted", "AbortError");
    record(
      [
        request.method,
        known ? endpoint : simulated ? url.pathname : "/api/…",
        status,
      ].join(" "),
    );
    return Response.json(
      status === 200
        ? known
          ? user
          : routes[key]![school]
        : { detail: "Simulation" },
      {
        status,
      },
    );
  };
  return user;
}
