import { realpathSync } from "node:fs";
import { resolve } from "node:path";
import tailwind from "@tailwindcss/postcss";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const root = process.env.BOD_ROOT;
const core = resolve(root, "packages/core-web");
export default defineConfig({
  envDir: false,
  publicDir: "public",
  cacheDir: ".cache",
  resolve: {
    alias: { "next-themes": resolve(core, "node_modules/next-themes") },
    dedupe: [
      "lucide-react",
      "react",
      "react-dom",
      "react-router",
      "@bod/core",
      "@tanstack/react-query",
    ],
  },
  css: { postcss: { plugins: [tailwind()] } },
  server: {
    cors: false,
    fs: {
      allow: [
        process.cwd(),
        realpathSync("agenda"),
        core,
        resolve(root, "packages/api-client"),
        resolve(root, "node_modules"),
        resolve(root, "apps/web/node_modules"),
      ],
    },
    headers: {
      // WebKit kontroluje stazeni lokalniho souboru z ramce i proti frame-src
      "Content-Security-Policy":
        "default-src 'self'; connect-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; worker-src 'self' blob:; frame-src 'self' blob:; frame-ancestors 'self'; form-action 'none'; base-uri 'none'",
    },
  },
  plugins: [
    react(),
    {
      name: "bodx-local",
      configureServer(server) {
        const manifest = resolve(realpathSync("agenda"), "../../module.json");
        server.watcher.add(manifest);
        server.watcher.on("all", (event, path) => {
          if (path === manifest && (event === "change" || event === "unlink")) {
            server.ws.send("bodx:restart");
            server.config.logger.warn(
              "Manifest se změnil. Spusťte znovu bodx dev.",
            );
            setTimeout(() => server.close(), 150);
          }
        });
        server.middlewares.use((request, _response, next) => {
          if (
            request.headers.accept?.includes("text/html") &&
            request.url?.startsWith("/app/")
          )
            request.url = "/preview.html";
          next();
        });
        // zadna proxy do skolni instalace ani pri chybe simulace
        server.middlewares.use("/api", (_request, response) => {
          response.writeHead(404, { "Content-Type": "application/json" });
          response.end("{}");
        });
      },
    },
  ],
});
