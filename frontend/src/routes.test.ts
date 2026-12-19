// Every backend route must be called from the frontend through src/api.ts, and every api.ts function
// must be used by a screen. This test fails if a route is added to the backend without a frontend call.
import { describe, it, expect } from "vitest";
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";

const ROOT = resolve(__dirname, "..", "..");
const read = (path: string) => readFileSync(path, "utf-8");

// Routes the browser must never call. /alarms/check is for the future SMS service: it needs a secret
// X-Alarm-Token, which must stay on the server, so no client function exists for it.
const NOT_CALLED_BY_BROWSER = ["/alarms/check"];

// Backend routes from app/main.py, with {params} turned into a placeholder.
function backendRoutes(): string[] {
  const text = read(join(ROOT, "app", "main.py"));
  const routes = [...text.matchAll(/@app\.(?:get|post)\("([^"]+)"/g)].map((m) => m[1])
    .filter((r) => !NOT_CALLED_BY_BROWSER.includes(r));
  return [...new Set(routes.map((r) => r.replace(/\{[^}]+\}/g, "{}")))].sort();
}

// Paths the frontend calls, from src/api.ts, with ${...} turned into the same placeholder.
function frontendPaths(): string[] {
  const text = read(join(__dirname, "api.ts"));
  const paths = [...text.matchAll(/["`](\/(?:cases|voice|contacts|complaints)[^"`]*)["`]/g)].map((m) => m[1]);
  return [...new Set(paths.map((p) => p.replace(/\$\{[^}]+\}/g, "{}").replace(/\?.*$/, "")))].sort();
}

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? sourceFiles(path) : [path];
  });
}

describe("backend routes are connected to the frontend", () => {
  it("every backend route is called from src/api.ts, and nothing else is", () => {
    const backend = backendRoutes();
    const frontend = frontendPaths();
    expect(frontend).toEqual(backend);
  });

  it("every function exported from src/api.ts is used by a screen or component", () => {
    const apiText = read(join(__dirname, "api.ts"));
    const exported = [...apiText.matchAll(/export (?:const|function|async function) (\w+)/g)].map((m) => m[1]);
    const usage = sourceFiles(join(__dirname))
      .filter((f) => !f.endsWith("api.ts") && !f.endsWith(".test.ts"))
      .map((f) => read(f))
      .join("\n");
    const unused = exported.filter((name) => !new RegExp(`\\b${name}\\b`).test(usage));
    expect(unused).toEqual([]);
  });
});
