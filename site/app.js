// Whyshut feed: loads data/listings.json and renders a searchable, filterable list.
const KINDS = {
  internship: "Internships",
  fellowship: "Fellowships / JRF",
  project_position: "Project roles",
  apprenticeship: "Apprenticeships",
  job: "Jobs",
  other: "Other",
};
const NEW_DAYS = 3;
const state = { q: "", kind: "", org: "", showClosed: false };
let all = [];
let generatedAt = new Date();

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (iso) => new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const daysUntil = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(new Date().toDateString())) / 864e5);

async function load() {
  try {
    const [l, h] = await Promise.all([
      fetch("data/listings.json", { cache: "no-store" }).then((r) => r.json()),
      fetch("data/health.json", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
    ]);
    all = l.listings;
    generatedAt = new Date(l.generated_at);
    renderMeta(l, h);
    renderControls();
    readHash();
    render();
  } catch (e) {
    $("meta").textContent = "Couldn't load listings. If you opened this file directly, serve the folder instead (see README).";
  }
}

function renderMeta(l, h) {
  const live = all.filter((x) => x.status !== "closed").length;
  const orgs = new Set(all.map((x) => x.org)).size;
  const when = generatedAt.toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
  $("meta").textContent = `${live} live openings from ${orgs} organisations · updated ${when}`;
  if (h) {
    $("health").innerHTML = h.sources
      .map((s) => `<li>${esc(s.org)} <small>(${esc(s.source_id)})</small>: ${s.status === "ok"
        ? `${s.items} found`
        : `<span class="err">failed this run</span>`}</li>`)
      .join("");
  }
}

function renderControls() {
  const present = new Set(all.map((x) => x.kind));
  const chips = [["", "All"], ...Object.entries(KINDS).filter(([k]) => present.has(k))];
  $("kinds").innerHTML = chips
    .map(([k, label]) => `<button class="chip" data-kind="${k}" aria-pressed="false">${label}</button>`)
    .join("");
  $("kinds").addEventListener("click", (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    state.kind = b.dataset.kind;
    update();
  });
  const orgs = [...new Set(all.map((x) => x.org))].sort();
  $("org").insertAdjacentHTML("beforeend", orgs.map((o) => `<option>${esc(o)}</option>`).join(""));
  $("org").addEventListener("change", (e) => { state.org = e.target.value; update(); });
  $("q").addEventListener("input", (e) => { state.q = e.target.value; update(); });
  $("showClosed").addEventListener("change", (e) => { state.showClosed = e.target.checked; update(); });
}

// Filters live in the URL hash so a filtered view can be shared, e.g. #kind=internship&q=bengaluru
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  state.q = p.get("q") || "";
  state.kind = p.get("kind") || "";
  state.org = p.get("org") || "";
  state.showClosed = p.get("closed") === "1";
  $("q").value = state.q;
  $("org").value = state.org;
  $("showClosed").checked = state.showClosed;
}
function update() {
  const p = new URLSearchParams();
  if (state.q) p.set("q", state.q);
  if (state.kind) p.set("kind", state.kind);
  if (state.org) p.set("org", state.org);
  if (state.showClosed) p.set("closed", "1");
  history.replaceState(null, "", p.toString() ? "#" + p : location.pathname);
  render();
}

function matches(x) {
  if (!state.showClosed && x.status === "closed") return false;
  if (state.kind && x.kind !== state.kind) return false;
  if (state.org && x.org !== state.org) return false;
  if (state.q) {
    const hay = [x.title, x.org, x.unit, x.programme, x.summary, x.location?.city, KINDS[x.kind], ...(x.tags || [])].join(" ").toLowerCase();
    return state.q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.includes(w));
  }
  return true;
}

function badges(x, showNew) {
  const out = [];
  if (showNew && generatedAt - new Date(x.first_seen) < NEW_DAYS * 864e5) out.push(`<span class="badge new">New</span>`);
  if (x.status === "closing_soon") {
    const d = daysUntil(x.deadline);
    out.push(`<span class="badge soon">${d <= 0 ? "Closes today" : `Closes in ${d} day${d === 1 ? "" : "s"}`}</span>`);
  } else if (x.status === "open") out.push(`<span class="badge open">Open</span>`);
  else if (x.status === "closed") out.push(`<span class="badge closed">Closed</span>`);
  out.push(`<span class="badge">${esc(KINDS[x.kind] || x.kind)}</span>`);
  if (x.location?.city) out.push(`<span class="badge">${esc(x.location.city)}</span>`);
  return out.join("");
}

function deadlineLine(x) {
  if (x.deadline) return `<div class="deadline">Apply by <strong>${fmt(x.deadline)}</strong></div>`;
  if (x.status === "closed") return "";
  return `<div class="deadline">Deadline not listed: check the notice</div>`;
}

function card(x, showNew) {
  const links = [`<a href="${esc(x.source_url)}" target="_blank" rel="noopener">Official notice ↗</a>`];
  if (x.apply_url && x.apply_url !== x.source_url) links.push(`<a href="${esc(x.apply_url)}" target="_blank" rel="noopener">Apply ↗</a>`);
  for (const a of (x.attachments || []).slice(0, 2)) {
    if (a.url !== x.source_url) links.push(`<a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.label || "PDF")} (PDF)</a>`);
  }
  return `<li class="card${x.status === "closed" ? " is-closed" : ""}">
    <div class="org">${esc(x.org)}${x.unit ? " · " + esc(x.unit) : ""}</div>
    <h2>${esc(x.title)}</h2>
    ${x.summary ? `<p class="summary">${esc(x.summary)}</p>` : ""}
    <div class="badges">${badges(x, showNew)}</div>
    ${deadlineLine(x)}
    <div class="links">${links.join("")}</div>
  </li>`;
}

function render() {
  document.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c.dataset.kind === state.kind)));
  const shown = all.filter(matches);
  // On the very first scrape everything is "new"; the label only means something once that's not the case.
  const newShare = all.filter((x) => generatedAt - new Date(x.first_seen) < NEW_DAYS * 864e5).length / (all.length || 1);
  const showNew = newShare < 0.8;
  $("list").innerHTML = shown.map((x) => card(x, showNew)).join("");
  $("count").textContent = `${shown.length} ${shown.length === 1 ? "opening" : "openings"}`;
  $("empty").hidden = shown.length > 0;
}

load();
