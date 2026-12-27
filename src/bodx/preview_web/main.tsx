import {
  AppProviders,
  Badge,
  DisclosureButton,
  Button,
  EmptyState,
  FormGrid,
  Page,
  Panel,
  PanelHeader,
  PanelToolbar,
  Select,
  bindButtonInteractions,
  type FrontendModule,
} from "@bod/core";
import "@bod/core/styles.css";
import { useTheme } from "next-themes";
import { Fragment, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  createMemoryRouter,
  RouterProvider,
  Routes,
  Route,
} from "react-router";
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
const Provider = plugin.provider ?? Fragment;
const Placeholder = plugin.loading;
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
  const [expanded, setExpanded] = useState(true);
  const { setTheme, resolvedTheme } = useTheme();
  return (
    <Panel stack padded>
      <PanelHeader
        title={
          <DisclosureButton
            expanded={expanded}
            controls="controls"
            onClick={() => setExpanded(!expanded)}
          >
            {t.title}
          </DisclosureButton>
        }
        eyebrow="bodx"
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
      <div id="controls" hidden={!expanded}>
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
  const allowed = plugin.canAccess(
    (p) => user.permissions?.includes(p) ?? false,
    user.active_role,
  );
  return (
    <AppProviders key={key}>
      <div className="app-main">
        <Page>
          <Controls settings={options} change={change} />
          {!allowed ? (
            <EmptyState title={t.blocked} />
          ) : options.mode === "loading" ? (
            <Placeholder />
          ) : (
            <Provider>
              <Routes>
                {plugin.pages.map(({ path, component: View }) => (
                  <Route key={path} path={path} element={<View />} />
                ))}
                <Route path="*" element={<EmptyState title={t.missing} />} />
              </Routes>
            </Provider>
          )}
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
              <output aria-live="polite">
                {requests.join(", ") || t.empty}
              </output>
            </PanelToolbar>
          </Panel>
        </Page>
      </div>
    </AppProviders>
  );
}
const router = createMemoryRouter([{ path: "*", element: <Preview /> }], {
  initialEntries: [plugin.navigation.href],
});
const root = createRoot(document.getElementById("root")!);
root.render(<RouterProvider router={router} />);
import.meta.hot?.on("bodx:restart", () => {
  root.unmount();
  document.getElementById("root")!.textContent = (
    document.documentElement.lang === "en" ? en : cs
  ).restart;
});
