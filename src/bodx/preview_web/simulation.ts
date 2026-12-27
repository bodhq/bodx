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
  const overrides = new Map<string, unknown>();
  const writes: Record<string, { reply: unknown; next: unknown }[]> =
    fixtures.post;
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
    const read =
      request.method === "GET" &&
      Object.hasOwn(routes, key) &&
      school < routes[key]!.length;
    const write =
      request.method === "POST" && Object.hasOwn(writes, key)
        ? writes[key]![school]
        : undefined;
    let status = 404;
    if (mode === "denied") status = 403;
    else if (mode === "error") status = 503;
    else if (known) status = 200;
    else if (read || write)
      status = rights !== "granted" ? 403 : write ? 201 : 200;
    if (mode === "slow")
      await new Promise((resolve) => setTimeout(resolve, 1000));
    request.signal.throwIfAborted();
    if (current !== revision) throw new DOMException("Aborted", "AbortError");
    // telo pozadavku nepotrebujeme, zmena zustane jen v aktivnim scenari
    if (status === 201 && write) overrides.set(key, write.next);
    record(
      [
        request.method,
        known ? endpoint : read || write ? url.pathname : "/api/…",
        status,
      ].join(" "),
    );
    if (status >= 400)
      return Response.json({ detail: "Simulation" }, { status });
    const result = known
      ? user
      : write
        ? write.reply
        : overrides.has(key)
          ? overrides.get(key)
          : routes[key]![school];
    return Response.json(result, { status });
  };
  return user;
}
