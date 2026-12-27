import { Button, NavigationButton, bindButtonInteractions } from "@bod/core";
import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { cs, en } from "./messages";
import "./studio.css";

const preference = window.matchMedia("(prefers-color-scheme: dark)");
function applyStudioTheme() {
  const root = document.documentElement;
  root.dataset.theme = preference.matches ? "dark" : "light";
  root.classList.toggle("dark", preference.matches);
}
applyStudioTheme();
preference.addEventListener("change", applyStudioTheme);
import.meta.hot?.dispose(() =>
  preference.removeEventListener("change", applyStudioTheme),
);

const unbind = bindButtonInteractions();
import.meta.hot?.dispose(unbind);

function Studio() {
  const frame = useRef<HTMLIFrameElement>(null);
  const [size, resize] = useState({ width: "", height: "" });
  const [actual, measure] = useState({ width: 0, height: 0 });
  const [locale, language] = useState<"cs" | "en">("cs");
  const [ready, setReady] = useState(false);
  const t = locale === "cs" ? cs : en;
  useEffect(() => {
    const target = frame.current!;
    const observer = new ResizeObserver(([entry]) => {
      if (entry)
        measure({
          width: Math.round(entry.contentRect.width),
          height: Math.round(entry.contentRect.height),
        });
    });
    observer.observe(target);
    function receive(event: MessageEvent) {
      if (
        event.origin !== location.origin ||
        event.source !== target.contentWindow ||
        event.data?.type !== "bodx:ready"
      )
        return;
      const lang = event.data.locale === "en" ? "en" : "cs";
      document.documentElement.lang = lang;
      language(lang);
      setReady(true);
    }
    window.addEventListener("message", receive);
    return () => {
      observer.disconnect();
      window.removeEventListener("message", receive);
    };
  }, []);
  const dimension = (text: string) =>
    text ? Math.min(4096, Math.max(240, Number(text))) : "100%";
  return (
    <>
      <header>
        <strong>bodx</strong>
        <Button
          disabled={!ready}
          onClick={() =>
            frame.current?.contentWindow?.postMessage(
              "bodx:tools",
              location.origin,
            )
          }
        >
          {t.title}
        </Button>
        <NavigationButton size="default" popoverTarget="dimensions" aria-label={t.dimensions}>
          {actual.width} × {actual.height}
        </NavigationButton>
        <section popover="auto" id="dimensions">
          <div>
            {(["width", "height"] as const).map((axis) => (
              <label key={axis}>
                {t[axis]}
                <input
                  type="number"
                  className="ui-control"
                  min="240"
                  max="4096"
                  step="1"
                  value={size[axis]}
                  placeholder={String(actual[axis])}
                  onChange={(event) =>
                    resize({ ...size, [axis]: event.target.value })
                  }
                  onBlur={() => {
                    if (size[axis])
                      resize({
                        ...size,
                        [axis]: String(dimension(size[axis])),
                      });
                  }}
                />
              </label>
            ))}
          </div>
          <NavigationButton
            size="default"
            onClick={() =>
              resize({
                width: String(actual.height),
                height: String(actual.width),
              })
            }
          >
            {t.swap}
          </NavigationButton>
          <NavigationButton size="default" onClick={() => resize({ width: "", height: "" })}>
            {t.fit}
          </NavigationButton>
          <a className="nav-link ui-navigation-button" data-size="default" href="/preview.html" target="_blank" rel="noreferrer">
            {t.direct}
          </a>
        </section>
      </header>
      <main>
        <iframe
          ref={frame}
          title={t.title}
          src="/preview.html"
          style={{
            width: dimension(size.width),
            height: dimension(size.height),
          }}
        />
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<Studio />);
