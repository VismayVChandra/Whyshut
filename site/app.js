// Whyshut feed: loads data/listings.json and renders a searchable, filterable list.
// Personal bits (your list, application tracker, last visit, filters) live in this browser's
// localStorage only. Nothing about you is sent anywhere.
const REPO = "https://github.com/VismayVChandra/Whyshut";
const KINDS = {
  internship: "Internships",
  fellowship: "Fellowships / JRF",
  project_position: "Project roles",
  apprenticeship: "Apprenticeships",
  job: "Jobs",
  competition: "Competitions",
  other: "Other",
};
const STATUSES = {
  saved: "Saved",
  applied: "Applied",
  interview: "Interview",
  offer: "Offer 🎉",
  rejected: "Not selected",
  skipped: "Not applying",
};
// Subject ids come from whyshut/audience.py (FIELDS); keep the two lists in step.
const FIELDS = {
  mech: "Mechanical (all)", aero: "↳ Aerospace / Space", auto: "↳ Automobile & EV", robotics: "↳ Robotics & Automation",
  manufacturing: "↳ Manufacturing & Production", thermal: "↳ Thermal, Energy & HVAC", cad: "↳ Design & Simulation (CAD/CAE)",
  cse: "Computer Science / AI", ece: "Electronics & Communication", eee: "Electrical",
  civil: "Civil / Environmental", chemeng: "Chemical Engineering",
  materials: "Materials / Metallurgy", bio: "Biology / Biotech / Medical", physics: "Physics / Astronomy",
  chem: "Chemistry", maths: "Maths / Statistics", earth: "Earth, Climate & Ocean", design: "Design",
  mgmt: "Management / Humanities / Law",
};
const LEVELS = {
  ug: "Doing my bachelor's", grad: "Finished my bachelor's", pg: "Doing my master's",
  pgdone: "Finished my master's", phd: "Doing a PhD",
};
// course id -> [label, length in years]
const DEGREES = {
  btech: ["B.Tech / B.E.", 4], bsc: ["B.Sc / BCA / B.Com / B.A.", 3], bs: ["B.S. (4 years)", 4],
  dual: ["BS-MS / Integrated M.Sc / Dual degree / B.Arch", 5], diploma: ["Diploma", 3],
  mtech: ["M.Tech / M.E. / M.S.", 2], msc: ["M.Sc / MCA / MBA / M.A.", 2],
};
const UG_DEGREES = ["btech", "bsc", "bs", "dual", "diploma"];
const PG_DEGREES = ["mtech", "msc"];
const KEY = {
  track: "whyshut:track", saved: "whyshut:saved", lastVisit: "whyshut:lastVisit",
  filters: "whyshut:filters", prev: "whyshut:prevVisit", profile: "whyshut:profile", skipped: "whyshut:setupSkipped",
};
const state = { q: "", kind: "", org: "", field: "", fitOnly: false, view: "", showClosed: false, mine: false, mineStatus: "" };
let all = [];
let feeds = [];
let tips = [];
let health = null;
let prevVisit = null;

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (iso, opts = { day: "numeric", month: "short", year: "numeric" }) => new Date(iso + "T00:00:00").toLocaleDateString("en-IN", opts);
const daysUntil = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(new Date().toDateString())) / 864e5);
const cssId = (id) => id.replace(/[^a-z0-9]/gi, "-");

// --- your list / application tracker -------------------------------------------
// track = { [listingId]: { status, note, updated, snap: {title, org, deadline, source_url, kind} } }
// The snapshot keeps an entry readable even after the opening disappears from the site.
let track = loadTrack();
function loadTrack() {
  const t = JSON.parse(localStorage.getItem(KEY.track) || "{}");
  // one-time migration from the old "saved" list
  const old = JSON.parse(localStorage.getItem(KEY.saved) || "[]");
  for (const id of old) if (!t[id]) t[id] = { status: "saved", note: "", updated: new Date().toISOString() };
  if (old.length) localStorage.removeItem(KEY.saved);
  return t;
}
function persistTrack() { localStorage.setItem(KEY.track, JSON.stringify(track)); }
function snap(x) { return { title: x.title, org: x.org, unit: x.unit || null, deadline: x.deadline || null, source_url: x.source_url, kind: x.kind }; }
function setStatus(id, status) {
  const x = all.find((y) => y.id === id);
  if (!status) delete track[id];
  else track[id] = { ...(track[id] || { note: "" }), status, updated: new Date().toISOString(), snap: x ? snap(x) : track[id]?.snap };
  persistTrack();
}
// Entries you're tracking whose opening has since dropped off the site.
function ghosts() {
  const live = new Set(all.map((x) => x.id));
  return Object.entries(track)
    .filter(([id, t]) => !live.has(id) && t.snap)
    .map(([id, t]) => ({ id, ...t.snap, status: "closed", gone: true, tags: [], attachments: [], extraction: {} }));
}

// --- your profile and "My Space" ------------------------------------------------
// profile = { level, degree, year, fields: [] }, stored only in this browser.
let profile = JSON.parse(localStorage.getItem(KEY.profile) || "null");
const ordinal = (n) => n + (["th", "st", "nd", "rd"][n % 10 > 3 || Math.floor(n / 10) === 1 ? 0 : n % 10] || "th");
function profileText(p) {
  if (!p) return "";
  const deg = DEGREES[p.degree]?.[0];
  const where = ["ug", "pg"].includes(p.level) && deg
    ? `${ordinal(p.year)}-year ${deg.split(" / ")[0]}` : LEVELS[p.level];
  const f = p.fields.length ? p.fields.map((k) => FIELDS[k]).join(", ") : "any subject";
  return `${where} · ${f}`;
}
// Can someone with this profile apply? -> { ok, check, why }
function fit(x, p = profile) {
  if (!p) return null;
  const a = x.audience || { who: "unknown", levels: [], years: [], fields: [] };
  const len = DEGREES[p.degree]?.[1] || (p.level === "pg" ? 2 : 4);
  const studying = ["ug", "pg", "phd"].includes(p.level);
  const finalYear = ["ug", "pg"].includes(p.level) && p.year >= len;
  const yes = (why, check = false) => ({ ok: true, check, why });
  const no = (why) => ({ ok: false, check: false, why });
  switch (a.who) {
    case "students": {
      if (!studying) return no("For current students");
      if (a.levels.length && !a.levels.includes(p.level)) {
        const names = { ug: "bachelor's", pg: "master's", phd: "PhD" };
        return no(`For ${a.levels.map((l) => names[l]).join(" / ")} students`);
      }
      if (p.level === "ug" && a.years.length) {
        const ys = a.years.map((y) => (y === "final" ? len : y === "prefinal" ? len - 1 : y));
        return ys.includes(p.year) ? yes(`Open to ${ordinal(p.year)}-years`) : no(`Not open to ${ordinal(p.year)}-years`);
      }
      return a.basis === "kind" ? yes("For students: check the year and branch rules", true) : yes("For students like you");
    }
    case "graduates":
      if (["grad", "pg", "pgdone", "phd"].includes(p.level)) return yes("Needs a bachelor's degree: you have one");
      if (p.level === "ug" && finalYear) return a.final_year_ok ? yes("Final-years may apply") : yes("Needs a degree: final-years can often apply", true);
      return no("Needs a finished degree");
    case "postgrads":
      if (["pgdone", "phd"].includes(p.level)) return yes("Needs a master's or PhD: you qualify");
      if (p.level === "pg" && finalYear) return yes("Needs a master's: final-years can often apply", true);
      return no("Needs a master's or PhD");
    case "experienced":
      return no(a.experience_years ? `Needs ${a.experience_years}+ years' experience` : "Needs work experience");
    default:
      if (p.level === "ug" && !finalYear) return no("Eligibility not stated: usually needs a degree");
      return yes("Eligibility not stated: check the notice", true);
  }
}
// Mechanical and its family (whyshut/audience.py FAMILY): "Mechanical (all)" covers every sub-field;
// picking sub-fields narrows it.
const MECH = ["mech", "aero", "auto", "robotics", "manufacturing", "thermal", "cad"];
function expand(fields) {
  const subs = fields.filter((f) => MECH.includes(f) && f !== "mech");
  return fields.includes("mech") && !subs.length ? [...new Set([...fields, ...MECH])] : fields;
}
const fieldMatch = (x, p = profile) => {
  if (!p || !p.fields.length || !(x.audience?.fields || []).length) return true;
  const want = expand(p.fields);
  return x.audience.fields.some((f) => want.includes(f));
};
// "next-cycle" = a programme whose last call has closed but that usually comes back (e.g. summer internships).
const nextCycle = (x) => (x.tags || []).includes("next-cycle");
const forYou = (x) => x.status !== "closed" && fit(x)?.ok && fieldMatch(x);
// "Coming up": announced but not open yet (a known opening date), or back next cycle.
const comingUp = (x) => x.status === "upcoming" || nextCycle(x);
const inSpace = (x) => forYou(x) && !comingUp(x);    // can apply now
const laterInSpace = (x) => forYou(x) && comingUp(x); // can apply once it opens

// --- kind of role: full-time / on-site / duration / paid (whyshut/work.py) -------
function workParts(x) {
  const w = x.work;
  if (!w) return [];
  const u = new Set(w.usual || []);
  const say = (key, word) => (u.has(key) ? `Usually ${word.toLowerCase()}` : word);
  const parts = [];
  if (w.time) parts.push(say("time", { full_time: "Full-time", part_time: "Part-time" }[w.time]));
  if (w.mode) parts.push(say("mode", { onsite: "On-site", remote: "Remote", hybrid: "Hybrid" }[w.mode]));
  if (w.paid === true) parts.push(say("paid", "Paid"));
  else if (w.paid === false) parts.push("Unpaid");
  return parts;
}
function workLine(x) {
  const parts = workParts(x);
  if (!parts.length) return "";
  const guessed = (x.work.usual || []).length ? ` title="“Usually” means the notice doesn't say; it's what is normal for this kind of post"` : "";
  return `<div class="work"${guessed}>🧭 ${esc(parts.join(" · "))}</div>`;
}

// --- sharing on WhatsApp ----------------------------------------------------------
const siteBase = () => location.origin + location.pathname;
const cardLink = (x) => `${siteBase()}#card=${encodeURIComponent(x.id)}`;
const plain = (t, n = 100) => { const s = String(t).replace(/[*_~`]/g, "").replace(/\s+/g, " ").trim(); return s.length > n ? s.slice(0, n - 1) + "…" : s; };
function whenText(x) {
  if (x.status === "upcoming" && x.opens_on) return `opens ${fmt(x.opens_on, { day: "numeric", month: "short" })}`;
  if (x.deadline) return `apply by ${fmt(x.deadline, { day: "numeric", month: "short" })}`;
  return "";
}
function shareText(x) {
  const lines = [`*${plain(x.title, 140)}*`, plain(x.org + (x.unit ? ", " + x.unit : ""), 120)];
  const when = whenText(x);
  if (when) lines.push(`📅 ${when[0].toUpperCase() + when.slice(1)}`);
  if (x.work?.duration) lines.push(`⏳ Duration: ${x.work.duration}`);
  const parts = workParts(x);
  if (parts.length) lines.push(`🧭 ${parts.join(" · ")}`);
  lines.push(`🔗 Official notice: ${x.source_url}`, "", `Found on Whyshut (more openings + deadline reminders): ${cardLink(x)}`);
  return lines.join("\n");
}
const waHref = (text) => "https://wa.me/?text=" + encodeURIComponent(text);
let pendingCard = null;
function jumpToCard() {
  const id = pendingCard;
  pendingCard = null;
  update();  // shows the opening and tidies the address bar
  const el = document.getElementById("card-" + cssId(id));
  if (!el) return;
  el.scrollIntoView({ block: "center" });
  el.classList.add("flash");
  setTimeout(() => el.classList.remove("flash"), 2400);
}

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
const isNewForYou = (x) => prevVisit && !x.gone && new Date(x.first_seen) > prevVisit;

async function load() {
  trackVisit();
  try {
    const [l, h, f, t] = await Promise.all([
      fetch("data/listings.json", { cache: "no-store" }).then((r) => r.json()),
      fetch("data/health.json", { cache: "no-store" }).then((r) => r.json()).catch(() => null),
      fetch("feeds/index.json", { cache: "no-store" }).then((r) => r.json()).catch(() => []),
      fetch("data/tips.json", { cache: "no-store" }).then((r) => r.json()).catch(() => []),
    ]);
    all = l.listings;
    feeds = f;
    tips = t;
    // refresh snapshots of tracked openings that are still listed
    for (const x of all) if (track[x.id]) track[x.id].snap = snap(x);
    persistTrack();
    health = h;
    renderMeta(l, h);
    setupWeek();
    renderControls();
    readFilters();
    setupProfile();
    render();
    setupCalendar();
    setupDigest();
    if (pendingCard) jumpToCard();
    else if (!profile && !localStorage.getItem(KEY.skipped)) openSetup();
    // a shared link opened while the site is already open only changes the hash
    window.addEventListener("hashchange", () => {
      if (!new URLSearchParams(location.hash.slice(1)).get("card")) return;
      readFilters();
      jumpToCard();
    });
  } catch (e) {
    console.error(e);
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
  $("suggestLink").href = `${REPO}/issues/new?template=opening.yml`;
  $("tipLink").href = `${REPO}/issues/new?template=tip.yml`;
  $("helpLink").href = `${REPO}/blob/main/CONTRIBUTING.md`;
}

function renderWeek() {
  const soon = (state.view === "space" && profile ? all.filter(inSpace) : all)
    .filter((x) => !["closed", "upcoming"].includes(x.status) && x.deadline && daysUntil(x.deadline) >= 0 && daysUntil(x.deadline) <= 7)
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
      const mine = track[x.id] ? ` <span class="mine">${esc(STATUSES[track[x.id].status])}</span>` : "";
      return `<li${i >= FIRST ? ' class="extra"' : ""}><a href="#card-${cssId(x.id)}" data-jump="${esc(x.id)}"><span class="when">${esc(when)}</span>
        <span class="t">${esc(x.title)}${mine}</span><span class="o">${esc(x.org)}</span></a></li>`;
    })
    .join("");
  $("weekTitle").textContent = state.view === "space" && profile ? "Closing in the next 7 days, for you" : "Closing in the next 7 days";
}
function setupWeek() {
  $("weekList").addEventListener("click", (e) => {
    const a = e.target.closest("[data-jump]");
    if (!a) return;
    e.preventDefault();
    Object.assign(state, { q: "", kind: "", org: "", field: "", mine: false, mineStatus: "" });
    $("q").value = ""; $("org").value = ""; $("field").value = "";
    update();
    const el = document.getElementById("card-" + cssId(a.dataset.jump));
    el?.scrollIntoView({ behavior: "smooth", block: "center" });
    el?.classList.add("flash");
    setTimeout(() => el?.classList.remove("flash"), 1600);
  });
}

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
  const fieldsPresent = new Set([...all.flatMap((x) => x.audience?.fields || []), "mech"]);
  $("field").insertAdjacentHTML("beforeend", Object.entries(FIELDS).filter(([k]) => fieldsPresent.has(k))
    .map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join(""));
  $("field").addEventListener("change", (e) => { state.field = e.target.value; update(); });
  $("fitOnly").addEventListener("change", (e) => { state.fitOnly = e.target.checked; update(); });
  $("tabSpace").addEventListener("click", () => {
    if (!profile) return openSetup();
    state.view = "space"; state.mine = false; update();
  });
  $("tabAll").addEventListener("click", () => { state.view = "all"; state.mine = false; update(); });
  $("watchList").addEventListener("click", (e) => {
    const b = e.target.closest("[data-org]");
    if (!b) return;
    Object.assign(state, { view: "all", mine: false, org: b.dataset.org, field: "", kind: "", q: "" });
    $("org").value = state.org; $("field").value = ""; $("q").value = "";
    update();
    $("count").scrollIntoView({ behavior: "smooth", block: "start" });
  });
  $("q").addEventListener("input", (e) => { state.q = e.target.value; update(); });
  $("showClosed").addEventListener("change", (e) => { state.showClosed = e.target.checked; update(); });
  $("mineBtn").addEventListener("click", () => { state.mine = !state.mine; state.mineStatus = ""; update(); });
  $("mineStatuses").addEventListener("click", (e) => {
    const b = e.target.closest(".chip");
    if (!b) return;
    state.mineStatus = b.dataset.status;
    update();
  });
  $("savedIcs").addEventListener("click", downloadMyIcs);
  $("exportBtn").addEventListener("click", exportList);
  $("importFile").addEventListener("change", importList);

  // Card interactions (event delegation, since cards are re-rendered)
  for (const el of [$("list"), $("laterList")]) el.addEventListener("click", (e) => {
    const star = e.target.closest(".star");
    if (star) {
      setStatus(star.dataset.id, track[star.dataset.id] ? null : "saved");
      render();
    }
  });
  for (const el of [$("list"), $("laterList")]) el.addEventListener("change", (e) => {
    const sel = e.target.closest(".status");
    if (sel) {
      setStatus(sel.dataset.id, sel.value || null);
      render();
    }
  });
  let t;
  for (const el of [$("list"), $("laterList")]) el.addEventListener("input", (e) => {
    const ta = e.target.closest(".note-input");
    if (!ta || !track[ta.dataset.id]) return;
    clearTimeout(t);
    t = setTimeout(() => {
      track[ta.dataset.id].note = ta.value.slice(0, 2000);
      track[ta.dataset.id].updated = new Date().toISOString();
      persistTrack();
    }, 300);
  });
}

// Filters live in the URL hash (shareable) and are remembered for the next visit.
function readFilters() {
  const src = location.hash.slice(1) || localStorage.getItem(KEY.filters) || "";
  const p = new URLSearchParams(src);
  if (p.get("card")) {
    // a shared link to one opening: show it in Explore all with no filters, then scroll to it
    pendingCard = p.get("card");
    Object.assign(state, { q: "", kind: "", org: "", field: "", fitOnly: false, view: "all", mine: false, mineStatus: "",
      showClosed: all.some((x) => x.id === pendingCard && x.status === "closed") });
    $("q").value = ""; $("org").value = ""; $("field").value = ""; $("fitOnly").checked = false; $("showClosed").checked = state.showClosed;
    return;
  }
  state.q = p.get("q") || "";
  state.kind = p.get("kind") || "";
  state.org = p.get("org") || "";
  state.field = FIELDS[p.get("field")] ? p.get("field") : "";
  state.fitOnly = p.get("fit") === "1";
  state.view = p.get("view") === "all" || !profile ? "all" : "space";
  state.showClosed = p.get("closed") === "1";
  state.mine = p.get("mine") === "1" || p.get("saved") === "1";
  state.mineStatus = STATUSES[p.get("status")] ? p.get("status") : "";
  if (state.org && !all.some((x) => x.org === state.org)) state.org = "";
  $("q").value = state.q;
  $("org").value = state.org;
  $("field").value = state.field;
  $("fitOnly").checked = state.fitOnly;
  $("showClosed").checked = state.showClosed;
}
function update() {
  const p = new URLSearchParams();
  if (state.q) p.set("q", state.q);
  if (state.kind) p.set("kind", state.kind);
  if (state.org) p.set("org", state.org);
  if (state.field) p.set("field", state.field);
  if (state.fitOnly) p.set("fit", "1");
  if (state.view === "all" && profile) p.set("view", "all");
  if (state.showClosed) p.set("closed", "1");
  if (state.mine) p.set("mine", "1");
  if (state.mine && state.mineStatus) p.set("status", state.mineStatus);
  const s = p.toString();
  localStorage.setItem(KEY.filters, s);
  history.replaceState(null, "", s ? "#" + s : location.pathname);
  render();
  syncFeedPick();
}

function matches(x, later = false) {
  if (state.mine) {
    if (!track[x.id]) return false;
    if (state.mineStatus && track[x.id].status !== state.mineStatus) return false;
  } else {
    if (state.view === "space" && profile && !(later ? laterInSpace(x) : inSpace(x))) return false;
    if (state.view !== "space" && state.fitOnly && profile && !fit(x).ok) return false;
    if (!state.showClosed && x.status === "closed") return false;
  }
  // A subject filter also keeps student openings with no subject stated (open to any branch, e.g. most
  // internships); research posts with no subject are left out, since nothing says they fit.
  const xf = x.audience?.fields || [];
  if (state.field && (xf.length ? !xf.some((f) => expand([state.field]).includes(f))
                                : x.audience?.who !== "students")) return false;
  if (state.kind && x.kind !== state.kind) return false;
  if (state.org && x.org !== state.org) return false;
  if (state.q) {
    const hay = [x.title, x.org, x.unit, x.programme, x.summary, x.location?.city, KINDS[x.kind], ...(x.tags || [])].join(" ").toLowerCase();
    return state.q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.includes(w));
  }
  return true;
}

// --- tips from past applicants -------------------------------------------------
function tipsFor(x) {
  return tips.filter((t) => {
    const m = t.match || {};
    if (m.source_id && m.source_id !== x.source_id) return false;
    if (m.org && m.org !== x.org) return false;
    if (m.programme) {
      const hay = `${x.programme || ""} ${x.title}`.toLowerCase();
      if (!hay.includes(m.programme.toLowerCase())) return false;
    }
    return Boolean(m.source_id || m.org || m.programme);
  });
}
function tipsBlock(x) {
  const list = tipsFor(x);
  if (!list.length) return "";
  return `<details class="tips"><summary>💡 ${list.length} tip${list.length === 1 ? "" : "s"} from past applicants</summary>
    <ul>${list.map((t) => `<li>${esc(t.text)}<span class="by">${esc(t.by || "Anonymous")}${t.year ? ", " + esc(t.year) : ""}</span></li>`).join("")}</ul>
  </details>`;
}

// --- cards ---------------------------------------------------------------------
function badges(x) {
  const out = [];
  const f = !x.gone && x.status !== "closed" ? fit(x) : null;
  const why = f && f.ok && nextCycle(x) ? "You can apply next time it opens"
    : f && f.ok && x.status === "upcoming" ? "You can apply once it opens" : f?.why;
  if (f) out.push(`<span class="badge ${f.ok ? (f.check ? "check" : "fit") : "nofit"}" title="Read from the notice's text: the notice decides">${f.ok ? (f.check ? "⚠ " : "✓ ") : "✕ "}${esc(why)}</span>`);
  if (isNewForYou(x)) out.push(`<span class="badge new">New since your last visit</span>`);
  if (x.gone) out.push(`<span class="badge closed">No longer listed</span>`);
  else if (x.status === "upcoming" && x.opens_on) {
    const d = daysUntil(x.opens_on);
    out.push(`<span class="badge upcoming">Opens ${d <= 1 ? (d <= 0 ? "today" : "tomorrow") : fmt(x.opens_on, { day: "numeric", month: "short" })}</span>`);
  } else if ((x.tags || []).includes("next-cycle")) out.push(`<span class="badge upcoming">Next cycle</span>`);
  else if (x.status === "closing_soon") {
    const d = daysUntil(x.deadline);
    out.push(`<span class="badge soon">${d <= 0 ? "Closes today" : `Closes in ${d} day${d === 1 ? "" : "s"}`}</span>`);
  } else if (x.status === "open") out.push(`<span class="badge open">Open</span>`);
  else if (x.status === "closed") out.push(`<span class="badge closed">Closed</span>`);
  if (x.work?.duration) out.push(`<span class="badge dur" title="How long it lasts, as stated on the official page or PDF">⏳ ${esc(x.work.duration)}</span>`);
  if ((x.tags || []).includes("company")) out.push(`<span class="badge">🏢 Company</span>`);
  out.push(`<span class="badge">${esc(KINDS[x.kind] || x.kind)}</span>`);
  if (x.location?.city) out.push(`<span class="badge">${esc(x.location.city)}</span>`);
  return out.join("");
}

function deadlineLine(x) {
  if (x.status === "upcoming" && x.opens_on && x.deadline) {
    return `<div class="deadline">Applications open <strong>${fmt(x.opens_on)}</strong>, close <strong>${fmt(x.deadline)}</strong></div>`;
  }
  if ((x.tags || []).includes("next-cycle") && x.deadline_text) {
    return `<div class="deadline">${esc(x.deadline_text)}</div>`;
  }
  if (x.deadline) {
    const note = x.extraction?.needs_review ? ` <span class="note">read from the PDF: please double-check</span>` : "";
    const verb = x.status === "closed" ? "Closed" : "Apply by";
    return `<div class="deadline">${verb} <strong>${fmt(x.deadline)}</strong>${note}</div>`;
  }
  if (x.status === "closed") return "";
  if (/^Rolling/.test(x.deadline_text || "")) return `<div class="deadline">Rolling: open until filled</div>`;
  return `<div class="deadline">Deadline not listed: check the notice</div>`;
}

function trackerRow(x) {
  const t = track[x.id];
  if (!t) return "";
  const opts = Object.entries(STATUSES).map(([k, v]) => `<option value="${k}"${t.status === k ? " selected" : ""}>${v}</option>`).join("");
  return `<div class="tracker">
    <label>My status <select class="status" data-id="${esc(x.id)}">${opts}<option value="">Remove from my list</option></select></label>
    <details class="note"${t.note ? " open" : ""}><summary>${t.note ? "My notes" : "Add a note"}</summary>
      <textarea class="note-input" data-id="${esc(x.id)}" rows="2" maxlength="2000" placeholder="e.g. emailed Prof. on 12 Dec, need NOC from HoD">${esc(t.note)}</textarea>
    </details>
  </div>`;
}

function card(x) {
  const links = [`<a href="${esc(x.source_url)}" target="_blank" rel="noopener">Official notice ↗</a>`];
  if (x.apply_url && x.apply_url !== x.source_url) links.push(`<a href="${esc(x.apply_url)}" target="_blank" rel="noopener">Apply ↗</a>`);
  for (const a of (x.attachments || []).slice(0, 2)) {
    if (a.url !== x.source_url) links.push(`<a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.label || "PDF")} (PDF)</a>`);
  }
  if (!x.gone) links.push(`<a class="wa" href="${esc(waHref(shareText(x)))}" target="_blank" rel="noopener" aria-label="Share on WhatsApp: ${esc(x.title)}">Share on WhatsApp</a>`);
  const on = Boolean(track[x.id]);
  return `<li class="card${x.status === "closed" ? " is-closed" : ""}${on ? " is-mine" : ""}" id="card-${cssId(x.id)}">
    <div class="cardtop">
      <div class="org">${esc(x.org)}${x.unit ? " · " + esc(x.unit) : ""}</div>
      <button class="star" type="button" data-id="${esc(x.id)}" aria-pressed="${on}" aria-label="${on ? "Remove from my list" : "Add to my list"}: ${esc(x.title)}">${on ? "★" : "☆"}</button>
    </div>
    <h3>${esc(x.title)}</h3>
    ${x.summary ? `<p class="summary">${esc(x.summary)}</p>` : ""}
    <div class="badges">${badges(x)}</div>
    ${deadlineLine(x)}
    ${workLine(x)}
    <div class="links">${links.join("")}</div>
    ${tipsBlock(x)}
    ${trackerRow(x)}
  </li>`;
}

function renderMineBar() {
  const counts = {};
  for (const t of Object.values(track)) counts[t.status] = (counts[t.status] || 0) + 1;
  const total = Object.keys(track).length;
  $("mineCount").textContent = total;
  $("mineBar").hidden = !state.mine;
  if (!state.mine) return;
  const chips = [["", `All (${total})`], ...Object.entries(STATUSES).filter(([k]) => counts[k]).map(([k, v]) => [k, `${v} (${counts[k]})`])];
  $("mineStatuses").innerHTML = chips
    .map(([k, label]) => `<button class="chip" data-status="${k}" aria-pressed="${state.mineStatus === k}">${esc(label)}</button>`)
    .join("");
}

function render() {
  document.querySelectorAll("#kinds .chip").forEach((c) => c.setAttribute("aria-pressed", String(c.dataset.kind === state.kind)));
  $("mineBtn").setAttribute("aria-pressed", String(state.mine));
  const space = state.view === "space" && profile && !state.mine;
  $("tabSpace").setAttribute("aria-pressed", String(Boolean(space)));
  $("tabAll").setAttribute("aria-pressed", String(state.view !== "space" && !state.mine));
  $("spaceBar").hidden = !space;
  $("setupNudge").hidden = Boolean(profile) || state.mine;
  $("fitOnlyWrap").hidden = !profile || Boolean(space);
  if (profile) $("spaceWho").innerHTML = `For you: <b>${esc(profileText(profile))}</b>`;
  renderWeek();
  renderMineBar();
  const pool = state.mine ? [...all, ...ghosts()] : all;
  const shown = pool.filter((x) => matches(x));
  // In My Space, sure matches come before "check the notice" ones (the sort is stable, so deadlines stay in order).
  if (space) shown.sort((a, b) => fit(a).check - fit(b).check);
  $("list").innerHTML = shown.map(card).join("");
  const soonFirst = (a, b) => (a.status === "upcoming" ? 0 : 1) - (b.status === "upcoming" ? 0 : 1) || (a.opens_on || "9999").localeCompare(b.opens_on || "9999");
  const later = space ? all.filter((x) => matches(x, true)).sort(soonFirst) : [];
  $("later").hidden = !later.length;
  $("laterList").innerHTML = later.map(card).join("");
  $("count").textContent = state.mine
    ? `${shown.length} in my list`
    : `${shown.length} ${shown.length === 1 ? "opening" : "openings"}${space ? " you can apply for" : ""}`;
  if (space) {
    const eligible = all.filter((x) => x.status !== "closed" && !comingUp(x) && fit(x).ok).length;
    const other = eligible - all.filter(inSpace).length;
    $("spaceHelp").textContent = (other > 0 ? `${other} more you can apply for are in other subjects. ` : "") +
      "Openings you can't apply for yet are hidden here; see them in Explore all.";
  }
  $("empty").textContent = state.mine
    ? "Your list is empty. Tap ☆ on an opening to keep it here and track your application."
    : space ? (later.length
      ? `Nothing open for you right now, but ${later.length} ${later.length === 1 ? "is" : "are"} coming up below. Tap ☆ to keep one and get reminded.`
      : "Nothing open for you right now. Add more subjects (Edit above), or look in Explore all; new openings arrive twice a day.")
    : "Nothing matches. Try clearing a filter.";
  $("empty").hidden = shown.length > 0;
  renderWatch(space);
  $("savedIcs").hidden = !(state.mine && shown.some((x) => x.deadline && x.status !== "closed"));
}

// --- companies we watch: every company source, with its openings or "none right now" -------------
const MONTH = (ym) => new Date(`${ym}-01T00:00:00`).toLocaleString("en-IN", { month: "short", year: "numeric" });
const fieldName = (f) => (FIELDS[f] || f).replace(/^↳ /, "").replace(" (all)", "");

function renderWatch(space) {
  const cos = (health?.sources || []).filter((s) => (s.fields || []).length);
  // In My Space: companies in your subjects; in Explore: those in the chosen subject, else all.
  const want = space && profile?.fields.length ? expand(profile.fields) : state.field ? expand([state.field]) : null;
  const shown = cos.filter((s) => !want || s.fields.some((f) => want.includes(f)));
  $("watch").hidden = !shown.length || state.mine;
  if (!shown.length) return;
  const open = (s) => all.filter((x) => x.source_id === s.source_id && x.status !== "closed").length;
  const rows = shown.map((s) => ({ s, n: open(s) }))
    .sort((a, b) => (b.n > 0) - (a.n > 0) || a.s.org.localeCompare(b.s.org));
  const hiring = rows.filter((r) => r.n).length;
  $("watchSum").textContent = `${shown.length} companies · ${hiring} with student openings now`;
  $("watchList").innerHTML = rows.map(({ s, n }) => {
    const when = s.checked_at ? new Date(s.checked_at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) : "";
    const now = n
      ? `<button class="link" data-org="${esc(s.org)}" type="button">${n} ${n === 1 ? "opening" : "openings"} now →</button>`
      : `<span class="none">None right now</span>`;
    const check = s.status === "ok" ? `checked ${esc(when)}` : `<span class="err">couldn't check last time</span>`;
    const months = (s.posted_months || []).map(MONTH);
    const past = months.length ? ` · has posted in ${esc(months.join(", "))}` : "";
    return `<li><b>${esc(s.org)}</b> <small>${esc(s.fields.map(fieldName).join(", "))}</small><br>${now} <small>· ${check}${past}</small></li>`;
  }).join("");
}

// --- export / import (move your list to another device) -------------------------
function exportList() {
  const blob = new Blob([JSON.stringify({ whyshut: 1, exported: new Date().toISOString(), track }, null, 1)], { type: "application/json" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "whyshut-my-list.json" });
  a.click();
  URL.revokeObjectURL(a.href);
}
async function importList(e) {
  const file = e.target.files[0];
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    if (!data || data.whyshut !== 1 || typeof data.track !== "object") throw new Error("not a Whyshut list");
    let added = 0;
    for (const [id, t] of Object.entries(data.track)) {
      if (!t || !STATUSES[t.status]) continue;
      const mine = track[id];
      // keep whichever entry was updated last
      if (!mine || new Date(t.updated || 0) > new Date(mine.updated || 0)) {
        track[id] = { status: t.status, note: String(t.note || "").slice(0, 2000), updated: t.updated || new Date().toISOString(), snap: t.snap || mine?.snap };
        added++;
      }
    }
    persistTrack();
    render();
    $("importMsg").textContent = `Imported ${added} entr${added === 1 ? "y" : "ies"}.`;
  } catch (err) {
    $("importMsg").textContent = "That file isn't a Whyshut list export.";
  }
  e.target.value = "";
}

// --- setup ("introduction") dialog --------------------------------------------
const draft = { level: "ug", degree: "btech", year: 1, fields: [] };
function openSetup() {
  Object.assign(draft, profile ? { ...profile, fields: [...profile.fields] } : { level: "ug", degree: "btech", year: 1, fields: [] });
  draft.degree ||= "btech";
  draft.year ||= 1;
  $("clearProfile").hidden = !profile;
  drawSetup();
  $("setup").showModal();
}
function drawSetup() {
  $("pLevel").innerHTML = Object.entries(LEVELS)
    .map(([k, v]) => `<button type="button" class="chip" role="radio" data-level="${k}" aria-checked="${draft.level === k}" aria-pressed="${draft.level === k}">${esc(v)}</button>`)
    .join("");
  const studying = ["ug", "pg"].includes(draft.level);
  $("degreeStep").hidden = !studying;
  $("fieldsNum").textContent = studying ? "3" : "2";
  if (studying) {
    const list = draft.level === "ug" ? UG_DEGREES : PG_DEGREES;
    if (!list.includes(draft.degree)) draft.degree = list[0];
    $("pDegree").innerHTML = list.map((k) => `<option value="${k}"${draft.degree === k ? " selected" : ""}>${esc(DEGREES[k][0])}</option>`).join("");
    const len = DEGREES[draft.degree][1];
    draft.year = Math.min(Math.max(1, draft.year), len);
    $("pYear").innerHTML = Array.from({ length: len }, (_, i) => i + 1)
      .map((y) => `<option value="${y}"${draft.year === y ? " selected" : ""}>${ordinal(y)} year${y === len ? " (final)" : ""}</option>`).join("");
  }
  $("pFields").innerHTML = Object.entries(FIELDS)
    .map(([k, v]) => `<button type="button" class="chip" data-field="${k}" aria-pressed="${draft.fields.includes(k)}">${esc(v)}</button>`)
    .join("");
}
function setupProfile() {
  $("pLevel").addEventListener("click", (e) => {
    const b = e.target.closest("[data-level]");
    if (b) { draft.level = b.dataset.level; drawSetup(); }
  });
  $("pDegree").addEventListener("change", (e) => { draft.degree = e.target.value; drawSetup(); });
  $("pYear").addEventListener("change", (e) => { draft.year = Number(e.target.value); });
  $("pFields").addEventListener("click", (e) => {
    const b = e.target.closest("[data-field]");
    if (!b) return;
    const k = b.dataset.field;
    draft.fields = draft.fields.includes(k) ? draft.fields.filter((f) => f !== k) : [...draft.fields, k];
    b.setAttribute("aria-pressed", String(draft.fields.includes(k)));
  });
  $("editProfile").addEventListener("click", openSetup);
  $("startSetup").addEventListener("click", openSetup);
  $("clearProfile").addEventListener("click", () => {
    profile = null;
    localStorage.removeItem(KEY.profile);
    $("setup").close();
    state.view = "all";
    update();
  });
  $("setup").addEventListener("close", () => {
    const v = $("setup").returnValue;
    if (v === "save") {
      const studying = ["ug", "pg"].includes(draft.level);
      profile = { level: draft.level, degree: studying ? draft.degree : null, year: studying ? draft.year : null, fields: draft.fields };
      localStorage.setItem(KEY.profile, JSON.stringify(profile));
      state.view = "space"; state.mine = false; state.fitOnly = false;
      update();
    } else if (!profile) {
      localStorage.setItem(KEY.skipped, "1");  // don't ask again on every visit; the nudge stays
    }
    $("setup").returnValue = "";
  });
}

// --- weekly digest for WhatsApp groups ------------------------------------------
function digestText(scope) {
  const pick = {
    students: (x) => x.audience?.who === "students",
    space: (x) => inSpace(x),
    all: () => true,
  }[scope] || (() => true);
  const pool = all.filter((x) => x.status !== "closed" && !nextCycle(x) && pick(x));
  const weekAgo = Date.now() - 7 * 864e5;
  const byDate = (a, b) => (a.deadline || "9999").localeCompare(b.deadline || "9999");
  const fresh = pool.filter((x) => new Date(x.first_seen) >= weekAgo).sort(byDate);
  const closing = pool.filter((x) => !fresh.includes(x) && x.deadline && daysUntil(x.deadline) >= 0 && daysUntil(x.deadline) <= 7).sort(byDate);
  const MAX = 8;
  const item = (x) => {
    const when = whenText(x);
    const info = [x.work?.duration, when].filter(Boolean).join(", ");
    return `• *${plain(x.org, 40)}*: ${plain(x.title, 90)}${info ? ` (${info})` : ""}\n  ${cardLink(x)}`;
  };
  const section = (title, list) => list.length
    ? [`${title} (${list.length})`, ...list.slice(0, MAX).map(item), ...(list.length > MAX ? [`  …and ${list.length - MAX} more on the site`] : []), ""]
    : [];
  const who = { students: "for students", space: profile ? `for ${profileText(profile)}` : "", all: "" }[scope];
  const today = new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short" });
  const lines = [
    `*Whyshut weekly${who ? " " + who : ""}* 📣 ${today}`,
    "Internships and openings from IITs, ISRO, DRDO and more, the ones that never reach job sites.",
    "",
    ...section("🆕 *New this week*", fresh),
    ...section("⏰ *Closing in the next 7 days*", closing),
  ];
  if (!fresh.length && !closing.length) lines.push("Nothing new this week. Programmes that open again soon are on the site.", "");
  lines.push(`👉 All openings, your own My Space and free deadline reminders: ${siteBase()}`);
  return lines.join("\n");
}
function setupDigest() {
  const dlg = $("digest");
  const fill = () => {
    const text = digestText($("digestScope").value);
    $("digestText").value = text;
    $("digestWa").href = waHref(text);
  };
  $("openDigest").addEventListener("click", () => {
    const spaceOpt = $("digestScope").querySelector('[value="space"]');
    spaceOpt.hidden = spaceOpt.disabled = !profile;
    if (!profile && $("digestScope").value === "space") $("digestScope").value = "students";
    fill();
    dlg.showModal();
  });
  $("digestScope").addEventListener("change", fill);
  $("digestCopy").addEventListener("click", async () => {
    await navigator.clipboard.writeText($("digestText").value);
    $("digestCopy").textContent = "Copied ✓";
    setTimeout(() => ($("digestCopy").textContent = "Copy text"), 1500);
  });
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

// One-time .ics of the deadlines in your list (a download, not a subscription).
function downloadMyIcs() {
  const pad = (n) => String(n).padStart(2, "0");
  const ymd = (d) => `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}`;
  const e = (s) => String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n");
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Whyshut//MyList//EN", "X-WR-CALNAME:Whyshut: my deadlines"];
  for (const x of all.filter((x) => track[x.id] && !["rejected", "skipped", "offer"].includes(track[x.id].status) && x.deadline && x.status !== "closed")) {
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
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "whyshut-my-deadlines.ics" });
  a.click();
  URL.revokeObjectURL(a.href);
}

// --- installable app (PWA) ----------------------------------------------------
function setupApp() {
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).catch(() => {});
  }
  // Android / desktop Chrome & Edge: show our own Install button.
  let deferred = null;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferred = e;
    $("installBtn").hidden = false;
  });
  $("installBtn").addEventListener("click", async () => {
    if (!deferred) return;
    deferred.prompt();
    await deferred.userChoice;
    deferred = null;
    $("installBtn").hidden = true;
  });
  window.addEventListener("appinstalled", () => ($("installBtn").hidden = true));
  // iPhone/iPad Safari has no install prompt: show a one-time hint instead.
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const standalone = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  if (ios && !standalone && !localStorage.getItem("whyshut:iosHint")) $("iosHint").hidden = false;
  $("iosHintClose").addEventListener("click", () => {
    localStorage.setItem("whyshut:iosHint", "1");
    $("iosHint").hidden = true;
  });
  // Offline notice
  const net = () => ($("offline").hidden = navigator.onLine);
  window.addEventListener("online", net);
  window.addEventListener("offline", net);
  net();
}

setupApp();
load();
