// Production selection is independent of the full-batch model and quality views.
import { fetchAnalytics, fetchOptions } from "./api.js";
import { detailPlot, removeDetailCharts } from "./charts.js";
import { addHelp } from "./contextual-help.js";

const $ = selector => document.querySelector(selector);
const form = $("#filters");
const detail = $("#analysis-detail");
const format = (n, digits = 0) => n == null ? "—" :
  n.toLocaleString("en-US", {minimumFractionDigits: digits, maximumFractionDigits: digits});
const percent = n => n == null ? "—" : format(n, 2) + "%";
const label = key => ({unassigned:"Unassigned", unknown:"Unknown"})[key] || key;
const rate = g => percent(g.error_percentage);
const defectRate = g => (g.unknown_defect_records && g.defect_record_percentage != null ? "≥ " : "") + percent(g.defect_record_percentage);
const make = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};

let data, overview, options, applied = new URLSearchParams(), view = "volume", requestId = 0;
let error = "", busy = false;
const pickers = [
  ["machine", "Machine ID", "machine_id", "machines", "All Machines"],
  ["product", "Product ID", "product_id", "products", "All Products"],
  ["status", "Production Status", "production_status", "production_statuses", "All Statuses"],
];

function buildPicker([id, title, key, source, all]) {
  const field = $("#" + id + "-picker");
  const picker = make("details");
  const summary = make("summary", all);
  const menu = make("div", null, "options");
  const clear = make("button", all);
  clear.type = "button";
  const inputs = [];
  function update() {
    const names = inputs.filter(box => box.checked).map(box => label(box.value));
    summary.textContent = names.length > 1 ? names.length + " selected" : names[0] || all;
  }
  clear.onclick = () => { inputs.forEach(box => box.checked = false); update(); };
  menu.append(clear);
  for (const value of options[source]) {
    const item = make("label");
    const input = make("input");
    input.type = "checkbox";
    input.name = key;
    input.value = value;
    input.checked = applied.getAll(key).includes(value);
    input.onchange = update;
    inputs.push(input);
    item.append(input, label(value));
    menu.append(item);
  }
  const done = make("button","Done");
  done.type = "button";
  done.onclick = () => { picker.open = false; summary.focus(); };
  menu.append(done);
  picker.append(summary, menu);
  field.replaceChildren(make("span",title), picker);
  update();
}

function configure() {
  pickers.forEach(buildPicker);
  for (const key of ["date_from", "date_to"]) {
    const input = form.elements[key];
    input.min = options.min_timestamp?.slice(0,10) || "";
    input.max = options.max_timestamp?.slice(0,10) || "";
    input.value = applied.get(key) || "";
    input.disabled = !input.min;
  }
}

function setMessage(text) {
  $("#analysis-message").classList.toggle("loading",busy);
  $("#analysis-message").classList.toggle("error",Boolean(error) || text.startsWith("Start Date"));
  $("#analysis-message").hidden = !text;
  $("#analysis-message").textContent = text;
  $("#analysis-content").hidden = Boolean(text);
}

export async function initProduction(report, renderOverview) {
  ++requestId;
  overview = renderOverview;
  busy = false;
  error = "";
  form.hidden = false;
  $("#apply").disabled = false;
  try {
    const [choices, result] = await Promise.all([fetchOptions(), fetchAnalytics(applied)]);
    options = choices;
    configure();
    data = result;
  } catch {
    form.hidden = true;
    data = report;
    error = "Detailed analytics unavailable. Showing the full batch. Refresh to retry.";
  }
}

async function apply(params) {
  const version = ++requestId;
  busy = true;
  error = "";
  $("#apply").disabled = true;
  setMessage("Loading selection…");
  try {
    const result = await fetchAnalytics(params);
    if (version !== requestId) return;
    applied = params;
    data = result;
  } catch {
    error = "Could not load this selection. Apply Filters to retry or reset your filters.";
  } finally {
    if (version === requestId) {
      busy = false;
      $("#apply").disabled = false;
      if (!$("#overview").hidden) showProduction();
    }
  }
}

function closePickers(target) {
  form.querySelectorAll("details[open]").forEach(d => {
    if (!d.contains(target)) d.open = false;
  });
}
document.addEventListener("click", e => closePickers(e.target));
document.addEventListener("focusin", e => closePickers(e.target));
form.addEventListener("keydown", e => { if (e.key === "Escape") closePickers(null); });
form.onsubmit = event => {
  event.preventDefault();
  const params = new URLSearchParams(new FormData(form));
  for (const key of ["date_from","date_to"]) if (!params.get(key)) params.delete(key);
  if (params.has("date_from") && params.has("date_to") && params.get("date_from") > params.get("date_to")) {
    setMessage("Start Date must be on or before End Date.");
    return;
  }
  apply(params);
};
$("#reset-filters").onclick = () => {
  form.reset();
  for (const picker of form.querySelectorAll("details")) {
    picker.querySelector("input")?.dispatchEvent(new Event("change"));
  }
  apply(new URLSearchParams());
};
$("#views").onclick = event => {
  const next = event.target.dataset.view;
  if (!next || next === view) return;
  view = next;
  removeDetailCharts();
  detail.replaceChildren();
  showProduction();
};

function table(title, headers, rows, topic = title) {
  const card = make("article",null,"table-panel");
  const scroll = make("div",null,"scroll");
  const el = make("table");
  const head = el.createTHead().insertRow();
  headers.forEach(h => head.append(make("th",h)));
  const body = el.createTBody();
  rows.forEach(values => {
    const tr = body.insertRow();
    for (const value of values) {
      const td = tr.insertCell();
      if (value instanceof Node) td.append(value);
      else td.textContent = value;
    }
  });
  scroll.append(el);
  const heading = make("h2",title,"panel-top");
  addHelp(heading, topic);
  card.append(heading,scroll);
  detail.append(card);
}

function plot(id, title, names, datasets, mode) {
  let canvas = $("#" + id);
  if (!canvas) {
    const card = make("article",null,"detail-plot");
    const wrap = make("div",null,"plot");
    canvas = make("canvas");
    canvas.id = id;
    canvas.setAttribute("aria-label",title);
    canvas.setAttribute("role","img");
    wrap.append(canvas);
    const heading = make("h2",title);
    addHelp(heading);
    card.append(heading,wrap);
    detail.append(card);
  }
  detailPlot(id, names.map(label), datasets, mode);
}

function summary(items, note) {
  const card = make("article",null,"analysis-summary");
  for (const [title,value] of items) {
    const item = make("div");
    const heading = make("span",title);
    addHelp(heading);
    item.append(heading,make("strong",value));
    card.append(item);
  }
  card.append(make("p",note));
  detail.append(card);
}

function statusView() {
  const status = data.statuses;
  summary([
    ["Invalid or Missing Numeric Data",percent(data.numeric_issue_percentage)],
    ["Affected records",format(data.numeric_issue_records)],
    ["Critical validation errors",percent(data.critical_error_percentage)],
    ["Allowed missing downtime cycles",format(data.missing_downtime_cycles)],
  ],"Each affected event counts once. Missing downtime durations are allowed and excluded from numeric issues. Critical validation errors may also involve identifiers or timestamps.");
  plot("status-chart","Production Status Distribution",status.map(s=>s.status),
    [{label:"Events",data:status.map(s=>s.records)}],"donut");
  table("Status Summary",["Status","Records","Share"],status.map(s => {
    const category = make("span", s.status);
    addHelp(category);
    return [category, format(s.records), percent(s.percentage)];
  }));
}

function breakdowns() {
  const cycle = view === "cycles", defects = view === "defects";
  const key = cycle ? "active_average_cycle_time" : defects ? "total_defects" : "error_percentage";
  const metric = cycle ? "Active Cycle Time" : defects ? "Defects" : "Error Rate (%)";
  for (const [name,groups] of [["Machine",data.by_machine],["Product",data.by_product]]) {
    plot("detail-" + name,metric + " by " + name,Object.keys(groups),
      [{label:metric,data:Object.values(groups).map(row=>row[key])}],
      !defects && name === "Machine" ? "horizontal" : "bar");
    if (defects) {
      plot("defect-rate-" + name,"Defect Record Percentage by " + name,Object.keys(groups),
        [{label:"Records with defects (%)",data:Object.values(groups).map(row=>row.defect_record_percentage)}],
        name === "Machine" ? "horizontal" : "bar");
    }
  }
}

function matrix(machines, products, pairs) {
  const volume = view === "volume";
  const defects = view === "defects";
  const display = defects ? defectRate : rate;
  const key = defects ? "defect_record_percentage" : "error_percentage";
  const rows = machines.map(m => [label(m), ...products.map(p => {
    const g = pairs.get(m + "/" + p);
    if (volume) return format(g?.records ?? 0);
    if (!g) return "—";
    const cell = make("span",display(g) + " · n=" + g.records,"heat");
    if (g[key] != null) cell.style.backgroundColor =
      "color-mix(in srgb, var(--error) " + Math.min(32,g[key] * 2) + "%, var(--card))";
    return cell;
  }), volume ? format(data.by_machine[m].records) : display(data.by_machine[m])]);
  rows.push(["All machines",...products.map(p => volume ? format(data.by_product[p].records) : display(data.by_product[p])),
    volume ? format(data.metrics.total_records) : display({...data.metric_coverage, ...data.metrics})]);
  table(volume ? "Production Matrix" : defects ? "Defect Record Percentage by Machine and Product" : "Error Rate by Machine and Product",
    ["Machine ID",...products.map(label),"Overall"],rows);
}

function groupTable(name, groups, both = false) {
  const headers = both ? ["Machine ID","Product ID"] : [name];
  const columns = {
    volume: ["Events","Production share"],
    cycles: ["Average cycle","Cycles used"],
    defects: ["Defects","Defect share","Defect records","Defect record %","Known","Unknown"],
    errors: ["Error rate","Data errors","Events"],
  };
  const rows = Object.entries(groups).map(([key,g]) => {
    const ids = both ? [label(g.machine_id),label(g.product_id)] : [label(key)];
    const cells = {
      volume: [format(g.records),percent(g.production_share)],
      cycles: [format(g.active_average_cycle_time,2),format(g.active_cycle_records)],
      defects: [format(g.total_defects),percent(g.defect_share),format(g.records_with_defects),defectRate(g),format(g.known_defect_records),format(g.unknown_defect_records)],
      errors: [rate(g),format(g.records_with_data_errors),format(g.records)],
    };
    return [...ids,...cells[view]];
  });
  table(name,[...headers,...columns[view]],rows,view + "/" + name);
}

function analysis() {
  const {metrics:m,metric_coverage:c} = data;
  const machines = Object.keys(data.by_machine), products = Object.keys(data.by_product);
  const pairs = new Map(data.by_machine_product.map(g=>[g.machine_id + "/" + g.product_id,g]));
  if (view === "status") return statusView();
  if (view === "cycles") summary([
    ["Active Average Cycle Time",format(data.active_average_cycle_time,2)],
    ["Active cycles used",format(data.active_cycle_records)],
    ["Assessment average",format(m.average_cycle_time,2)],
    ["All cycles used",format(c.cycle_time_records_used)],
  ],"Active cycles use individual nonnegative Completed and Rejected durations. The assessment average includes downtime. The source does not specify units.");
  if (view === "defects") summary([
    ["Records with defects",format(m.records_with_defects)],["Known counts",format(data.known_defect_records)],
    ["Unknown counts",format(c.unknown_defect_records)],["Defect Record Percentage",defectRate({...c,...m})],
  ],"Share uses known defects. The defect record percentage counts each affected event once. ≥ marks a lower bound.");
  if (view === "errors") summary([
    ["Records with data errors",format(m.records_with_data_errors)],["Selected events",format(m.total_records)],
    ["Critical validation errors",percent(data.critical_error_percentage)],["Error Percentage",percent(m.error_percentage)],
  ],"Each row with missing, invalid or out-of-range data counts once, including downtime. Shading increases with the data error rate.");
  if (view !== "volume") breakdowns();
  if (view === "volume" || view === "cycles") {
    const volume = view === "volume";
    plot("products-chart",volume ? "Products by Machine" : "Active Cycle Time by Machine and Product",
      machines,products.map(p=>({label:label(p),data:machines.map(m=>{
        const pair = pairs.get(m + "/" + p);
        return volume ? pair?.records ?? 0 : pair?.active_average_cycle_time ?? null;
      })})),volume ? "stacked" : "bar");
  }
  if (view === "defects") {
    plot("pareto","Defect Pareto by Machine",data.pareto.map(p=>p.machine_id),[
      {label:"Known defects",data:data.pareto.map(p=>p.defects)},
      {label:"Cumulative share (%)",data:data.pareto.map(p=>p.cumulative_percentage),
        type:"line",yAxisID:"share",order:-1},
    ],"pareto");
  }
  if (view !== "cycles") matrix(machines,products,pairs);
  groupTable("Machine",data.by_machine);
  groupTable("Product",data.by_product);
  if (view !== "volume") groupTable("Machine and Product",data.by_machine_product,true);
}

export function showProduction() {
  if (busy) return setMessage("Loading selection…");
  if (form.hidden) {
    setMessage("");
    overview(data,false,"volume");
    $("#views").hidden = true;
    detail.hidden = true;
    $("#analysis-message").hidden = false;
    $("#analysis-message").textContent = error;
    return;
  }
  $("#views").hidden = detail.hidden = false;
  const filters = [...applied].map(([k,v])=> (k==="date_from"?"From ":k==="date_to"?"To ":"") + label(v));
  $("#selection").textContent = (filters.length ? "Active filters · " + filters.join(", ") : "All records")
    + " · " + format(data.metrics.total_records) + " events"
    + (data.undated_records ? " · " + data.undated_records + " undated" : "");
  setMessage(error || (!data.metrics.total_records ? "No events match these filters. Change the selection or reset filters." : ""));
  if ($("#analysis-content").hidden) return;
  for (const button of $("#views").children) button.setAttribute("aria-pressed",String(button.dataset.view === view));
  overview(data,Boolean(applied.size),view);
  detail.querySelectorAll("article:not(.detail-plot)").forEach(card => card.remove());
  analysis();
  const kpis = detail.querySelector(".analysis-summary");
  if (kpis) detail.prepend(kpis);
}
