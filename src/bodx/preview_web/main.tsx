import {
  AppProviders,
  Toaster,
  HistoryGuard,
  Badge,
  Dialog,
  Button,
  EmptyState,
  FormGrid,
  NavigationLink,
  Panel,
  PanelHeader,
  PanelToolbar,
  Select,
  bindButtonInteractions,
  type FrontendModule,
} from "@bod/core";

import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router";
import { ModulePreview } from "@bod/core/preview-v1";
import entry from "./agenda/entry";
import { cs, en } from "./messages";
import {
  activate,
  defaults,
  endpoint,
  modes,
  schools,
  type Options,
} from "./simulation";
import "./preview.css";

const plugin: FrontendModule = entry;

const unbind = bindButtonInteractions();
import.meta.hot?.dispose(unbind);

function Controls({
  settings,
  change,
}: {
  settings: Options;
  change: (patch: Partial<Options>) => void;
}) {
  const t = settings.locale === "cs" ? cs : en;

  const { setTheme, resolvedTheme } = useTheme();
  return (
    <Panel stack padded>
      <PanelHeader
        title={schools[settings.school]!.title}
        actions={
          <PanelToolbar>
            <Button
              variant="secondary"
              onClick={() =>
                change({ locale: settings.locale === "cs" ? "en" : "cs" })
              }
            >
              {t.language}
            </Button>
            <Button
              variant="secondary"
              onClick={() =>
                setTheme(resolvedTheme === "dark" ? "light" : "dark")
              }
            >
              {resolvedTheme === "dark" ? t.light : t.dark}
            </Button>
            <Button
              onClick={() => change({ ...defaults, locale: settings.locale })}
            >
              {t.reset}
            </Button>
          </PanelToolbar>
        }
      />
      <div>
        <FormGrid layout="filters">
          <Select
            label={t.school}
            value={settings.school}
            onValueChange={(v) => change({ school: Number(v) })}
          >
            {schools.map((school, i) => (
              <option key={school.id} value={i}>
                {school.title}
              </option>
            ))}
          </Select>
          <Select
            label={t.role}
            value={settings.account}
            onValueChange={(v) => change({ account: Number(v) })}
          >
            {schools[settings.school]!.users.map((user, i) => (
              <option key={user.id} value={i}>
                {
                  t[
                    user.active_role as
                      "teacher" | "student" | "parent" | "admin"
                  ]
                }
              </option>
            ))}
          </Select>
          <Select
            label={t.rights}
            value={settings.rights}
            onValueChange={(v) => change({ rights: v as Options["rights"] })}
          >
            <option value="revoked">{t.revoked}</option>
            <option value="granted">{t.granted}</option>
          </Select>
          <Select
            label={t.mode}
            value={settings.mode}
            onValueChange={(v) => change({ mode: v as Options["mode"] })}
          >
            {modes.map((mode) => (
              <option key={mode} value={mode}>
                {t[mode]}
              </option>
            ))}
          </Select>
        </FormGrid>
      </div>
    </Panel>
  );
}

function Preview() {
  const [requests, setRequests] = useState<string[]>([]);
  const record = (value: string) =>
    setRequests((old) => [value, ...old.slice(0, 4)]);
  const [session, setSession] = useState(() => ({
    options: defaults,
    user: activate(defaults, record),
    key: 0,
  }));
  const { options, user, key } = session;
  const t = options.locale === "cs" ? cs : en;
  function change(patch: Partial<Options>) {
    const next = { ...options, ...patch };
    setRequests([]);
    setSession({ options: next, user: activate(next, record), key: key + 1 });
  }
  const [open, setOpen] = useState(false);
  useEffect(() => {
    function tools(event: MessageEvent) {
      if (
        event.origin === location.origin &&
        event.source === window.parent &&
        event.data === "bodx:tools"
      )
        setOpen(true);
    }
    function shortcut(event: KeyboardEvent) {
      if (event.altKey && event.code === "KeyD") {
        event.preventDefault();
        setOpen((value) => !value);
      }
    }
    window.addEventListener("message", tools);
    window.addEventListener("keydown", shortcut);
    if (window.parent !== window)
      window.parent.postMessage(
        { type: "bodx:ready", locale: options.locale },
        location.origin,
      );
    return () => {
      window.removeEventListener("message", tools);
      window.removeEventListener("keydown", shortcut);
    };
  }, [options.locale]);
  return (
    <AppProviders key={key}>
      <HistoryGuard>
        <ModulePreview
          module={plugin}
          loading={options.mode === "loading"}
          blocked={<EmptyState title={t.blocked} />}
          missing={
            <NavigationLink href={plugin.navigation.href}>
              {t.back}
            </NavigationLink>
          }
        />
      </HistoryGuard>
      <Toaster />
      {window === window.parent && (
        <div className="bodx-trigger">
          <Button variant="secondary" onClick={() => setOpen(true)}>
            bodx
          </Button>
        </div>
      )}
      <Dialog title={t.title} open={open} onClose={() => setOpen(false)}>
        <Controls settings={options} change={change} />
        <Panel stack padded>
          <PanelHeader
            title={t.requests}
            description={t.note}
            actions={
              <Button
                variant="secondary"
                onClick={() => void fetch(endpoint).catch(() => {})}
              >
                {t.check}
              </Button>
            }
          />
          <PanelToolbar>
            <Badge>{user.username}</Badge>
            <output aria-live="polite">{requests.join(", ") || t.empty}</output>
          </PanelToolbar>
        </Panel>
        <Button onClick={() => setOpen(false)}>{t.done}</Button>
      </Dialog>
    </AppProviders>
  );
}
if (location.pathname === "/preview.html")
  history.replaceState(null, "", plugin.navigation.href);
const router = createBrowserRouter([{ path: "*", element: <Preview /> }]);
import.meta.hot?.dispose(() => router.dispose());
const root = createRoot(document.getElementById("root")!);
root.render(<RouterProvider router={router} />);
import.meta.hot?.on("bodx:restart", () => {
  root.unmount();
  document.getElementById("root")!.textContent = (
    document.documentElement.lang === "en" ? en : cs
  ).restart;
});
