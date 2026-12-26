"""Prove that the documentation says what the code does.

What it does: measures again, draws again, and compares with the committed files.
Who calls it: pytest, on every push.
What it returns: nothing; a failed assertion means that `make demo` or `make docs` was forgotten.

    demo.results() == docs/results.json == README table
    build_docs     == docs/img/*.svg and docs/index.html -> simulator.js == Python
"""

# The results are plain JSON.
import json

# Patterns find links and table rows.
import re

# which() tells whether Node is installed.
import shutil

# Node runs as a separate program.
import subprocess

# Path accepts Windows and Unix paths.
from pathlib import Path

# pytest skips one test when Node is missing.
import pytest

# The builder of figures and page.
import build_docs

# The script that measures.
import demo

# The languages of the page.
import words

# Every path starts at the repository.
ROOT = Path(__file__).resolve().parents[1]
# The measured numbers.
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
# The main document.
README = (ROOT / "README.md").read_text(encoding="utf-8")


# A number that nobody can repeat is only a claim.
def test_the_results_can_be_measured_again() -> None:
    """A new run gives the committed numbers."""
    # The whole demo takes about a second.
    assert demo.results() == RESULTS


# Both databases must tell the same story.
def test_both_databases_behave_the_same() -> None:
    """The difficult story ends equally on SQLite and on DynamoDB."""
    # Equal counts for every check.
    assert RESULTS["sqlite"] == RESULTS["dynamodb"]


# The README is read more often than the results file.
def test_the_readme_shows_the_measured_numbers() -> None:
    """Every value of the results table comes from docs/results.json."""
    # Rows such as "| AUC as served | 0.7215 |".
    shown = re.findall(r"^\| [^|]+ \| ([\d.]+) \|$", README, flags=re.MULTILINE)
    # The same values, in the order of the table.
    model, privacy = RESULTS["model"], RESULTS["privacy"]
    # The promise and the two results of the attack.
    counts = [RESULTS["sqlite"]["scores_created"]]
    # Version 1 kept six decimals, now there are two.
    counts += [privacy["incomes_that_fit_6_decimals"], privacy["incomes_that_fit_2_decimals"]]
    # The names of the model measures.
    names = ("auc_served", "auc_exact", "auc_best_possible", "brier_served", "brier_always_average")
    # Text, because 0.7220 and 0.722 differ for a reader.
    assert shown == [str(count) for count in counts] + [f"{model[name]:.4f}" for name in names]


# A translation that lags behind teaches the old version.
def test_every_document_exists_in_both_languages() -> None:
    """Same files, same number of headings, same numbers in the results table."""
    # English file to Portuguese file.
    pairs = {ROOT / "README.md": ROOT / "README.pt-BR.md"}
    # The folders have the same shape.
    pairs |= {file: ROOT / "docs" / "pt-BR" / file.relative_to(ROOT / "docs") for file in (ROOT / "docs").glob("*.md")}
    # Decision records keep their file names, so links stay stable.
    pairs |= {file: ROOT / "docs" / "pt-BR" / "adr" / file.name for file in (ROOT / "docs" / "adr").glob("*.md")}
    # Headings, table rows and list items show whether a part is missing.
    skeleton = re.compile(r"^(#+ |\| |- |\d+\. )", re.MULTILINE)
    # Compare the skeletons, because the words differ.
    for english, portuguese in pairs.items():
        # The kinds of lines in their order.
        first, second = (skeleton.findall(file.read_text("utf-8")) for file in (english, portuguese))
        # The name helps to find the document that lags behind.
        assert first == second, english.name
    # Numbers of the results table, with the Brazilian decimal comma.
    shown = re.findall(r"^\| [^|]+ \| ([\d,]+) \|$", (ROOT / "README.pt-BR.md").read_text("utf-8"), re.MULTILINE)
    # The English table is checked against the results file above.
    expected = re.findall(r"^\| [^|]+ \| ([\d.]+) \|$", README, re.MULTILINE)
    # Equal after changing the separator.
    assert [value.replace(",", ".") for value in shown] == expected


# A figure from last month may show a rule that no longer exists.
@pytest.mark.parametrize("code", words.LANGUAGES)
def test_figures_and_page_are_up_to_date(code: str) -> None:
    """Drawing again gives the committed files, and every text has a translation."""
    # The committed files, read before the build writes the figures again.
    folder = ROOT / "docs"
    # Figures and pages of both languages.
    before = {file: file.read_text(encoding="utf-8") for file in [*folder.rglob("*.svg"), *folder.rglob("*.html")]}
    # Everything inside the block uses this language.
    with words.language(code):
        # Every figure and the page, compared as text.
        for file, text in build_docs.build().items():
            # The name helps to find the stale one.
            assert before[file] == text, file.name
    # A half-translated page would confuse more than an English one.
    assert words.missing == []


# A page that needs a server elsewhere stops working when that server does.
def test_the_page_loads_nothing_from_outside() -> None:
    """Links may leave the page; scripts, styles, pictures and fonts may not."""
    # Page, console and figures.
    files = [ROOT / "docs" / "index.html", ROOT / "docs" / "pt" / "index.html"]
    # The console of the API is a page too.
    files.append(ROOT / "src" / "scoring_api" / "web" / "index.html")
    # Figures are files of their own on GitHub.
    files += (ROOT / "docs" / "img").rglob("*.svg")
    # Ways in which a browser loads something.
    loading = re.compile(r"""(?:\ssrc=["']|<link[^>]*href=["']|url\(|@import\s+["'])https?:""")
    # One pattern for all of them.
    assert not [file.name for file in files if loading.search(file.read_text(encoding="utf-8"))]


# A broken link in a study guide ends the study.
def test_links_between_documents_work() -> None:
    """Every relative link leads to a file."""
    # README, documents and decision records.
    for document in [ROOT / "README.md", *(ROOT / "docs").rglob("*.md")]:
        # The part in round brackets, without an anchor.
        for target in re.findall(r"\]\(([^)#]+)\)", document.read_text(encoding="utf-8")):
            # Addresses on the web are not checked here, because tests run without a network.
            if not target.startswith("http"):
                # The link starts at the folder of the document.
                assert (document.parent / target).exists(), f"{document.name}: {target}"


# The simulator repeats the formula in another language, so it needs a proof.
@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed; it is needed only for this test")
def test_the_simulator_counts_like_python() -> None:
    """The page and the demo find the same number of incomes."""
    # The person of the demo, with the public weights.
    model = json.loads((ROOT / "src" / "scoring_api" / "model.json").read_text(encoding="utf-8"))
    # Run the attack with 6, 3 and 2 decimals and print the three counts.
    call = f"console.log([6,3,2].map((d) => attack({json.dumps(model)}, {json.dumps(demo.CUSTOMER)}, d).count).join())"
    # The file of the page itself, not a copy.
    source = (ROOT / "docs" / "site" / "simulator.js").read_text(encoding="utf-8")
    # Text goes in through the standard input, so no quoting is needed.
    ran = subprocess.run(["node", "-"], input=f"{source}\n{call}", capture_output=True, encoding="utf-8", check=True)
    # The counts from Python.
    expected = [RESULTS["privacy"][f"incomes_that_fit_{decimals}_decimals"] for decimals in (6, 3, 2)]
    # Equal numbers, in the same order.
    assert ran.stdout.strip() == ",".join(map(str, expected))
