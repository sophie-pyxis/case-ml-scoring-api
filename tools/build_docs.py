"""Draw every figure and write the interactive page, in English and in Portuguese.

What it does: reads docs/results.json, draws docs/img/, then writes docs/index.html and docs/pt/index.html.
Who calls it: a person, through `make docs`; a test calls `build` to see that nothing is stale.
What it returns: `build` returns a dictionary from path to text; `main` writes it for both languages.

    docs/results.json -> figures + numbers --+-> say() -> en-GB: docs/index.html,    docs/img/
    docs/site/ + model.json -> simulator ----+         -> pt-BR: docs/pt/index.html, docs/img/pt/
"""

# The results and the model are JSON files.
import json

# Sine and cosine place the marks on the dial.
import math

# Path accepts Windows and Unix paths.
from pathlib import Path

# The language of figures and page.
import words

# The drawing engine, which refuses crossings and covered text.
from figures import Figure, sequence

# The page template shared by all sections.
from page import Page, render

# Every path starts at the repository.
ROOT = Path(__file__).resolve().parents[1]
# The page links back to the code.
REPOSITORY = "https://github.com/sophie-pyxis/case-ml-scoring-api"
# Measured by training/demo.py; no number is typed by hand below.
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
# Quality of the model.
MODEL = RESULTS["model"]
# Result of the attack on the stored data.
PRIVACY = RESULTS["privacy"]
# How many incomes fit the score as it is stored now.
HIDDEN = f"{PRIVACY['incomes_that_fit_2_decimals']:,}"


# The opening scene: many copies of one letter, one dial, one seal.
def hero() -> Figure:
    """Draw three copies of a request that end as a single score."""
    # The finding of the whole repository.
    title = f"{RESULTS['sqlite']['requests_with_one_key']} requests with one key, one score"
    # The key says what the shapes stand for.
    how = "Copies of one letter fly to the dial. Only one seal comes out."
    # The description for people who do not see the scene.
    alt = "Three identical letters fly over a night landscape into a glowing dial; a single seal rests below it."
    # A wide and low scene fits the top of a README.
    figure = Figure("hero", title, "Scene", how, alt, height=330)
    # Gradients give depth: night sky, dial and glow.
    figure.raw(
        # The sky goes from violet to the page colour.
        '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#241542"/>'
        # The horizon is a deep green.
        '<stop offset=".7" stop-color="#0f2b2a"/><stop offset="1" stop-color="#0b0a09"/></linearGradient>'
        # The dial goes from safe to risky, from left to right.
        '<linearGradient id="risk" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6ee7b7"/>'
        # Yellow in the middle, rose at the end.
        '<stop offset=".5" stop-color="#facc15"/><stop offset="1" stop-color="#fb7185"/></linearGradient>'
        # The light around the dial fades out.
        '<radialGradient id="glow"><stop offset="0" stop-color="#6ee7b7" stop-opacity=".38"/>'
        # Nothing is left at the border.
        '<stop offset="1" stop-color="#6ee7b7" stop-opacity="0"/></radialGradient></defs>'
        # The sky covers the whole scene.
        '<rect x="12" width="736" height="330" rx="16" fill="url(#sky)"/>',
        # Everything else is drawn on top of it.
        behind=True,
    )
    # Thirty stars at fixed places, so the file is the same on every run.
    for index in range(30):
        # Large odd steps spread the stars without a visible pattern.
        x, y = 30 + index * 167 % 700, 14 + index * 61 % 150
        # Each star has its own moment.
        style = f"animation-delay:{index * 0.37 % 4:.2f}s"
        # Small dots; the light changes, the place does not.
        figure.raw(f'<circle class="twinkle" style="{style}" cx="{x}" cy="{y}" r="1.4" fill="#fff"/>', behind=True)
    # Two rows of hills give a horizon.
    figure.raw(
        # The far hills are lighter.
        '<path d="M12 262C120 206 210 250 320 228S560 196 748 246V300H12Z" fill="#12413b"/>'
        # The near hills are darker.
        '<path d="M12 292C160 246 300 300 430 276S650 262 748 286V314Q748 330 732 330H28Q12 330 12 314Z" '
        # The round corners at the bottom repeat those of the sky.
        'fill="#0c2b29"/>'
        # The glow lies on the hills.
        '<circle class="wave" cx="452" cy="180" r="190" fill="url(#glow)"/>'
    )
    # The dial is a half circle with a coloured rim.
    figure.raw(
        # The dark face.
        '<path d="M322 220A130 130 0 0 1 582 220Z" fill="#0e1417" stroke="#33444a" stroke-width="2"/>'
        # The rim shows the scale of risk.
        '<path d="M340 214A112 112 0 0 1 564 214" fill="none" stroke="url(#risk)" stroke-width="15"/>'
    )
    # Eleven marks from 0 to 100 per cent.
    for step in range(11):
        # The half circle goes from left to right.
        angle = math.pi * (1 - step / 10)
        # Direction of this mark.
        dx, dy = math.cos(angle), -math.sin(angle)
        # The marks sit inside the rim.
        line = f'x1="{452 + dx * 92:.1f}" y1="{214 + dy * 92:.1f}" x2="{452 + dx * 80:.1f}" y2="{214 + dy * 80:.1f}"'
        # Soft colour, because the needle is the subject.
        figure.raw(f'<line {line} stroke="#d3c8bf" stroke-width="2"/>')
    # The needle swings a little for ever, as a real dial does.
    figure.raw(
        # The group turns around the centre of the dial.
        '<g class="dot"><animateTransform attributeName="transform" type="rotate" dur="7s" '
        # It rests near 19 per cent and trembles around it.
        'values="-56 452 214;-48 452 214;-58 452 214;-56 452 214" repeatCount="indefinite"/>'
        # A thin triangle with its base at the centre.
        '<path d="M447 214L452 138L457 214Z" fill="#faf6f1"/></g>'
        # The hub hides the base of the needle.
        '<circle cx="452" cy="214" r="13" fill="#6ee7b7"/><circle cx="452" cy="214" r="5" fill="#0e1417"/>'
    )
    # Three copies of one letter come from the left.
    for index, (x, y) in enumerate([(56, 66), (112, 134), (64, 206)]):
        # The first copy is bright, the repeats are pale.
        light = 1 if index == 0 else 0.55
        # The path that leads this copy to the dial.
        path = f"M{x + 80} {y + 26}C{x + 170} {y - 10} 260 {150 + index * 12} 322 {186 + index * 8}"
        # The trail is dotted, like a flight on a map.
        figure.raw(f'<path d="{path}" fill="none" stroke="#8fd3ff" stroke-opacity=".5" stroke-dasharray="2 7"/>')
        # The engine's own dot keeps the motion switch working.
        figure.raw(figure._dot(path, "#8fd3ff", 3.4, index * 1.1))
        # Each letter floats at its own moment.
        figure.raw(f'<g class="float" style="animation-delay:-{index * 1.7}s" opacity="{light}">')
        # The letter is light paper with a violet border.
        figure.raw(f'<rect x="{x}" y="{y}" width="78" height="52" rx="7" fill="#efe9ff" stroke="#c084fc"/>')
        # The flap of the envelope.
        figure.raw(f'<path d="M{x + 3} {y + 4}l36 27l36-27" fill="none" stroke="#7c4fc4" stroke-width="3"/>')
        # The same key hangs on every copy: that is how they are recognised.
        figure.raw(f'<circle cx="{x + 39}" cy="{y + 32}" r="6" fill="#facc15"/></g>')
    # The way from the dial to the seal.
    path = "M582 206C626 200 652 184 668 158"
    # A solid trail, because only one thing travels here.
    figure.raw(f'<path d="{path}" fill="none" stroke="#6ee7b7" stroke-width="2.4"/>{figure._dot(path, "#6ee7b7", 2.6)}')
    # Twenty teeth make the border of the seal.
    teeth = [(668 + math.cos(i * math.pi / 10) * 46, 108 + math.sin(i * math.pi / 10) * 46) for i in range(20)]
    # The seal floats alone.
    figure.raw('<g class="float">')
    # Small circles on the border look like wax.
    figure.raw("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#34b98a"/>' for x, y in teeth))
    # The face of the seal with a tick: accepted once.
    figure.raw(
        # Two rings, light inside dark.
        '<circle cx="668" cy="108" r="46" fill="#34b98a"/><circle cx="668" cy="108" r="35" fill="#0f3d30"/>'
        # The tick is thick enough to read on a phone.
        '<path d="M652 109l12 13l22-28" fill="none" stroke="#d1fae5" stroke-width="7" stroke-linecap="round" '
        # Round corners fit the wax.
        'stroke-linejoin="round"/></g>'
    )
    # The scene is complete.
    return figure


# The first question of an architect: what are the parts, and which one matters?
def parts() -> Figure:
    """Draw the containers of the laptop version and their cloud twins."""
    # The finding, written as a sentence.
    title = "One core of rules serves the laptop and the cloud"
    # How to read it.
    how = "Boxes are parts, arrows are calls. Left runs here; right is the optional AWS version, never applied."
    # The full description.
    alt = "A client calls FastAPI on the laptop or Lambda on AWS. Both call the same rules, which use a store port."
    # Room for four levels.
    figure = Figure("parts", title, "Containers (C4)", how, alt, height=520)
    # What `make up` starts.
    figure.frame(14, 100, 356, 408, "Your computer", "external")
    # What a team could run later.
    figure.frame(390, 100, 356, 408, "AWS, optional", "external")
    # The person or program that needs a score.
    figure.box("client", 270, 6, 220, 60, "person", "Client", "browser, curl or a system", "person")
    # The entrance on the laptop.
    figure.box("fastapi", 60, 146, 200, 66, "app", "FastAPI", "checks the client key", "window")
    # The entrance in the cloud.
    figure.box("lambda", 500, 146, 200, 66, "app", "API Gateway, Lambda", "IAM checks the caller", "cloud")
    # The shared rules lie across both frames.
    figure.box("core", 180, 278, 400, 78, "core", "HTTP rules and service", "no framework, no database", "layers", True)
    # The store on the laptop.
    figure.box("sqlite", 60, 424, 200, 66, "data", "SQLite file", "signing key in a file", "database")
    # The store in the cloud.
    figure.box("dynamo", 500, 424, 200, 66, "data", "DynamoDB", "signing key inside KMS", "database")
    # The normal way on a laptop.
    figure.arrow("client", "fastapi", "X-API-Key", out_at=0.2, via=84, label_shift=-20)
    # The optional way.
    figure.arrow("client", "lambda", "signed call", out_at=0.8, via=84, label_shift=20)
    # Both entrances use the same function.
    figure.arrow("fastapi", "core", "respond()", in_at=0.18, via=246, side="below", label_shift=-22)
    # The same function again.
    figure.arrow("lambda", "core", "respond()", in_at=0.82, via=246, side="below", label_shift=22)
    # The rules know a port, not a database.
    figure.arrow("core", "sqlite", "ScoreStore", out_at=0.18, via=390, label_shift=-22)
    # The same port.
    figure.arrow("core", "dynamo", "ScoreStore", out_at=0.82, via=390, label_shift=22)
    # Ready to be checked.
    return figure


# The story that gives the project its name.
def retry() -> Figure:
    """Draw a lost answer and the retry that follows."""
    # The finding with its number.
    title = "The answer was lost, the client asked again, and still there is 1 score"
    # How to read it.
    how = "Time runs down. Solid arrows are calls, dashed arrows are answers, red is a failure."
    # The full description.
    alt = "The first answer gets lost. The retry has the same key; the store returns the first record, marked replayed."
    # Room for nine messages.
    figure = Figure("retry", title, "Sequence", how, alt, height=500)
    # Name, title and colour of each one who takes part.
    parts = "client Client person, api API app, core Service core, db Store data"
    # Three words per actor become one entry.
    actors = [(name, label, kind) for name, label, kind in (part.split() for part in parts.split(", "))]
    # What they say, in order.
    messages = [
        # The first request.
        ("client", "api", "POST + key A", "call"),
        # The rules check inputs and compute the id.
        ("api", "core", "create", "call"),
        # Check and write are one step.
        ("core", "db", "insert if free", "call"),
        # The work is done and stored.
        ("db", "core", "stored", "reply"),
        # The client never hears about it.
        ("api", "client", "201 is lost", "fail"),
        # So it repeats the request.
        ("client", "api", "POST + key A", "call"),
        # The key leads to the same id.
        ("api", "core", "create", "call"),
        # The record is already there.
        ("db", "core", "first record", "reply"),
        # The same body, with a header that says so.
        ("api", "client", "201, replayed", "reply"),
    ]
    # The shared function places everything.
    sequence(figure, actors, messages)
    # Ready to be checked.
    return figure


# The life of one record, with the state that version 1 did not have.
def life() -> Figure:
    """Draw the states of a score."""
    # The finding with its number.
    title = "An erased score stays blocked until day 90, so a late retry cannot revive it"
    # How to read it.
    how = "Boxes are states, arrows are events. The code on an arrow is the HTTP answer."
    # The full description.
    alt = "Free becomes stored by a create. Stored becomes blocked by an erase. Both end after 90 days as free."
    # Room for three levels.
    figure = Figure("life", title, "State", how, alt, height=390)
    # No record, or one whose time is over.
    figure.box("free", 40, 150, 190, 76, "external", "Free", "no record, or expired", "clock")
    # The normal state.
    figure.box("stored", 500, 30, 220, 76, "core", "Stored", "score, reasons, dates", "tick", True)
    # The empty record that remembers the erase.
    figure.box("blocked", 500, 290, 220, 76, "risk", "Erased", "only ids and dates are left", "shield")
    # Creation is the only way in.
    figure.arrow("free", "stored", "create: 201", "top", "left", out_at=0.3)
    # Time ends a normal record.
    figure.arrow("stored", "free", "90 days: 404", "left", "right", out_at=0.8, in_at=0.3, via=300, side="below")
    # The person asks to be forgotten.
    figure.arrow("stored", "blocked", "erase: 204")
    # Time ends the empty record as well.
    figure.arrow("blocked", "free", "90 days", "left", "bottom")
    # A retry in this state gets a clear answer.
    figure.text(500, 252, "a retry gets 410", 14, "#f87171")
    # Ready to be checked.
    return figure


# What a thief would find.
def privacy() -> Figure:
    """Draw which data stays outside the store."""
    # The finding, written as a sentence.
    title = "The four inputs never reach the store"
    # How to read it.
    how = "Follow one request down. The left path ends in the answer, the right path ends in the store."
    # The full description.
    alt = "Inputs feed the model and a signature. The store holds the rounded score, reason names and the signature."
    # Room for four levels.
    figure = Figure("privacy", title, "Data flow", how, alt, height=440)
    # Personal data exists only in memory.
    figure.box("inputs", 250, 6, 260, 66, "person", "Inputs in memory", "income, debt, history, delays", "person")
    # Left: the model.
    figure.box("model", 60, 136, 260, 76, "core", "Model", "logistic regression from JSON", "graph")
    # Right: the signature.
    figure.box("mac", 440, 136, 260, 76, "control", "Signature (HMAC)", "a hash that needs a secret key", "key")
    # Less detail is the protection of the score.
    figure.box("round", 60, 270, 260, 66, "control", "Round to 2 decimals", "many people share one score", "shield")
    # The only things that are kept.
    figure.box("store", 440, 366, 260, 66, "data", "Store, 90 days", "score, reason names, signature", "database", True)
    # What the client sees.
    figure.box("answer", 60, 366, 260, 66, "app", "Answer", "score and reasons in words", "window")
    # Four numbers go to the model.
    figure.arrow("inputs", "model", "values", out_at=0.25, via=104, side="below", label_shift=-10)
    # The same numbers are signed, to recognise a retry.
    figure.arrow("inputs", "mac", "values", out_at=0.75, via=104, side="below", label_shift=10)
    # The exact score is a leak.
    figure.arrow("model", "round", "exact score")
    # The client gets the rounded one.
    figure.arrow("round", "answer")
    # The same rounded value is stored.
    figure.arrow("round", "store", "rounded score", "right", "top", in_at=0.25)
    # The signature says nothing without the key.
    figure.arrow("mac", "store", "32 bytes", in_at=0.6, out_at=0.6)
    # Ready to be checked.
    return figure


# The measured attack behind the rounding.
def leak() -> Figure:
    """Draw how many incomes fit the stored score."""
    # The finding with its number.
    title = f"With 6 decimals the score names 1 income; with 2 decimals {HIDDEN} incomes fit"
    # How to read it.
    how = "Longer is safer. An attacker with the public model tries every whole income up to 60,000."
    # The full description.
    alt = f"Bars: six decimals leave 1 income, three leave 174, two leave {HIDDEN}."
    # Three bars and one sentence.
    figure = Figure("leak", title, "Measured result", how, alt, height=170)
    # One bar per number of decimals.
    rows = [
        # Label, value, shown text and colour of each bar.
        (f"{decimals} decimals", PRIVACY[f"incomes_that_fit_{decimals}_decimals"], kind)
        # Version 1 stored six; two are stored now.
        for decimals, kind in ((6, "risk"), (3, "source"), (2, "core"))
    ]
    # The engine scales the bars to the largest value.
    figure.bars(20, 14, 720, [(label, value, f"{value:,}", kind) for label, value, kind in rows], label_width=130)
    # The price of the protection.
    price = f"The price: AUC falls from {MODEL['auc_exact']:.4f} to {MODEL['auc_served']:.4f}."
    # Under the bars, because it is the second thought.
    figure.text(20, 146, price, 14.5, "#d3c8bf")
    # Ready to be checked.
    return figure


# What changed since version 1.
def defects() -> Figure:
    """Draw the behaviour of version 1 beside the behaviour now."""
    # What was tried, what version 1 did, what happens now.
    rows = [
        # Keys were global.
        ("Two clients, same key", "shared one score", "two scores"),
        # The dead record blocked the key.
        ("Retry after 90 days", "201, then 404", "a new score"),
        # There was no owner.
        ("Read a foreign score", "200", "404"),
        # Anybody could erase.
        ("Erase a foreign score", "deleted it", "changes nothing"),
        # The delete left no trace.
        ("Late retry after erase", "stored it again", "410"),
        # The hash had no key.
        ("Guess income from hash", f"{PRIVACY['tries_to_break_plain_hash']:,} tries", "needs the secret key"),
        # The error was not expected.
        ("Broken base64 body", "500", "400"),
        # The last one won in silence.
        ("Same name twice in JSON", "accepted", "400"),
        # Python refuses such numbers with an error.
        ("Number with 5,000 digits", "500", "400"),
    ]
    # The finding with its number.
    title = f"{len(rows)} faults of version 1, each with a test that failed first"
    # How to read it.
    how = "One attempt per row. Red is version 1, green is the behaviour now."
    # The full description repeats the table, because it is text.
    alt = "; ".join(f"{attempt}: before {old}, now {new}" for attempt, old, new in rows)
    # One line of 40 units per row.
    figure = Figure("defects", title, "Before and after", how, alt, height=44 + 40 * len(rows))
    # Column titles, in the colours of the columns.
    for x, name, colour in ((20, "What we tried", "#d3c8bf"), (300, "Version 1", "#f87171"), (530, "Now", "#6ee7b7")):
        # Small and bold, above the first row.
        figure.text(x, 22, name, 14, colour, bold=True)
    # One row per fault.
    for index, (attempt, old, new) in enumerate(rows):
        # Baseline of this row.
        y = 60 + 40 * index
        # A plate per row guides the eye from left to right.
        plate = f'<rect x="12" y="{y - 24}" width="736" height="35" rx="9" fill="#1a1714"/>'
        # Behind the words.
        figure.raw(plate, behind=True)
        # A dot runs along the row from old to new.
        figure.raw(figure._dot(f"M446 {y - 5}L516 {y - 5}", "#8fd3ff", 5, index * 0.5), behind=True)
        # What we tried, in plain words.
        figure.text(24, y, attempt, 14.5)
        # What it did before.
        figure.text(300, y, old, 14.5, "#fca5a5")
        # What it does now.
        figure.text(530, y, new, 14.5, "#6ee7b7")
    # Ready to be checked.
    return figure


# When this design stops being right.
def choose() -> Figure:
    """Draw the decision about the format of the model."""
    # The finding, written as a sentence.
    title = "JSON is enough while the model is a weighted sum"
    # How to read it.
    how = "Answer the questions from top to bottom. The green box is the choice of this repository."
    # The full description.
    alt = "Weighted sum: JSON. Trees or networks: ONNX. Heavy traffic or graphics cards: a model server."
    # Room for two questions and three answers.
    figure = Figure("choose", title, "Decision", how, alt, height=330)
    # The first question.
    figure.box("linear", 40, 20, 290, 70, "source", "Is the model a weighted sum?", "for example logistic regression")
    # The second question.
    figure.box("large", 40, 140, 290, 70, "source", "Does it fit in the function?", "size, memory and answer time")
    # The answer of this repository.
    figure.box("json", 480, 20, 250, 70, "core", "JSON and plain Python", "readable in a code review", "file", True)
    # For trees and small networks.
    figure.box("onnx", 480, 140, 250, 70, "data", "ONNX file and runtime", "one more library to patch", "graph")
    # For everything larger.
    figure.box("server", 60, 254, 250, 70, "external", "Model server", "always on, so it always costs", "cloud")
    # The simple case ends here.
    figure.arrow("linear", "json", "yes", "right", "left")
    # Otherwise ask the next question.
    figure.arrow("linear", "large", "no")
    # Medium models still fit.
    figure.arrow("large", "onnx", "yes", "right", "left")
    # Large models need more room.
    figure.arrow("large", "server", "no")
    # Ready to be checked.
    return figure


# The one table of the system.
def record() -> Figure:
    """Draw the stored record and what each field is for."""
    # Field and purpose, as in service.py.
    rows = [
        # The owner is part of the key.
        ("client", "who asked; part of the key, so nobody reads a foreign score"),
        # Cannot be guessed and is not random.
        ("id", "a signature of client and idempotency key"),
        # Shown to the client.
        ("created_at", "seconds since 1970"),
        # Checked by the code on every read.
        ("expires_at", "90 days later; the code checks it on every read"),
        # Tells a retry from a reused key.
        ("fingerprint", "signature of the inputs; empty after an erase"),
        # Rounded on purpose.
        ("score", "2 decimals; empty after an erase"),
        # Which weights gave the score.
        ("model_version", "which weights gave the score"),
        # Names only, never values.
        ("reasons", "names of the inputs that raised the risk"),
    ]
    # The finding with its number.
    title = f"The store has {len(rows)} fields, and none holds an input"
    # How to read it.
    how = "Left is the field, right is its purpose. The same record lives in SQLite and in DynamoDB."
    # The full description repeats the table, because it is text.
    alt = "; ".join(f"{name}: {purpose}" for name, purpose in rows)
    # The table needs 44 units plus 24 per row.
    figure = Figure("record", title, "Data model", how, alt, height=246)
    # One entity across the figure.
    figure.table("record", 20, 4, 720, "data", "score record", rows)
    # Ready to be checked.
    return figure


# Reading order of the figures, with the sentence below each one.
CAPTIONS = {
    # The whole first.
    "parts": "The rules never import a web framework or a database, so both sides run the same tested code.",
    # The promise of the project.
    "retry": "Networks fail after the work is done. The key turns the second request into a question about the first.",
    # The exception to the promise.
    "life": "Version 1 deleted the row, so a delayed retry stored the person again.",
    # Where personal data goes.
    "privacy": "What is not kept cannot leak. What is kept says little about one person.",
    # The evidence for the rounding.
    "leak": "The model file is public in this repository, so the exact score is as sensitive as the inputs.",
    # The table behind it.
    "record": "An erase empties score, reasons and fingerprint; ids and dates stay until day 90.",
    # The limits of the design.
    "choose": "The design is right for this model and wrong for many others. The figure says where it ends.",
    # What changed since version 1.
    "defects": "Each row is a named test in tests/test_service.py or tests/test_http.py.",
}


# The page is data; its look is in page.py.
def content() -> Page:
    """Collect everything that the page shows."""
    # The headline numbers, each with its source.
    numbers = [
        # The main promise.
        (f"{RESULTS['sqlite']['scores_created']} of 32", "scores created by 32 requests with one key", "make demo"),
        # The privacy promise.
        (HIDDEN, "incomes fit one stored score; version 1 left exactly 1", "make demo"),
        # The model, beside its ceiling.
        (f"{MODEL['auc_served']:.4f}", f"AUC as served; the ceiling here is {MODEL['auc_best_possible']}", "make demo"),
        # The cost to the reader.
        ("0", "accounts, cards or secrets needed to run it", "make up"),
    ]
    # Files in the order in which a newcomer should read them.
    names = ("service", "model", "http_rules", "store_sqlite", "store_dynamo", "local_keys", "local_app", "aws_lambda")
    # The model table, with the rivals that give it meaning.
    model = [
        # What a client gets.
        ["As served, 2 decimals", f"{MODEL['auc_served']:.4f}", f"{MODEL['brier_served']:.4f}"],
        # Knowing the hidden formula gives this order.
        ["True probabilities", f"{MODEL['auc_best_possible']:.4f}", "not measured"],
        # The simplest rival.
        ["Always the average", "0.5000", f"{MODEL['brier_always_average']:.4f}"],
    ]
    # The same story on both databases.
    names_of_checks = {
        # Counted in the demo.
        "requests_with_one_key": "Requests with one key, 8 at a time",
        # The promise of the project.
        "scores_created": "Scores created",
        # Exactly one may be first.
        "first_answers": "Answers marked as first",
        # Zero is the good value.
        "clients_mixed_up": "Clients mixed up",
        # One means yes.
        "readable_after_90_days": "Retry after 90 days gives a readable score (1 = yes)",
        # One means yes.
        "blocked_after_erase": "Retry after an erase is blocked (1 = yes)",
    }
    # One row per check, one column per store.
    stores = [[t, str(RESULTS["sqlite"][k]), str(RESULTS["dynamodb"][k])] for k, t in names_of_checks.items()]
    # What a reader must know before trusting this.
    limits = [
        # The largest limit.
        "The customers are invented. The numbers show that the pipeline works, not that the model is good.",
        # An open duty.
        "There is no fairness study. A real credit model needs one, and a person who can review a refusal.",
        # What the emulator cannot prove.
        "DynamoDB and KMS were tested with the moto emulator. It does not check permissions, limits, speed or cost.",
        # The cloud code.
        "The OpenTofu code was validated and never applied to a real account.",
        # The rest of the leak.
        "Two decimals make an attack weaker, not impossible: many different questions about one person still add up.",
        # Backups outlive the erase.
        "In the cloud version an erased score stays in the backup for up to seven days.",
    ]
    # One entry per record: number, choice and reason.
    decisions = [
        # Why there is no pickle and no large library.
        ("0001", "Ship the model as JSON.", "It cannot run code and a person can review it."),
        # Why the contract is strict.
        ("0002", "Inputs have names and limits.", "A list in the wrong order would score in silence."),
        # Why there is a key at all.
        ("0003", "A retry returns the first score.", "Networks fail after the work is done."),
        # Why the store is so small.
        ("0004", "Store the score, not the person.", "What is not kept cannot leak."),
        # Why the code has this shape.
        ("0005", "Keep the rules apart from the adapters.", "The laptop and the cloud run the same code."),
        # The repair of record 0003.
        ("0006", "A key belongs to one client.", "Two clients may choose the same key."),
        # The repair of record 0004.
        ("0007", "Round the score and sign the inputs.", "Both gave the income away in version 1."),
        # Why the answer is more than a number.
        ("0008", "Answer with reasons.", "A person must be able to contest a refusal."),
    ]
    # The file name of a record is longer than its number.
    files = {path.name[:4]: path.name for path in (ROOT / "docs" / "adr").glob("*.md")}
    # The folder of the decision records on GitHub.
    folder = f"{REPOSITORY}/blob/main/docs/adr"
    # Everything together, in the order of the page.
    return Page(
        # Name of the project.
        title="A credit score that is safe to ask twice",
        # Problem and answer.
        lead="A payment form times out and the client asks again. Is that a second decision about a person? "
        # The promise in one sentence.
        "This small API answers no, keeps little personal data, and runs on your computer with one command.",
        # Link at the top.
        repo=REPOSITORY,
        # The opening scene.
        hero="hero",
        # Cards of the summary.
        numbers=numbers,
        # Figures in reading order.
        figures=list(CAPTIONS.items()),
        # Source files with explanations.
        code=[f"src/scoring_api/{name}.py" for name in names],
        # Two tables: the model, then the retries.
        results=[
            # Quality of the model on 5,000 customers that it had not seen.
            (f"{MODEL['customers_checked']:,} invented customers kept for checking", ["Model", "AUC", "Brier"], model),
            # Equal columns are the point.
            ("The same difficult story on two databases", ["Check", "SQLite", "DynamoDB (emulated)"], stores),
        ],
        # Shown before the end, not hidden.
        limits=limits,
        # Full links to the records.
        decisions=[(number, choice, why, f"{folder}/{files[number]}") for number, choice, why in decisions],
        # The question that the simulator answers.
        simulator_title="Try to find the income",
    )


# Pure: returns texts and writes nothing, so a test can compare.
def build() -> dict[Path, str]:
    """Return the text of every figure and page in the current language."""
    # Hero first, then the reading order.
    draws = (hero, parts, retry, life, privacy, leak, record, choose, defects)
    # Drawing also checks: a crossing stops the build, in both languages.
    files = {words.figures_folder() / f"{figure.name}.svg": figure.svg() for figure in (draw() for draw in draws)}
    # The page includes the figures from the disk, so they are written first.
    for file, text in files.items():
        # The folder of the second language may be new.
        file.parent.mkdir(parents=True, exist_ok=True)
        # The same line ends on every system.
        file.write_text(text, encoding="utf-8", newline="\n")
    # The simulator uses the weights that the API serves.
    model = json.loads((ROOT / "src" / "scoring_api" / "model.json").read_text(encoding="utf-8"))
    # The mark is in simulator.html; compact JSON keeps the page small.
    page = render(content()).replace("MODEL_JSON", json.dumps(model, separators=(",", ":")))
    # The page belongs to the same set of files.
    return files | {words.page_file(): page}


# Writes the files; the result is committed, so GitHub can show it.
def main() -> None:
    """Write figures and page in both languages, and list what has no translation."""
    # English first, because it is the default.
    for code in words.LANGUAGES:
        # Everything inside the block uses this language.
        with words.language(code):
            # Figures were written already; the page is new here.
            for file, text in build().items():
                # The folder of the Portuguese page may be new.
                file.parent.mkdir(parents=True, exist_ok=True)
                # The same line ends on every system.
                file.write_text(text, encoding="utf-8", newline="\n")
    # An empty dictionary means that both languages are complete.
    print(json.dumps(dict.fromkeys(words.missing, ""), indent=2, ensure_ascii=False))


# Runs only as a script, never on import.
if __name__ == "__main__":
    # Hand over to the function above.
    main()
