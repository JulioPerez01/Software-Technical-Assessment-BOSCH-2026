// Local help never fetches data or changes the current selection.
import { chapters, topics } from "./help-content.js";

const dialog = document.querySelector("#help-dialog");
const body = document.querySelector("#help-body");

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

export function addHelp(host, key = host.textContent.trim()) {
  const topic = topics[key];
  if (!topic) throw new Error("Missing explanation for " + key);
  const title = host.textContent.trim() || key;
  const button = element("button", "i");
  button.type = "button";
  button.className = "info-button";
  button.setAttribute("aria-label", "About " + title);
  button.setAttribute("aria-haspopup", "dialog");
  button.onclick = () => {
    document.querySelector("#help-title").textContent = title;
    body.replaceChildren(element("p", topic.definition));
    for (const [label, value] of [["Calculation",topic.formula], ["How to read it",topic.interpretation], ["Scope",topic.scope]]) {
      if (value) body.append(element("h3", label), element("p", value));
    }
    dialog.showModal();
    dialog.scrollTop = 0;
  };
  host.append(button);
}

dialog.querySelector("button").onclick = () => dialog.close();
dialog.onclick = event => {
  if (event.target !== dialog) return;
  const box = dialog.getBoundingClientRect();
  if (event.clientX < box.left || event.clientX > box.right ||
      event.clientY < box.top || event.clientY > box.bottom) dialog.close();
};

for (const title of document.querySelectorAll("main article h2, .flow b")) {
  if (!title.closest("#manual")) addHelp(title, title.textContent === "Detected Anomalies"
    ? "Detected Anomalies table" : title.textContent.trim());
}
addHelp(document.querySelector("#filter-help"), "Global filters");

const index = document.querySelector("#chapter-index");
const chapter = document.querySelector("#chapter");
const languages = document.querySelectorAll("#languages button");
let current = 0;
let language = 0;

function readChapter(position, focus = false) {
  current = position;
  const [title, ...paragraphs] = chapters[current][language];
  chapter.replaceChildren(element("h3", title), ...paragraphs.map(text => element("p", text)));
  index.querySelectorAll("button").forEach((button, i) => {
    if (i === current) button.setAttribute("aria-current", "true");
    else button.removeAttribute("aria-current");
  });
  const back = element("button", language ? "Volver al índice" : "Back to contents");
  back.onclick = () => index.querySelector("[aria-current]").focus();
  chapter.append(back);
  if (focus) {
    chapter.focus({preventScroll:true});
    chapter.scrollIntoView({block:"nearest"});
  }
}

function showManual(choice) {
  language = choice;
  languages.forEach((button, i) => button.setAttribute("aria-pressed", String(i === choice)));
  document.querySelector("#manual").lang = languages[choice].lang;
  document.querySelector("#manual h2").textContent = choice ? "Índice" : "Contents";
  index.replaceChildren(...chapters.map((pair, i) => {
    const item = document.createElement("li");
    const button = element("button", (i + 1) + ". " + pair[choice][0]);
    button.onclick = () => readChapter(i, true);
    item.append(button);
    return item;
  }));
  readChapter(current);
}
languages.forEach((button, i) => button.onclick = () => showManual(i));
showManual(0);
