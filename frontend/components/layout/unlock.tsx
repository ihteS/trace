"use client";

import { useState } from "react";
import { api } from "@/lib/api";

export function Unlock({ onUnlock }: { onUnlock: () => void }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  return <main className="grid min-h-screen place-items-center p-5">
    <form className="panel grid gap-5 w-full max-w-md" onSubmit={async event => {
      event.preventDefault();
      const input = event.currentTarget.elements.namedItem("key") as HTMLInputElement;
      setPending(true);
      setError("");
      try {
        await api.unlock(input.value.trim());
        input.value = "";
        onUnlock();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Please try again.");
        setPending(false);
      }
    }}>
      <div><p className="eyebrow">TRACE</p><h1 className="text-2xl font-semibold">Private workspace</h1>
        <p className="muted mt-2">Enter your owner key to open datasets and investigations.</p></div>
      <label className="grid gap-2 text-sm">Access key
        <input className="rounded-lg bg-black/30 border border-white/20 p-3" name="key" required
          type="password" autoComplete="current-password" disabled={pending}/>
      </label>
      {error && <p className="error text-sm" role="alert">{error}</p>}
      <button className="button primary" disabled={pending}>{pending ? "Checking…" : "Open workspace"}</button>
    </form>
  </main>;
}
