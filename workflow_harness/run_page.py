"""What the checks say on GitHub: at the files of a pull request, and on the one page of a run. Elsewhere it does nothing. Needs only Python.

GitHub shows what the jobs write in the order in which they end. So they don't write themselves: each hands its text over (hand_over), and the last job puts them below each other, with the answers to
the questions that everybody asks first at the top:  python3 workflow_harness/run_page.py  with toJSON(needs) in the environment as NEEDS."""
import json
import os
import re
import secrets
import sys

# job, question, and what is said when nothing of it changed. The answer itself comes from the job
QUESTIONS = (("rule", "Does it keep the rule?", "Nothing of the engine or a library changed."), ("speed", "Is anything slower?", "Nothing that takes time changed."),
             ("old", "Does everything old still come out as it did?", "Nothing that is made or tested changed."))


def clean(text):
    """A file or a test may have any name, and the page shows it as text"""
    return re.sub(r"[^\w ./:,;()*+=%?!'\">-]", "_", text)


def escaped(text, more=""):
    return "".join(f"%{ord(sign):02X}" if sign in "%\r\n" + more else sign for sign in text)


def point_out(kind, text, file="", title=""):
    """kind: error or warning. In a pull request it stands at that file"""
    if os.environ.get("GITHUB_ACTIONS"):
        where = ",".join(f"{name}={escaped(value, ':,')}" for name, value in (("file", file), ("title", title)) if value)
        print(f"::{kind} {where}::{escaped(text)}", flush=True)


def hand_over(**texts):
    """To the last job: as the outputs of this step"""
    if place := os.environ.get("GITHUB_OUTPUT"):
        with open(place, "a", encoding="utf-8", newline="\n") as file:
            for name, text in texts.items():
                end = secrets.token_hex(12)  # a line that no text has in it
                file.write(f"{name}<<{end}\n{text}\n{end}\n")


def table(head, rows):
    return "\n".join([f"| {' | '.join(head)} |", "|---" * len(head) + "|", *(f"| {' | '.join(row)} |" for row in rows)])


def page(needs):
    """needs: {job: {"result": how it ended, "outputs": {"answer": one line, "page": the rest}}}, as GitHub tells the last job"""
    rows = []
    for job, question, idle in QUESTIONS:
        ended, said = needs[job]["result"], needs[job].get("outputs", {}).get("answer", "")
        rows.append((f"**{question}**", idle if ended == "skipped" else said or "Nobody knows: that check itself stopped. Its log says why."))
    first = [job for job, *_ in QUESTIONS]
    texts = [text for job in sorted(needs, key=lambda job: first.index(job) if job in first else len(first)) if (text := needs[job].get("outputs", {}).get("page", ""))]
    return "\n\n".join([table(("", ""), rows), *texts]) + "\n"


def write(text):
    if place := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(place, "a", encoding="utf-8", newline="\n") as file:
            file.write(text)


def main():
    text = page(json.loads(os.environ["NEEDS"]))
    print(text)
    write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
