import { headers } from "next/headers";

async function fetchHealth() {
  const url = process.env.WORKER_URL ?? "http://localhost:8000";
  try {
    const res = await fetch(`${url}/health`, { cache: "no-store" });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}

export default async function Page() {
  // touch headers() to opt this route out of static rendering
  headers();
  const health = await fetchHealth();

  return (
    <main className="space-y-6">
      <header>
        <h1 className="text-3xl font-bold">AI Investment Hub</h1>
        <p className="text-neutral-400">Daily multi-agent investment council</p>
      </header>

      <section className="rounded-lg border border-neutral-800 p-4">
        <h2 className="text-lg font-semibold mb-2">Worker</h2>
        {health ? (
          <pre className="text-sm text-neutral-300">
            {JSON.stringify(health, null, 2)}
          </pre>
        ) : (
          <p className="text-amber-400">
            Worker not reachable at <code>{process.env.WORKER_URL ?? "http://localhost:8000"}</code>.
            Start it with <code>make worker</code>.
          </p>
        )}
      </section>

      <section className="rounded-lg border border-neutral-800 p-4">
        <h2 className="text-lg font-semibold mb-2">Status</h2>
        <ul className="list-disc pl-5 text-neutral-300 space-y-1">
          <li>Phase 0 — scaffolding complete</li>
          <li>Phase 1 — screener + Monte Carlo (in progress)</li>
          <li>Phase 2+ — Anthropic council, Alpaca paper, dashboard, guardrails</li>
        </ul>
      </section>
    </main>
  );
}
