import { checkHealth, fetchResults } from "./api.js";
import { bars, ring, detectionCharts, clearCharts } from "./charts.js";
import { initProduction, showProduction } from "./production.js";
import { addHelp } from "./contextual-help.js";

const $ = selector => document.querySelector(selector);
const pages = {
  overview: ["Production Overview", "Production metrics and machine performance for the latest batch."],
  anomalies: ["Anomaly Detection", "Full batch · Production filters do not affect Isolation Forest results."],
  quality: ["Data Quality", "Full batch · Review validation, missing values and coverage before production filters."],
  architecture: ["System Architecture", "Follow a production event from CSV input to the web dashboard."],
  documentation: ["Technical Documentation", "API reference, validation and project limitations."],
  manual: ["User Manual", "Explore production data and interpret results."],
};
const paths = {
  manual:"M5 3h14v18H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2 M3 19q0-2 2-2h14 M8 8h7 M8 12h5",
  panel:"M4 3h16q1 0 1 2v14q0 2-1 2H4q-1 0-1-2V5q0-2 1-2z M9 3v18 M17 9l-3 3 3 3",
  grid:"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  pulse:"M2 12h5l3-9 4 18 3-9h5",
  shield:"M12 2 3 6v5q0 7 9 11 9-4 9-11V6z M8 12l3 3 5-6",
  flow:"M9 2h6v5H9z M2 17h6v5H2z M16 17h6v5h-6z M5 17v-5h14v5 M12 7v5",
  book:"M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14",
  code:"m7 7-5 5 5 5m10 0 5-5-5-5m-4-4-2 18",
  git:"M5 3v12m0 0a3 3 0 1 0 .1 0M19 9a3 3 0 1 0-.1 0M19 9q0 8-11 8",
  external:"M7 17 18 6M7 6h11v11",arrow:"M4 12h16m-6-6 6 6-6 6",
  refresh:"M20 10a8 8 0 1 0 0 5 M20 4v6h-6",menu:"M3 5h18M3 12h18M3 19h18",
  factory:"M2 21V9l7 4V9l7 4 1-10h4l1 18z M6 17h1m4 0h1m4 0h1",
  records:"M3 6l9-4 9 4-9 4z M3 12l9 4 9-4 M3 18l9 4 9-4",
  clock:"M12 3a9 9 0 1 0 .1 0M12 7v5l4 2",
  warning:"M10 4q2-3 4 0l8 15q1 2-2 2H4q-3 0-2-2zM12 9v5m0 3v.1",
  percent:"M5 19 19 5M7 4a3 3 0 1 0 .1 0M17 14a3 3 0 1 0 .1 0",
};

function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}

function icon(name) {
  const el = node("i");
  el.setAttribute("aria-hidden", "true");
  // Only the fixed SVG path constants above are used as markup.
  el.innerHTML = '<svg viewBox="0 0 24 24"><path d="' + paths[name] + '"/></svg>';
  return el;
}
document.querySelectorAll("[data-icon]").forEach(el => el.replaceWith(icon(el.dataset.icon)));

const fmt = (value, digits = 0, unit = "") => Number.isFinite(value)
  ? value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits }) + unit
  : "Unavailable";
const machineName = key => key === "unassigned" ? "Unassigned" : key;
const titleCase = key => key.replaceAll("_"," ").replace(/^./, ch => ch.toUpperCase());
let report, page = 0, loading = false, failed = false;
const pageSize = 10;

function cards(section, items) {
  $("#" + section + " .kpis").replaceChildren(...items.map(([title, value, hint, symbol, color]) => {
    const item = node("article", null, color);
    const label = node("h2");
    const caption = node("span", title);
    addHelp(caption, section === "quality" && title === "Total Input Records" ? "Batch input" : title);
    label.append(caption);
    label.append(icon(symbol));
    item.append(label, node("strong", value), node("p", hint));
    return item;
  }));
}

let currentMetrics;
function productionBars() {
  const entries = Object.entries(currentMetrics.production_count_by_machine);
  if ($("#order").value === "count") entries.sort((a,b) => b[1] - a[1]);
  bars("production", entries);
}

function overview({ metrics: m, metric_coverage: c }, filtered, view) {
  const a = report.anomaly_detection;
  currentMetrics = m;
  const unknown = c.unknown_defect_records;
  const limited = unknown ? fmt(unknown) + " unknown · Lower bound" : "All counts available";
  cards("overview", [
    ["Total Input Records", fmt(m.total_records), filtered ? "Selected events" : "All production events", "records"],
    ["Average Cycle Time", fmt(m.average_cycle_time, 2), fmt(c.cycle_time_records_used) + " records · Unit unspecified", "clock", "teal"],
    ["Total Defects", fmt(m.total_defects), limited, "warning", "orange"],
    ["Defect Count", fmt(m.records_with_defects),
      (unknown && m.defect_record_percentage != null ? "≥ " : "") + fmt(m.defect_record_percentage, 2, "%") + " of records with defects", "records", "orange"],
    ["Error Percentage", fmt(m.error_percentage, 2, "%"), fmt(m.records_with_data_errors) + " records with data errors", "percent", "red"],
  ]);
  $("#volume").hidden = view !== "volume";
  if (view !== "volume") return;
  productionBars();
  const available = Boolean(a?.evaluated_records);
  $("#split .ratio-chart").hidden = !available;
  $("#legend").replaceChildren();
  if (available) {
    ring(a);
    $("#rate").textContent = fmt(a.anomaly_percentage, 2, "%");
    for (const [label, count, color] of [["Normal",a.normal_records,"var(--primary)"],["Anomalous",a.total_anomalies,"var(--error)"]]) {
      const line = node("div", null, "line");
      const dot = node("span", null, "dot");
      dot.style.color = color;
      line.append(dot, label, node("b", fmt(count)));
      $("#legend").append(line);
    }
    $("#legend").append(node("p", fmt(a.evaluated_records) + " evaluated · " + fmt(a.excluded_records) + " excluded"));
  } else $("#legend").textContent = "No evaluated observations in this report.";
  $("#breakdown").replaceChildren(...Object.entries(m.production_count_by_machine).map(([id,count]) => {
    const row = node("tr");
    const name = node("td", machineName(id));
    name.prepend(icon("factory"));
    const n = a?.anomalies_by_machine[id];
    const detail = node("td");
    if (Number.isFinite(n)) {
      const link = node("a", "Review", "action");
      link.href = "#anomalies";
      link.append(icon("arrow"));
      link.onclick = () => {
        $("#machine").value = id;
        page = 0;
        window.addEventListener("hashchange", () => {
          $("#machine").closest("article").scrollIntoView();
          $("#machine").focus({preventScroll:true});
        }, {once:true});
      };
      detail.append(link);
    } else detail.textContent = "Not evaluated";
    row.append(name, node("td",fmt(count)), node("td",Number.isFinite(n) ? fmt(n) : "—"), detail);
    return row;
  }));
}

function eventTable() {
  const id = $("#machine").value;
  const direction = Number($("#sort").value);
  const events = report.anomaly_detection.anomalies.filter(p => !id || p.machine_id === id)
    .sort((a,b) => direction * (a.anomaly_score - b.anomaly_score) || a.source_row - b.source_row);
  const start = page * pageSize;
  const rows = events.slice(start, start + pageSize).map(p => {
    const row = node("tr");
    const cells = ["#" + p.source_row, p.machine_id, fmt(p.cycle_time,2), fmt(p.temperature,2),
      fmt(p.defect_count), p.production_status, fmt(p.anomaly_score,6)];
    row.append(...cells.map(value => node("td",value)));
    return row;
  });
  $("#events").replaceChildren(...rows);
  $("#range").textContent = events.length ? (start + 1) + "–" + (start + rows.length) + " of " + fmt(events.length) + " anomalies" : "No anomalies match this selection.";
  $("#prev").disabled = page === 0;
  $("#next").disabled = start + pageSize >= events.length;
}

function detection(a) {
  cards("anomalies", [
    ["Evaluated Records",fmt(a.evaluated_records),"Production attempts","records"],
    ["Detected Anomalies",fmt(a.total_anomalies),"Statistical flags","warning","red"],
    ["Anomaly Percentage",fmt(a.anomaly_percentage,2,"%"),"Of evaluated records","percent","red"],
    ["Excluded Records",fmt(a.excluded_records),"Without a prediction","shield","teal"],
  ]);
  detectionCharts(a);
  eventTable();
}

function line(label, value) {
  const row = node("div",null,"line");
  row.append(label,node("b",value));
  return row;
}

function quality({data_quality:q, metrics:m, metric_coverage:c, anomaly_detection:a}) {
  cards("quality", [
    ["Total Input Records",fmt(q.original_records),"Before processing","records"],
    ["Valid Records",fmt(q.valid_records),fmt(q.warning_only_records) + " with warnings only","shield","teal"],
    ["Invalid Records",fmt(q.invalid_records),"Critical data quality errors","warning","red"],
    ["Duplicate Records",fmt(q.duplicate_records),"Additional copies retained","records","orange"],
  ]);
  $("#coverage").replaceChildren(
    line("Cycle times used for the average",fmt(c.cycle_time_records_used) + " of " + fmt(m.total_records)),
    line("Unknown defect counts",fmt(c.unknown_defect_records)),
    line("Records with defects",fmt(m.records_with_defects)),
    line("Records with data errors",fmt(m.records_with_data_errors)),
    line("Statistical anomalies · Unusual cycle and temperature patterns",fmt(a?.total_anomalies)),
    node("p","Unknown counts limit the defect total and defect record percentage. Warnings may overlap, and statistical flags require investigation.")
  );
  const references = node("details");
  references.append(node("summary","Data error rows (" + q.data_error_rows.length + ")"),
    node("p", q.data_error_rows.length ? "Rows " + q.data_error_rows.join(", ") : "None reported."));
  $("#coverage").append(references);
  $("#missing").replaceChildren(...Object.entries(q.missing_by_column).map(([k,v]) => line(titleCase(k),fmt(v))));
  for (const [key, group] of Object.entries({errors:q.errors,warnings:q.warnings,excluded:a?.excluded_by_reason})) {
    const list = Object.entries(group || {}).map(([rule,refs]) => {
      const entry = node("details");
      entry.append(node("summary",titleCase(rule) + " (" + refs.length + ")"),node("p","Rows " + refs.join(", ")));
      return entry;
    });
    $("#" + key).replaceChildren(...(list.length ? list : [node("p",group ? "None reported." : "Detection unavailable.")]));
  }
  $("#steps").replaceChildren(...q.transformations.map(step => node("li",step)));
}

function menu(open) {
  $("#sidebar").classList.toggle("open",open);
  $("#backdrop").hidden = !open;
  $("#menu").setAttribute("aria-expanded",String(open));
  $(".workspace").inert = open;
  if (open) $("#sidebar a[aria-current]")?.focus();
}

const smallScreen = matchMedia("(max-width: 1080px)");
const toggle = $("#rail-toggle");
const tip = $("#rail-tip");
const root = document.documentElement;
function syncSidebar() {
  const expanded = !root.classList.contains("compact");
  toggle.setAttribute("aria-expanded",String(expanded));
  toggle.setAttribute("aria-label",expanded ? "Collapse sidebar" : "Expand sidebar");
  tip.hidden = true;
}
syncSidebar();
toggle.onclick = () => {
  root.classList.toggle("compact");
  syncSidebar();
  try {
    localStorage.setItem("production.sidebar",root.classList.contains("compact") ? "compact" : "expanded");
  } catch { /* Navigation still works with storage disabled. */ }
};

// A fixed tooltip stays visible even when the navigation rail scrolls.
for (const control of document.querySelectorAll("#sidebar a, #rail-toggle")) {
  if (!control.hasAttribute("aria-label")) control.setAttribute("aria-label",control.textContent.trim());
  function showTip() {
    if (smallScreen.matches || (control !== toggle && !root.classList.contains("compact"))) return;
    const bounds = control.getBoundingClientRect();
    tip.textContent = control.getAttribute("aria-label");
    tip.style.top = Math.min(innerHeight - 22, Math.max(22, bounds.top + bounds.height / 2)) + "px";
    tip.style.left = $("#sidebar").getBoundingClientRect().right + 8 + "px";
    tip.hidden = false;
  }
  control.onmouseenter = control.onfocus = showTip;
  control.onmouseleave = control.onblur = () => { tip.hidden = true; };
}
$("#sidebar").onscroll = () => { tip.hidden = true; };

function render() {
  const hash = location.hash.slice(1);
  const key = Object.hasOwn(pages, hash) ? hash : "overview";
  const [title, subtitle] = pages[key];
  document.title = title + " · Production Dashboard";
  $("#crumb").textContent = $("#title").textContent = title;
  $("#subtitle").textContent = subtitle;
  document.querySelectorAll("nav a").forEach(link => {
    if (link.hash === "#" + key) link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  });
  clearCharts();
  document.querySelectorAll("main section").forEach(section => section.hidden = true);
  const staticPage = ["documentation","architecture","manual"].includes(key);
  const message = staticPage ? "" : loading ? "Loading batch results…" :
    failed ? "Unable to load the production report. Check the connection and batch availability." :
    !report?.metrics.total_records ? "No production records are available." :
    key === "anomalies" && !report.anomaly_detection?.evaluated_records ?
      (report.anomaly_detection ? "No eligible records. Excluded: " + fmt(report.anomaly_detection.excluded_records) : "Anomaly detection is unavailable for this batch.") : "";
  $("#notice").hidden = !message;
  $("#notice").classList.toggle("error",failed);
  $("#notice").classList.toggle("loading",loading);
  $("#notice span").textContent = message;
  $("#retry").hidden = loading;
  if (message) return;
  $("#" + key).hidden = false;
  if (key === "overview") showProduction();
  if (key === "anomalies") detection(report.anomaly_detection);
  if (key === "quality") quality(report);
}

async function refresh() {
  if (loading) return;
  loading = $("#refresh").disabled = true;
  failed = false;
  render();
  $("#health").textContent = "Checking API";
  $("#health").className = "ml-auto";
  const health = checkHealth().catch(() => false).then(ok => {
    $("#health").textContent = ok ? "API connected" : "API unavailable";
    $("#health").classList.add(ok ? "online" : "offline");
  });
  try {
    report = await fetchResults();
    await initProduction(report, overview);
    page = 0;
    const ids = Object.keys(report.anomaly_detection?.anomalies_by_machine || {});
    $("#machine").replaceChildren(new Option("All machines",""), ...ids.map(id => new Option(id,id)));
  } catch {
    failed = true;
    report = undefined;
  }
  await health;
  loading = $("#refresh").disabled = false;
  render();
}

$("#repo").href = $("aside a[href^='https']").href;
for (const [url,info] of Object.entries({
  "/health":"Service status", "/api/v1/metrics":"Production metrics", "/api/v1/machines":"Machine counts",
  "/api/v1/data-quality":"Validation and coverage", "/api/v1/anomalies":"Isolation Forest results", "/api/v1/results":"Complete batch report",
  "/api/v1/filter-options":"Available filters", "/api/v1/analytics":"Filtered production metrics",
})) {
  const anchor = node("a","GET " + url);
  anchor.href = url;
  $("#endpoints").append(line(anchor,info));
}
$("#order").onchange = productionBars;
$("#machine").onchange = $("#sort").onchange = () => { page = 0; eventTable(); };
$("#prev").onclick = () => { page--; eventTable(); };
$("#next").onclick = () => { page++; eventTable(); };
$("#retry").onclick = $("#refresh").onclick = refresh;
$("#menu").onclick = () => menu(true);
$("#backdrop").onclick = () => { menu(false); $("#menu").focus(); };
$("#sidebar").onclick = event => {
  if (event.target.closest("a")) {
    tip.hidden = true;
    if (smallScreen.matches) menu(false);
  }
};
window.addEventListener("keydown", event => {
  if (event.key !== "Escape") return;
  tip.hidden = true;
  if ($("#sidebar").classList.contains("open")) {
    menu(false);
    $("#menu").focus();
  }
});
window.addEventListener("hashchange", () => { render(); window.scrollTo(0,0); });
matchMedia("(max-width: 560px)").addEventListener("change",render);
smallScreen.addEventListener("change",() => { menu(false); syncSidebar(); });
refresh();
