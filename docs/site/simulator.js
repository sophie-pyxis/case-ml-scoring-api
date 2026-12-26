// The simulator: count the incomes that fit a stored score.
//
// What it does: scores every whole income up to 60,000 and keeps those that round to the stored value.
// Who calls it: the page, after each move of a slider; tests/test_docs.py runs `attack` with Node.
// What it returns: `attack` gives the count and the smallest and largest fitting income.
//
//   sliders -> attack(model, person, decimals) -> count -> bar and sentence

// The same limit as in training/demo.py, so the numbers can be compared.
const LARGEST_INCOME = 60000;

// The formula of model.py: a weighted sum, turned into a probability.
function riskScore(model, person) {
  // Start with the part that does not depend on the person.
  let sum = model.intercept;
  // Each input is measured in distances from the average customer.
  for (const f of model.features) sum += f.weight * ((person[f.name] - f.mean) / f.scale);
  // The logistic function gives a value between 0 and 1.
  return 1 / (1 + Math.exp(-sum));
}

// Tries every income, as an attacker with a laptop would.
function attack(model, person, decimals) {
  // Rounding works on whole numbers, so shift the decimals first.
  const shift = 10 ** decimals;
  // What the store holds for the real person.
  const stored = Math.round(riskScore(model, person) * shift);
  // No income fits until one is found.
  const found = { stored: stored / shift, count: 0, first: null, last: null };
  // Sixty thousand tries take a few milliseconds.
  for (let income = 0; income <= LARGEST_INCOME; income += 1) {
    // Only the income is unknown.
    if (Math.round(riskScore(model, { ...person, income_monthly: income }) * shift) !== stored) continue;
    // One more candidate.
    found.count += 1;
    // The first one is the lower end of the range.
    found.first ??= income;
    // The last one is the upper end.
    found.last = income;
  }
  // The caller draws it.
  return found;
}

// Node has no page, so the rest runs only in a browser.
if (typeof document !== "undefined") {
  // A short name for the lookup that is used everywhere.
  const find = (id) => document.getElementById(id);
  // The weights were put into the page by the build.
  const model = JSON.parse(find("model").textContent);
  // Thousands separators make large numbers readable.
  const nice = (value) => value.toLocaleString("en-GB");
  // Runs the attack with the current sliders and shows the result.
  const update = () => {
    // Sliders give text, the formula needs numbers.
    const [income, decimals, debt, late] = ["income", "decimals", "debt", "late"].map((id) => Number(find(id).value));
    // The history stays at two years, to keep the panel small.
    const person = { income_monthly: income, debt_ratio: debt, months_as_customer: 24, late_payments_12m: late };
    // Every whole income is tried.
    const result = attack(model, person, decimals);
    // Show the value beside each slider.
    find("income-value").textContent = nice(income);
    // Two decimals are the setting of the API, so the label says it.
    find("decimals-value").textContent = decimals === 2 ? "2, as this API does" : decimals === 6 ? "6, as version 1 did" : decimals;
    // The share as a decimal number.
    find("debt-value").textContent = debt.toFixed(2);
    // A plain count.
    find("late-value").textContent = late;
    // Exactly what a thief would see.
    find("stored").textContent = result.stored.toFixed(decimals);
    // 400 units of the drawing stand for the whole range.
    const place = (value) => (value / LARGEST_INCOME) * 400;
    // The range starts at the first candidate.
    find("range").setAttribute("x", place(result.first));
    // At least three units, or a single candidate would be invisible.
    find("range").setAttribute("width", Math.max(3, place(result.last - result.first)));
    // The yellow mark shows the truth.
    find("real").setAttribute("transform", `translate(${place(income)} 0)`);
    // The sentence that matters.
    find("verdict").textContent = result.count === 1
      // One candidate is the same as knowing it.
      ? `Only 1 income fits: ${nice(result.first)}. The score gave the person away.`
      // Many candidates hide the person.
      : `${nice(result.count)} incomes fit, from ${nice(result.first)} to ${nice(result.last)}.`;
  };
  // Every slider starts a new attack.
  find("attack").addEventListener("input", update);
  // Show a first result without any click.
  update();
}
