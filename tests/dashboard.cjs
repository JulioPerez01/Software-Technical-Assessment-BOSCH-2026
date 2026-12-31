// Browser smoke tests against a running local FastAPI instance.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const url = process.env.DASHBOARD_URL || "http://127.0.0.1:8000";
const shots = process.env.SCREENSHOTS;

async function run() {
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || "chrome" });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    page.setDefaultTimeout(6000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
    const report = await (await page.request.get(url + "/api/v1/results")).json();
    const { metrics:m, anomaly_detection:a } = report;
    const visible = selector => page.locator(selector).first().waitFor({ state:"visible" });
    const text = selector => page.locator(selector).innerText();
    const chart = id => page.evaluate(id => {
      const c = Chart.getChart(id);
      return c.data.datasets.map(d => d.data.length);
    },id);
    async function snapshot(name) {
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(250);
      if (shots) {
        fs.mkdirSync("docs/screenshots", {recursive:true});
        await page.screenshot({path:"docs/screenshots/" + name + ".png"});
      }
    }
    async function noOverflow() {
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.goto(url);
    await visible("#breakdown tr");
    await snapshot("overview");
    assert.match(await page.title(), /Production Dashboard/);
    const repo = "https://github.com/JulioPerez01/Software-Technical-Assessment-BOSCH-2026";
    assert.equal(await page.getAttribute("aside a[href^='https']", "href"), repo);
    assert.equal(await page.getAttribute("#repo", "href"), repo);
    assert.equal(await page.locator('a[href="/docs"]').count(), 2);
    assert.match(await (await page.request.get(url + "/docs")).text(), /SwaggerUIBundle/);
    assert(await page.evaluate(() => [...document.querySelectorAll('link[rel="stylesheet"]')]
      .some(link => link.sheet && link.sheet.cssRules.length > 0)));
    assert.equal(await page.locator(".brand").innerText().then(s => s.replace(/\s+/g," ")), "Production Dashboard");
    const sidebarWidth = () => page.locator("#sidebar").evaluate(el => el.offsetWidth);
    const plotWidth = () => page.locator("#production").evaluate(el => el.offsetWidth);
    async function checkRail(expanded) {
      await page.waitForTimeout(320);
      assert.equal(await sidebarWidth(), expanded ? 240 : 72);
      assert.equal(await page.getAttribute("#rail-toggle","aria-expanded"), String(expanded));
      assert.equal(await page.getAttribute("nav [aria-current]","href"), "#overview");
      assert(await page.evaluate(() => [...document.querySelectorAll("canvas")].every(canvas =>
        !canvas.offsetWidth || Math.abs(canvas.offsetWidth - canvas.parentElement.clientWidth) < 2)));
      await noOverflow();
    }
    await checkRail(true);
    const initialWidth = await plotWidth();
    await page.click("#rail-toggle");
    await checkRail(false);
    assert(await plotWidth() > initialWidth);
    await page.hover('nav a[href="#anomalies"]');
    await visible("#rail-tip");
    assert.equal(await text("#rail-tip"),"Anomaly Detection");
    await page.mouse.move(500,100);
    await snapshot("compact");
    await page.reload();
    await visible("#breakdown tr");
    await checkRail(false);
    await page.focus("#rail-toggle");
    await page.keyboard.press("Enter");
    await checkRail(true);
    await page.setViewportSize({width:1280,height:800});
    await checkRail(true);
    await page.click("#rail-toggle");
    await checkRail(false);
    await page.click("#rail-toggle");
    await page.setViewportSize({width:1440,height:1000});
    await checkRail(true);
    console.log("Verified Production Dashboard, sidebar controls, persistence, tooltips and chart resize.");
    const fmt = n => n.toLocaleString("en-US");
    assert.deepEqual(await page.locator("#overview strong").allTextContents().then(values => values.slice(0,5)),
      [fmt(m.total_records),m.average_cycle_time.toFixed(2),fmt(m.total_defects),fmt(m.records_with_defects),m.error_percentage.toFixed(2)+"%"]);
    const checkRates = async metrics => {
      const cards = page.locator("#overview .kpis article");
      assert.equal(await cards.count(),5);
      assert.equal(await cards.nth(3).locator("strong").innerText(),fmt(metrics.records_with_defects));
      assert((await cards.nth(3).locator("p").innerText()).includes(metrics.defect_record_percentage.toFixed(2)+"%"));
      assert.equal(await cards.nth(4).locator("strong").innerText(),metrics.error_percentage.toFixed(2)+"%");
      assert((await cards.nth(4).locator("p").innerText()).includes(fmt(metrics.records_with_data_errors)+" records"));
    };
    await checkRates(m);
    assert.deepEqual(await page.evaluate(() => Chart.getChart("production").data.datasets[0].data),
      Object.values(m.production_count_by_machine));
    assert.deepEqual(await chart("ratio"),[2]);
    await noOverflow();
    const selectView = key => page.click('[data-view="' + key + '"]');
    const choices = await (await page.request.get(url + "/api/v1/filter-options")).json();
    for (const key of ["machine","product","status"]) {
      await page.click("#" + key + "-picker summary");
      const options = page.locator("#" + key + "-picker input");
      await options.first().check();
      if (key !== "status") await options.nth(1).check();
    }
    await page.fill('[name="date_from"]',choices.min_timestamp.slice(0,10));
    await page.fill('[name="date_to"]',choices.max_timestamp.slice(0,10));
    await page.click("#apply");
    await visible("#analysis-content");
    const filtered = await (await page.request.get(url + "/api/v1/analytics?" +
      await page.evaluate(() => new URLSearchParams(new FormData(document.querySelector("#filters"))).toString()))).json();
    assert.equal(await text("#overview .kpis article:first-child strong"),fmt(filtered.metrics.total_records));
    await checkRates(filtered.metrics);
    assert.equal(await page.locator("#breakdown tr").count(),2);
    assert.deepEqual(await chart("products-chart"),[2,2]);
    for (const [view,canvas] of [["status","status-chart"],["cycles","products-chart"],["defects","pareto"],["errors","detail-Machine"]]) {
      await selectView(view);
      await visible("#"+canvas);
      if (view === "errors") {
        assert.deepEqual(await page.evaluate(() => Chart.getChart("detail-Machine").data.datasets[0].data),
          Object.values(filtered.by_machine).map(group => group.error_percentage));
      }
      if (view === "defects") {
        assert.deepEqual(await page.evaluate(() => Chart.getChart("defect-rate-Machine").data.datasets[0].data),
          Object.values(filtered.by_machine).map(group => group.defect_record_percentage));
      }
      await noOverflow();
    }
    await page.click("#reset-filters");
    await visible("#analysis-content");
    await visible(".heat");
    await checkRates(m);
    await selectView("cycles");
    await snapshot("cycles");
    await selectView("volume");
    assert.equal(await text("#overview .kpis article:first-child strong"),fmt(m.total_records));
    await page.route("**/api/v1/analytics*",route=>route.fulfill({json:{metrics:{total_records:0}}}));
    await page.click("#apply");
    await page.getByText(/No events match/).waitFor();
    await page.unroute("**/api/v1/analytics*");
    await page.click("#reset-filters");
    await visible("#analysis-content");
    await page.selectOption("#order","count");
    await page.click("#breakdown a");
    await visible("#events tr");
    assert.equal(await text("#events tr:first-child td:nth-child(2)"),await page.inputValue("#machine"));
    await page.selectOption("#machine","");
    await page.evaluate(() => window.scrollTo(0,0));
    await snapshot("anomalies");
    assert.deepEqual(await chart("scatter"),[a.total_anomalies,a.normal_records]);
    assert.deepEqual(await chart("counts"),[Object.keys(a.anomalies_by_machine).length]);
    assert.equal(await page.evaluate(() => Chart.getChart("scores").data.datasets[0].data.reduce((s,n)=>s+n,0)),a.evaluated_records);
    const score = () => text("#events tr:first-child td:last-child");
    assert.equal(await score(),Math.min(...a.anomalies.map(p=>p.anomaly_score)).toFixed(6));
    await page.selectOption("#sort","-1");
    assert.equal(await score(),Math.max(...a.anomalies.map(p=>p.anomaly_score)).toFixed(6));
    await page.click("#next");
    assert.match(await text("#range"), /^11/);
    await page.click("#prev");
    await page.click('nav a[href="#quality"]');
    await visible("#errors details");
    await page.click("#errors summary >> nth=0");
    await page.click('nav a[href="#architecture"]');
    await visible(".flow");
    await page.click('nav a[href="#documentation"]');
    await visible("#endpoints a");
    async function checkDocumentation(manual) {
      assert.equal(await text("#title"), manual ? "User Manual" : "Technical Documentation");
      assert.equal(await page.isVisible("#chapter-index"), manual);
      assert.equal(await page.isVisible("#endpoints"), !manual);
    }
    await checkDocumentation(false);
    for (const [width,height] of [[820,1050],[390,844]]) {
      await page.setViewportSize({width,height});
      for (const key of ["anomalies","quality","architecture","documentation","manual","overview"]) {
        await page.click("#menu");
        await page.click('nav a[href="#'+key+'"]');
        await visible("#"+key);
        if (key === "documentation" || key === "manual") await checkDocumentation(key === "manual");
        await noOverflow();
      }
      await snapshot(width===390 ? "mobile":"tablet");
      for (const view of ["cycles","status","errors","defects","volume"]) {
        await selectView(view);
        await noOverflow();
      }
    }
    assert.deepEqual(errors,[]);
    console.log("Verified charts, KPIs, navigation, sorting, filtering, pagination, responsive layouts and console.");
    const path = "**/api/v1/results";
    await page.route(path, async route => {
      await new Promise(resolve => setTimeout(resolve,500));
      await route.fulfill({ status:503, json:{ detail:"Unavailable" } });
    });
    await page.click("#refresh");
    await visible("#notice");
    assert.match(await text("#notice span"),/Loading/);
    await visible("#retry");
    assert.match(await text("#notice span"),/Unable/);
    await page.unroute(path);
    await page.route(path,route=>route.fulfill({json:{...report,metrics:{...m,total_records:0}}}));
    await page.click("#retry");
    await visible("#retry");
    assert.match(await text("#notice span"),/No production/);
    await page.unroute(path);
    await page.route(path,route=>route.fulfill({json:{...report,anomaly_detection:null,
      metrics:{...m,total_defects:null,error_percentage:null,average_cycle_time:null}}}));
    const analytics = await (await page.request.get(url + "/api/v1/analytics")).json();
    await page.route("**/api/v1/analytics*",route=>route.fulfill({json:{...analytics,
      metrics:{...m,total_defects:null,error_percentage:null,average_cycle_time:null}}}));
    await page.click("#retry");
    await visible("#breakdown tr");
    assert.match(await text("#overview .kpis"),/Unavailable/);
    await page.unroute("**/api/v1/analytics*");
    await page.unroute(path);
    await page.click("#refresh");
    await visible("#ratio");
    await page.setViewportSize({width:1440,height:1000});
    await visible("#breakdown tr");
    const help = page.locator("#help-dialog");
    const first = page.locator("#overview .kpis .info-button").first();
    await first.focus();
    await page.keyboard.press("Enter");
    await visible("#help-dialog");
    assert.match(await text("#help-body"), /CSV row/);
    await page.keyboard.press("Escape");
    assert(await first.evaluate(button => document.activeElement === button));
    await first.click();
    await page.mouse.click(3,3);
    assert(!await help.isVisible());
    async function checkHelp() {
      const count = await page.evaluate(() => {
        const section = document.querySelector("main section:not([hidden])");
        const headings = section.querySelectorAll("article h2, .analysis-summary div > span, .flow b");
        for (const heading of headings) {
          if (!heading.querySelector(".info-button")) throw Error("No help for " + heading.textContent);
        }
        const buttons = [...section.querySelectorAll(".info-button")].filter(b => b.offsetWidth);
        const dialog = document.querySelector("#help-dialog");
        for (const button of buttons) {
          button.click();
          const expected = button.getAttribute("aria-label").slice(6);
          if (!dialog.open || dialog.querySelector("h2").textContent !== expected ||
              dialog.querySelector("p").textContent.length < 20) throw Error(expected);
          dialog.querySelector("button").click();
        }
        return buttons.length;
      });
      assert(count > 0);
    }
    const before = await text("#overview .kpis");
    const selection = await text("#selection");
    for (const view of ["volume","cycles","errors","defects","status"]) {
      await selectView(view);
      await checkHelp();
    }
    assert.equal(await text("#overview .kpis"),before);
    assert.equal(await text("#selection"),selection);
    for (const key of ["anomalies","quality","architecture","documentation"]) {
      await page.click('nav a[href="#'+key+'"]');
      await visible("#"+key);
      await checkHelp();
    }
    await page.click('nav a[href="#manual"]');
    await visible('nav a[href="#manual"][aria-current]');
    await checkDocumentation(true);
    for (const language of ["en","es"]) {
      await page.click('#languages [lang="'+language+'"]');
      const chapters = page.locator("#chapter-index button");
      assert.equal(await chapters.count(),12);
      for (const button of await chapters.all()) {
        await button.click();
        assert((await button.innerText()).endsWith(await text("#chapter h3")));
      }
    }
    await page.setViewportSize({width:390,height:844});
    await page.click("#chapter-index li:first-child button");
    assert.equal(await text("#chapter h3"),"Vista general del dashboard");
    await noOverflow();
    await page.click("#menu");
    await page.click('nav a[href="#overview"]');
    await first.click();
    await visible("#help-dialog");
    assert(await help.evaluate(el => el.scrollWidth <= el.clientWidth && el.offsetWidth < innerWidth));
    await help.locator("button").click();
    console.log("Verified contextual help, keyboard focus, mobile dialog and both manual languages.");
    assert.deepEqual(errors.filter(message => !message.includes("503 (Service Unavailable)")), []);
    console.log("Verified loading, 503, empty report, null metrics and retry.");
  } finally {
    await browser.close();
  }
}
run().catch(error => {console.error(error); process.exitCode=1;});
