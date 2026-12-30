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
    const fmt = n => n.toLocaleString("en-US");
    assert.deepEqual(await page.locator("#overview strong").allTextContents().then(values => values.slice(0,4)),
      [fmt(m.total_records),m.average_cycle_time.toFixed(2),fmt(m.total_defects),m.error_percentage.toFixed(2)+"%"]);
    assert.deepEqual(await page.evaluate(() => Chart.getChart("production").data.datasets[0].data),
      Object.values(m.production_count_by_machine));
    assert.deepEqual(await chart("ratio"),[2]);
    await noOverflow();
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
    for (const [width,height] of [[820,1050],[390,844]]) {
      await page.setViewportSize({width,height});
      for (const key of ["anomalies","quality","architecture","documentation","overview"]) {
        await page.click("#menu");
        await page.click('nav a[href="#'+key+'"]');
        await visible("#"+key);
        await noOverflow();
      }
      await snapshot(width===390 ? "mobile":"tablet");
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
    await page.click("#retry");
    await visible("#breakdown tr");
    assert.match(await text("#overview .kpis"),/Unavailable/);
    await page.unroute(path);
    await page.click("#refresh");
    await visible("#ratio");
    console.log("Verified loading, 503, empty report, null metrics and retry.");
  } finally {
    await browser.close();
  }
}
run().catch(error => {console.error(error); process.exitCode=1;});
