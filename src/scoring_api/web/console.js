// Behaviour of the console: build the form, send requests, show answers.
//
// What it does: reads the contract of the API, sends scores, and lists what happened.
// Who calls it: the browser, after index.html is loaded.
//
//   /openapi.json -> fields -> POST /scores -> score, reasons, "first" or "repeat"

// A short name for the lookup that is used everywhere.
const find = (id) => document.getElementById(id);
// Friendly start values; the limits come from the contract.
const START = { income_monthly: 5000, debt_ratio: 0.3, months_as_customer: 24, late_payments_12m: 1 };
// The contract accepts up to a million; a slider that long could not be used, so sliders end earlier.
const SLIDER_END = { income_monthly: 20000, debt_ratio: 2, months_as_customer: 240, late_payments_12m: 12 };

// The address printed in the terminal carries the client keys after the # sign.
if (location.hash.length > 1) {
  // Kept for this tab only, so a reload still works and closing the tab forgets them.
  sessionStorage.setItem("keys", location.hash.slice(1));
  // Remove the keys from the address bar, where a screenshot would show them.
  history.replaceState(null, "", "/");
}
// Name and key of each client, for example shop and bank-app.
const keys = new URLSearchParams(sessionStorage.getItem("keys") ?? "");
// One key per decision; a retry sends the same one again.
let decision = crypto.randomUUID();
// The last created score, for the buttons Read and Erase.
let current = "";

// Creates an element with text; textContent never runs text as code.
function element(tag, text = "", properties = {}) {
  // Properties such as type or name are copied in one step.
  return Object.assign(document.createElement(tag), { textContent: text, ...properties });
}

// Shows the key of the current decision.
function showKey() {
  // The reader can see when it changes and when it does not.
  find("key").textContent = decision;
}

// Builds one input with a slider and a number field that always agree.
function field(name, rule) {
  // One frame per input.
  const box = element("div", "", { className: "field" });
  // Underscores are for programs, spaces are for people.
  const label = element("label", name.replaceAll("_", " "), { htmlFor: name });
  // Only the share of debt has decimals.
  const step = name === "debt_ratio" ? "0.01" : "1";
  // The number field is the one that is sent.
  const number = element("input", "", { type: "number", id: name, name, min: rule.minimum, max: rule.maximum, step });
  // The slider is for playing.
  const slider = element("input", "", { type: "range", min: rule.minimum, max: SLIDER_END[name] ?? rule.maximum, step });
  // Screen readers need a name for the slider too.
  slider.setAttribute("aria-label", label.textContent);
  // Both start at the same value.
  number.value = slider.value = START[name] ?? rule.minimum;
  // Moving the slider changes the number.
  slider.addEventListener("input", () => { number.value = slider.value; });
  // Typing a number moves the slider.
  number.addEventListener("input", () => { slider.value = number.value; });
  // Name and number share a line, the slider is below.
  box.append(label, number, slider);
  // The caller puts it on the page.
  return box;
}

// Sends one request and shows its answer.
async function send(method, path, body) {
  // The chosen client decides which key is sent.
  const client = document.querySelector("[name=client]:checked")?.value ?? "nobody";
  // An unknown client sends an empty key and gets a 401.
  const headers = { "x-api-key": keys.get(client) ?? "", "idempotency-key": decision };
  // A stopped server is the most likely failure here.
  try {
    // The same origin, so nothing leaves this computer.
    const answer = await fetch(path, { method, headers, body });
    // An erase has no body.
    const text = await answer.text();
    // Show it to the person.
    show(client, method, answer, text ? JSON.parse(text) : null);
  } catch { // fetch throws only when no answer arrived at all.
    // Tell the person what to do.
    find("headline").textContent = "No answer. Is the server still running?";
  }
}

// Puts one answer on the page.
function show(client, method, answer, body) {
  // The header tells a first answer from a repeated one.
  const repeated = answer.headers.get("idempotency-replayed") === "true";
  // The sentence that the person reads first.
  let headline = body?.detail ?? "Erased. A late retry cannot bring it back.";
  // Only an answer with a score moves the scale.
  if (body?.score !== undefined) {
    // Two decimals in the answer are whole per cents here.
    const percent = Math.round(body.score * 100);
    // Say it in words.
    headline = `${percent}% risk of paying late`;
    // Move the mark on the scale.
    find("needle").style.left = `${percent}%`;
    // Remember the id for Read and Erase.
    current = body.id;
  }
  // Large text at the top of the answer.
  find("headline").textContent = headline;
  // One line per reason, strongest first.
  find("reasons").replaceChildren(...(body?.reasons ?? []).map((item) => element("li", item.reason)));
  // The raw answer, for people who write clients.
  find("raw").textContent = body ? JSON.stringify(body, null, 2) : "";
  // A repeat is the interesting case, so it is named.
  const note = repeated ? "repeat, no new score" : method === "POST" && answer.ok ? "first answer" : answer.statusText;
  // The newest line is on top.
  find("log").prepend(element("li", `${client}: ${method} → ${answer.status} ${note}`));
}

// Builds the page from the contract of the API.
async function start() {
  // The contract lists every input with its limits.
  const contract = await (await fetch("/openapi.json")).json();
  // The path to the inputs inside the contract.
  const rules = contract.paths["/scores"].post.requestBody.content["application/json"].schema.properties.features.properties;
  // One field per input.
  find("fields").append(...Object.entries(rules).map(([name, rule]) => field(name, rule)));
  // One choice per client; the first is selected.
  [...keys.keys()].forEach((name, index) => {
    // The label makes the whole area clickable.
    const label = element("label", ` ${name}`);
    // The radio button comes before the name.
    label.prepend(element("input", "", { type: "radio", name: "client", value: name, checked: index === 0 }));
    // Show it on the page.
    find("clients").append(label);
  });
  // Without keys the console can only show the 401.
  if (![...keys.keys()].length) {
    // The terminal shows the address with the keys.
    find("clients").textContent = "Open the full address from the terminal: it carries the client keys.";
  }
  // Show the first key.
  showKey();
}

// Send creates a score, or repeats the last request.
find("form").addEventListener("submit", (event) => {
  // The browser would load a new page otherwise.
  event.preventDefault();
  // Number fields become numbers, not text.
  const features = Object.fromEntries([...find("fields").querySelectorAll("[name]")].map((input) => [input.name, input.valueAsNumber]));
  // The key goes with it as a header.
  send("POST", "/scores", JSON.stringify({ features }));
});
// A new decision needs a new key.
find("again").addEventListener("click", () => {
  // Random, so it will not repeat by accident.
  decision = crypto.randomUUID();
  // Let the person see the change.
  showKey();
});
// Reads the last score with the chosen client.
find("read").addEventListener("click", () => send("GET", `/scores/${current || decision}`));
// Erases the last score with the chosen client.
find("erase").addEventListener("click", () => send("DELETE", `/scores/${current || decision}`));
// Go: build the form.
start();
