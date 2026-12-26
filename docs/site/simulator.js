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
  // The page exists in two languages, and the script serves both.
  const language = document.documentElement.lang;
  // The English sentence and the Portuguese one stand side by side, so nobody updates only one.
  const say = (english, portuguese) => (language === "pt-BR" ? portuguese : english);
  // Separators follow the language: 1,732 or 1.732.
  const nice = (value, digits = 0) => value.toLocaleString(language, { minimumFractionDigits: digits });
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
    find("decimals-value").textContent = {
      // The setting of this API.
      2: say("2, as this API does", "2, como nesta API"),
      // The setting that leaked.
      6: say("6, as version 1 did", "6, como na versão 1"),
      // Every other value needs no comment.
    }[decimals] ?? decimals;
    // The share as a decimal number.
    find("debt-value").textContent = nice(debt, 2);
    // A plain count.
    find("late-value").textContent = late;
    // Exactly what a thief would see.
    find("stored").textContent = nice(result.stored, decimals);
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
      ? say(
        // Reads like an accusation, on purpose.
        `Only 1 income fits: ${nice(result.first)}. The score gave the person away.`,
        // The same sentence for Brazilian readers.
        `Só 1 renda serve: ${nice(result.first)}. O escore entregou a pessoa.`,
      )
      // Many candidates hide the person.
      : say(
        // The range matters as much as the count.
        `${nice(result.count)} incomes fit, from ${nice(result.first)} to ${nice(result.last)}.`,
        // The same sentence for Brazilian readers.
        `${nice(result.count)} rendas servem, de ${nice(result.first)} a ${nice(result.last)}.`,
      );
  };
  // Every slider starts a new attack.
  find("attack").addEventListener("input", update);
  // Show a first result without any click.
  update();
}
