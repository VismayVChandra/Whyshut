// Whyshut feed: loads data/listings.json and renders a searchable, filterable list.
// Personal bits (saved openings, last visit, filters) live in this browser's localStorage only.
const KINDS = {
  internship: "Internships",
  fellowship: "Fellowships / JRF",
  project_position: "Project roles",
  apprenticeship: "Apprenticeships",
  job: "Jobs",
  other: "Other",
};
const KEY = { saved: "whyshut:saved", lastVisit: "whyshut:lastVisit", filters: "whyshut:filters", prev: "whyshut:prevVisit" };
const state = { q: "", kind: "", org: "", showClosed: false, savedOnly: false };
let all = [];
let feeds = [];
let saved = new Set(JSON.parse(localStorage.getItem(KEY.saved) || "[]"));
let prevVisit = null;

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (iso, opts = { day: "numeric", month: "short", year: "numeric" }) => new Date(iso + "T00:00:00").toLocaleDateString("en-IN", opts);
const daysUntil = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(new Date().toDateString())) / 864e5);

// --- last visit: "new since your last visit" survives reloads within the same session ---
function trackVisit() {
  const inSession = sessionStorage.getItem(KEY.prev);
  if (inSession !== null) {
    prevVisit = inSession ? new Date(inSession) : null;
  } else {
    const last = localStorage.getItem(KEY.lastVisit);
    prevVisit = last ? new Date(last) : null;
    sessionStorage.setItem(KEY.prev, last || "");
  }
  localStorage.setItem(KEY.lastVisit, new Date().toISOString());
}
const isNewForYou = (x) => prevVisit && new Date(x.first_seen) > prevVisit;

async function load() {
  trackVisit();
  try {
    const [l, h, f] = await Promise.all([
      fetch("data/listings.json", { cache: "no-store" }).then((r) => r.json()),
      fetch("data/health.json", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
      fetch("feeds/index.json", { cache: "no-store" }).then((r) => r.json()).catch(() => []),
    ]);
    all = l.listings;
    feeds = f;
    // forget saved ids that no longer exist
    saved = new Set([...saved].filter((id) => all.some((x) => x.id === id)));
    persistSaved();
    renderMeta(l, h);
    renderWeek();
    renderControls();
    readFilters();
    render();
    setupCalendar();
  } catch (e) {
    $("meta").textContent = "Couldn't load listings. If you opened this file directly, serve the folder instead (see README).";
  }
}

function renderMeta(l, h) {
  const live = all.filter((x) => x.status !== "closed");
  const orgs = new Set(all.map((x) => x.org)).size;
  const when = new Date(l.generated_at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
  const fresh = live.filter(isNewForYou).length;
  $("meta").innerHTML = `${live.length} live openings from ${orgs} organisations · updated ${esc(when)}` +
    (fresh ? ` · <b class="hl">${fresh} new since your last visit</b>` : "");
  if (h) {
    $("health").innerHTML = h.sources
      .map((s) => `<li>${esc(s.org)} <small>(${esc(s.source_id)})</small>: ${s.status === "ok" ? `${s.items} found` : `<span class="err">failed this run</span>`}</li>`)
      .join("");
  }
}

function renderWeek() {
  const soon = all
    .filter((x) => x.status !== "closed" && x.deadline && daysUntil(x.deadline) >= 0 && daysUntil(x.deadline) <= 7)
    .sort((a, b) => a.deadline.localeCompare(b.deadline));
  $("week").hidden = soon.length === 0;
  const FIRST = 6;
  $("weekMore").hidden = soon.length <= FIRST;
  $("weekMore").textContent = `Show all ${soon.length}`;
  $("weekMore").onclick = () => {
    const open = $("week").classList.toggle("all");
    $("weekMore").textContent = open ? "Show fewer" : `Show all ${soon.length}`;
  };
  $("weekList").innerHTML = soon
    .map((x, i) => {
      const d = daysUntil(x.deadline);
      const when = d === 0 ? "today" : d === 1 ? "tomorrow" : fmt(x.deadline, { weekday: "short", day: "numeric", month: "short" });
      return `<li${i >= FIRST ? ' class="extra"' : ""}><a href="#card-${cssId(x.id)}" data-jump="${esc(x.id)}"><span class="when">${esc(when)}</span>
        <span class="t">${esc(x.title)}</span><span class="o">${esc(x.org)}</span></a></li>`;
    })
    .join("");
  $("weekList").addEventListener("click", (e) => {
    const a = e.target.closest("[data-jump]");
    if (!a) return;
    e.preventDefault();
    // make sure the card is visible, then scroll to it
    Object.assign(state, { q: "", kind: "", org: "", savedOnly: false });
    $("q").value = ""; $("org").value = "";
    update();
    const el = document.getElementById("card-" + cssId(a.dataset.jump));
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
    el?.classList.add("flash");
    setTimeout(() => el?.classList.remove("flash"), 1600);
  });
}
const cssId = (id) => id.replace(/[^a-z0-9]/gi, "-");

function renderControls() {
  const present = new Set(all.map((x) => x.kind));
  const chips = [["", "All"], ...Object.entries(KINDS).filter(([k]) => present.has(k))];
  $("kinds").innerHTML = chips.map(([k, label]) => `<button class="chip" data-kind="${k}" aria-pressed="false">${label}</button>`).join("");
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
  $("savedOnly").addEventListener("click", () => { state.savedOnly = !state.savedOnly; update(); });
  $("savedIcs").addEventListener("click", downloadSavedIcs);
  $("list").addEventListener("click", (e) => {
    const b = e.target.closest(".star");
    if (!b) return;
    const id = b.dataset.id;
    saved.has(id) ? saved.delete(id) : saved.add(id);
    persistSaved();
    render();
  });
}

function persistSaved() {
  localStorage.setItem(KEY.saved, JSON.stringify([...saved]));
}

// Filters live in the URL hash (shareable) and are remembered for the next visit.
function readFilters() {
  const src = location.hash.slice(1) || localStorage.getItem(KEY.filters) || "";
  const p = new URLSearchParams(src);
  state.q = p.get("q") || "";
  state.kind = p.get("kind") || "";
  state.org = p.get("org") || "";
  state.showClosed = p.get("closed") === "1";
  state.savedOnly = p.get("saved") === "1";
  if (state.org && !all.some((x) => x.org === state.org)) state.org = "";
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
  if (state.savedOnly) p.set("saved", "1");
  const s = p.toString();
  localStorage.setItem(KEY.filters, s);
  history.replaceState(null, "", s ? "#" + s : location.pathname);
  render();
  syncFeedPick();
}

function matches(x) {
  if (state.savedOnly && !saved.has(x.id)) return false;
  if (!state.showClosed && x.status === "closed" && !state.savedOnly) return false;
  if (state.kind && x.kind !== state.kind) return false;
  if (state.org && x.org !== state.org) return false;
  if (state.q) {
    const hay = [x.title, x.org, x.unit, x.programme, x.summary, x.location?.city, KINDS[x.kind], ...(x.tags || [])].join(" ").toLowerCase();
    return state.q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.includes(w));
  }
  return true;
}

function badges(x) {
  const out = [];
  if (isNewForYou(x)) out.push(`<span class="badge new">New since your last visit</span>`);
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
  if (x.deadline) {
    const note = x.extraction?.needs_review ? ` <span class="note">read from the PDF: please double-check</span>` : "";
    return `<div class="deadline">Apply by <strong>${fmt(x.deadline)}</strong>${note}</div>`;
  }
  if (x.status === "closed") return "";
  if (/^Rolling/.test(x.deadline_text || "")) return `<div class="deadline">Rolling: open until filled</div>`;
  return `<div class="deadline">Deadline not listed: check the notice</div>`;
}

function card(x) {
  const links = [`<a href="${esc(x.source_url)}" target="_blank" rel="noopener">Official notice ↗</a>`];
  if (x.apply_url && x.apply_url !== x.source_url) links.push(`<a href="${esc(x.apply_url)}" target="_blank" rel="noopener">Apply ↗</a>`);
  for (const a of (x.attachments || []).slice(0, 2)) {
    if (a.url !== x.source_url) links.push(`<a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.label || "PDF")} (PDF)</a>`);
  }
  const on = saved.has(x.id);
  return `<li class="card${x.status === "closed" ? " is-closed" : ""}" id="card-${cssId(x.id)}">
    <div class="cardtop">
      <div class="org">${esc(x.org)}${x.unit ? " · " + esc(x.unit) : ""}</div>
      <button class="star" type="button" data-id="${esc(x.id)}" aria-pressed="${on}" aria-label="${on ? "Remove from saved" : "Save"}: ${esc(x.title)}">${on ? "★" : "☆"}</button>
    </div>
    <h3>${esc(x.title)}</h3>
    ${x.summary ? `<p class="summary">${esc(x.summary)}</p>` : ""}
    <div class="badges">${badges(x)}</div>
    ${deadlineLine(x)}
    <div class="links">${links.join("")}</div>
  </li>`;
}

function render() {
  document.querySelectorAll("#kinds .chip").forEach((c) => c.setAttribute("aria-pressed", String(c.dataset.kind === state.kind)));
  $("savedOnly").setAttribute("aria-pressed", String(state.savedOnly));
  $("savedCount").textContent = saved.size;
  const shown = all.filter(matches);
  $("list").innerHTML = shown.map(card).join("");
  $("count").textContent = state.savedOnly
    ? `${shown.length} saved ${shown.length === 1 ? "opening" : "openings"}`
    : `${shown.length} ${shown.length === 1 ? "opening" : "openings"}`;
  $("empty").textContent = state.savedOnly ? "Nothing saved yet. Tap ☆ on an opening to keep it here." : "Nothing matches. Try clearing a filter.";
  $("empty").hidden = shown.length > 0;
  $("savedIcs").hidden = !(state.savedOnly && shown.some((x) => x.deadline && x.status !== "closed"));
}

// --- calendar ---------------------------------------------------------------
function feedUrl(slug) {
  return new URL(`feeds/${slug}.ics`, location.href).href;
}
function setupCalendar() {
  const dlg = $("cal");
  $("feedPick").innerHTML = feeds
    .map((f) => `<option value="${esc(f.slug)}">${esc(f.title)} (${f.deadlines} upcoming)</option>`)
    .join("");
  const local = ["localhost", "127.0.0.1", "[::1]", ""].includes(location.hostname) || location.protocol === "file:";
  $("localWarn").hidden = !local;
  $("feedPick").addEventListener("change", fillCalLinks);
  $("openCal").addEventListener("click", () => { syncFeedPick(); dlg.showModal(); });
  $("copyFeed").addEventListener("click", async () => {
    await navigator.clipboard.writeText(feedUrl($("feedPick").value));
    $("copyFeed").textContent = "Copied ✓";
    setTimeout(() => ($("copyFeed").textContent = "Copy link"), 1500);
  });
  syncFeedPick();
}
// Preselect the feed that matches the current filter (organisation first, then type).
function syncFeedPick() {
  if (!feeds.length) return;
  const want = (state.org && feeds.find((f) => f.org === state.org)) || (state.kind && feeds.find((f) => f.kind === state.kind)) || feeds[0];
  $("feedPick").value = want.slug;
  fillCalLinks();
}
function fillCalLinks() {
  const url = feedUrl($("feedPick").value);
  const webcal = url.replace(/^https?:\/\//, "webcal://");
  $("gcal").href = "https://calendar.google.com/calendar/render?cid=" + encodeURIComponent(webcal);
  $("webcal").href = webcal;
  $("dlFeed").href = url;
  const local = !$("localWarn").hidden;
  for (const id of ["gcal", "webcal", "copyFeed"]) $(id).toggleAttribute("disabled", local);
  for (const id of ["gcal", "webcal"]) $(id).setAttribute("aria-disabled", String(local));
}

// One-time .ics of the openings you saved (a download, not a subscription).
function downloadSavedIcs() {
  const pad = (n) => String(n).padStart(2, "0");
  const ymd = (d) => `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}`;
  const e = (s) => String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n");
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Whyshut//Saved//EN", "X-WR-CALNAME:Whyshut: my saved deadlines"];
  for (const x of all.filter((x) => saved.has(x.id) && x.deadline && x.status !== "closed")) {
    const d = new Date(x.deadline + "T00:00:00");
    const end = new Date(d); end.setDate(end.getDate() + 1);
    lines.push("BEGIN:VEVENT", `UID:${x.id.replace(":", "-")}@whyshut`, `DTSTAMP:${stamp}`,
      `DTSTART;VALUE=DATE:${ymd(d)}`, `DTEND;VALUE=DATE:${ymd(end)}`,
      `SUMMARY:${e("Deadline: " + x.title.slice(0, 120))}`,
      `DESCRIPTION:${e(x.org + "\nOfficial notice: " + x.source_url)}`, `URL:${x.source_url}`,
      "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P1D", `DESCRIPTION:${e("Tomorrow: " + x.title.slice(0, 80))}`, "END:VALARM",
      "END:VEVENT");
  }
  lines.push("END:VCALENDAR");
  const blob = new Blob([lines.join("\r\n") + "\r\n"], { type: "text/calendar" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "whyshut-saved.ics" });
  a.click();
  URL.revokeObjectURL(a.href);
}

load();
