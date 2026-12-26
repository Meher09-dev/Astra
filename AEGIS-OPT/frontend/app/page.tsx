"use client";
import { useEffect, useState } from "react";
const API = process.env.NEXT_PUBLIC_API_URL || "";
const R = ["food", "water", "medical", "shelter"];

export default function Page() {
  const [s, setS] = useState<any>(null), [msg, setMsg] = useState("Loading"), [busy, setBusy] = useState(false);
  const [region, setRegion] = useState("B"), [road, setRoad] = useState("B-E"), [res, setRes] = useState("food");
  const [qty, setQty] = useState("100"), [out, setOut] = useState(""), [live, setLive] = useState(false);
  async function call(path: string, body?: unknown) {
    setBusy(true);
    try {
      const r = await fetch(API + path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined);
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail);
      setMsg("Updated"); return j;
    } catch (e: any) { setMsg("Error: " + e.message); setLive(false); } finally { setBusy(false); }
  }
  const act = async (type: string, target?: string, value?: number | null, resource?: string) => {
    const j = await call("/api/action", { type, target, value, resource }); if (j) setS(j);
  };
  const load = async () => { const j = await call("/api/state"); if (j) setS(j); };
  useEffect(() => { load(); }, []);
  useEffect(() => { if (!live) return; const t = setInterval(() => act("tick"), 1500); return () => clearInterval(t); }, [live]);
  const whatif = async (type: string, target?: string, value?: number) => {
    const j = await call("/api/whatif", [{ type, target, value }]);
    if (j) setOut(`What if ${type}: coverage ${j.current.efficiency}% to ${j.simulated.efficiency}%, fairness ${j.current.fairness} to ${j.simulated.fairness}, worst served ${j.current.worst} to ${j.simulated.worst}`);
  };
  const B = (label: string, fn: () => void) => <button disabled={busy} onClick={fn}>{label}</button>;
  if (!s) return <main><header><h1>CRISISIQ</h1><p>{msg}</p>{B("Retry", load)}</header></main>;
  const p = s.plan, at = (k: string) => s.nodes[k];
  const line = (a: string, b: string, props: any) => <line key={a + b + props.stroke} x1={at(a)[0]} y1={at(a)[1]} x2={at(b)[0]} y2={at(b)[1]} {...props} />;
  return <main>
    <header><h1>CRISISIQ emergency operations</h1>
      Severity x{s.severity.toFixed(1)}, step {s.step}, coverage {p.efficiency}%, fairness {p.fairness}, worst served {s.regions[p.worst].name}. <b role="status">{busy ? "Working" : msg}</b></header>
    <section className="wide"><h2>Disaster map (select a region or road)</h2>
      <svg viewBox="0 0 800 480">
        {s.threats.map((t: any, i: number) => <circle key={i} cx={t.x} cy={t.y} r={t.r} fill="#ff4d6d33" stroke="#ff4d6d" />)}
        {s.edges.map((e: any) => { const [a, b] = e.id.split("-"); return line(a, b, { stroke: e.blocked ? "#ff4d6d" : e.id === road ? "#ffd166" : "#31598a", strokeWidth: 6, strokeDasharray: e.blocked ? "8 8" : undefined, onClick: () => setRoad(e.id) }); })}
        {Object.values(s.routes).map((path: any) => path?.slice(1).map((n: string, i: number) => line(path[i], n, { stroke: "#21d4fd", strokeWidth: 2 })))}
        {Object.keys(s.nodes).map(k => <g key={k} onClick={() => s.regions[k] && setRegion(k)}>
          <circle cx={at(k)[0]} cy={at(k)[1]} r={s.depots[k] ? 18 : 10 + s.priorities[k]?.score / 8} fill={s.depots[k] ? (s.depots[k].online ? "#1479ff" : "#555") : k === region ? "#ffd166" : "#0fb5ae"} />
          <text x={at(k)[0] - 30} y={at(k)[1] + 34}>{s.regions[k] ? `${s.regions[k].name} ${s.priorities[k].score}` : "Depot " + k}</text></g>)}
        {s.units.map((u: any, i: number) => <text key={u.id} x={at(u.at)[0] + 16} y={at(u.at)[1] - 20 + i * 12}>{u.id}</text>)}
      </svg></section>
    <section><h2>Controls</h2>
      {B("Run optimization", load)}{B("Advance step", () => act("tick"))}{B(live ? "Pause" : "Run live", () => setLive(!live))}{B("Reset simulation", () => { setLive(false); setOut(""); act("reset"); })}
      <p>Fairness {s.fairness} <input type="range" min="0" max="1" step="0.1" key={s.fairness} defaultValue={s.fairness} onPointerUp={e => act("fairness", undefined, +e.currentTarget.value)} onKeyUp={e => act("fairness", undefined, +e.currentTarget.value)} /></p>
      <h2>Inject crisis</h2>
      {B("Quake worsens", () => act("quake"))}{B("Block or open " + road, () => act("block", road))}{B("Toggle depot D1 power", () => act("depot_down", "D1"))}{B("Isolate " + region, () => act("isolate", region))}{B("Medical emergency " + region, () => act("medical", region))}{B("Expand threats", () => act("threat"))}
      <h2>What-if (no changes saved)</h2>
      {B("Lose depot D1", () => whatif("depot_down", "D1"))}{B("Demand +40%", () => whatif("surge"))}{B("Collapse " + road, () => whatif("block", road))}{B("Max fairness", () => whatif("fairness", undefined, 1))}{B("Extra truck", () => whatif("add_vehicle"))}
      <h2>Operator override for {s.regions[region].name}</h2>
      <select value={res} onChange={e => setRes(e.target.value)}>{R.map(x => <option key={x}>{x}</option>)}</select>
      <input type="number" min="0" value={qty} onChange={e => setQty(e.target.value)} style={{ width: 80 }} />
      {B("Apply override", () => act("override", region, +qty, res))}{B("Clear", () => act("override", region, null, res))}{B("Priority +15", () => act("boost", region, 15))}
      <p>Manual: {JSON.stringify(s.overrides)} {JSON.stringify(s.boost)}</p>
      {B("Generate SITREP", async () => { const j = await call("/api/sitrep"); if (j) setOut(j.text); })}<pre>{out}</pre></section>
    <section><h2>Priorities and coverage</h2>
      {Object.keys(s.regions).sort((a, b) => s.priorities[b].score - s.priorities[a].score).map(k => <details key={k}>
        <summary>{s.regions[k].name}: priority {s.priorities[k].score}, covered {p.satisfaction[k]}%<div className="bar" style={{ width: p.satisfaction[k] + "%" }} /></summary>
        {Object.entries(s.priorities[k].parts).map(([a, b]) => `${a} ${b}`).join(", ")}</details>)}</section>
    <section><h2>Allocation: equal split, then optimized</h2>
      {R.map(x => <div key={x}><h2>{x} (unmet {p.unmet[x]})</h2>{Object.keys(s.regions).map(k => <div key={k} title={`demand ${s.regions[k].demand[x]}`}>
        {s.regions[k].name}: {p.initial[k][x]} / {p.allocation[k][x]}
        {[p.initial, p.allocation].map((a, i) => <div key={i} className={i ? "bar" : "bar old"} style={{ width: Math.min(100, a[k][x] / 9) + "%" }} />)}</div>)}</div>)}</section>
    <section><h2>Depots and fleet</h2>
      {Object.entries(s.depots).map(([k, d]: any) => <p key={k}>{k} {d.online ? "online" : "offline"}: {R.map(x => `${x} ${d.stock[x]}`).join(", ")}</p>)}
      {s.units.map((u: any) => <p key={u.id}>{u.id} at {u.at}, {u.status}{u.target && " to " + u.target}, capacity {u.cap}, range {u.battery} km, load {JSON.stringify(u.load)} {B("Dispatch " + u.id, () => act("dispatch", u.id))}</p>)}
      <h2>Decision audit</h2>
      {[...s.history].reverse().map((h: any) => <p key={h.id}>{h.auto ? "Auto" : "Operator"}: {h.text} {B("Undo from here", () => act("rollback", undefined, h.id))}</p>)}</section>
  </main>;
}
