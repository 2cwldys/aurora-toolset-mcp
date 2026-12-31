<!-- study: system | 🧪 | How it is tested | Paper runs, kept results, the harness on your computer, the checks on GitHub, and why a job is skipped | none | flow_tests.svg -->
# How it is tested

A tool that changes people's modules has to notice when it breaks something. Most of that is found on your own computer, before anything is pushed.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_tests_tall.svg">
  <img src="../../docs/images/flow_tests.svg" alt="A commit is checked on your computer with the same jobs as on GitHub, then goes to a branch to try, GitHub checks it without the game, and what is green goes to main. What is red is mended and checked again" width="100%">
</picture>

## Why it is like that

GitHub's computers have no Neverwinter Nights, and waiting there for an answer is slow. So the same jobs run at home first, once as GitHub sees the project, without the game, and once more with it for the tests that want it.

## How it works

| Layer | What it does |
|---|---|
| **Paper** (`paper.py`) | The real tools on a module that is only files. No toolset, no window |
| **Kept results** (`kept.py`) | What a wish became once, as a short text. Made anew and compared, so a triangle less is noticed |
| **As GitHub runs it** (`as_github.py`) | A test file without the game, then with it where it wants it |
| **The harness** (`harness.py`) | All jobs of the workflows, side by side, with what is committed. `ship` also pushes, waits and goes on to main |

**Your computer and GitHub look at the same time.** `ship` sends the commit to the branch `try/next` first, where GitHub begins with its jobs, and checks it at home meanwhile. Only what is green at both places goes to main. That trial branch can be read by everybody, so even before that push it is searched for keys and private names, and each change needs its patch note.

**The workflows on GitHub**

| File | When | What it asks |
|---|---|---|
| `checks.yml` | a push to main or `try/`, a pull request | Does it set up, compile and pass its tests? Do old wishes come out as they did? Is it slower? Are docs, patch notes and secrets in order? Does it run through Wine (experimental)? |
| `previewer.yml` | the same | Do both servers and the page work, and does a real browser draw a room? |
| `toolset.yml` | the same as `checks.yml`, but no night | Does our own toolset work: its tests, a small module built, checked, played and handed over on the made-up game, and somebody who clicks in its page in a real browser? |
| `codeql.yml` | a push to main, a pull request, once a week | Are there security faults in the code? GitHub's own scan |
| `security.yml` | a push to main or `try/`, a pull request, once a week | Is a key, a password, an address or a private name in anything that was ever committed? Our own rules, and gitleaks as a second pair of eyes |
| `clamav.yml` | a push to main or `try/`, a pull request, once a week | Is there a virus in any file? ClamAV with the signatures of the day. First it has to find the harmless test file that every scanner knows, so a scanner without signatures can't say "clean" |
| `wiki.yml` | a change of the wiki, once a week | Does each page say what the docs say? |
| `wiki.yml` | every job of main is green | No question: the wiki is made anew from main, unless somebody's own harness was first. So it follows a merge with the button, too |

**Several computers share the tests.** The Windows job runs on six at the same time, with `--part 1/6` to `--part 6/6`, and the one through Wine on five. Each test is in one of them. They are given out by how long they take, so all of them end at about the same time, and you wait a quarter as long. When that is no longer so, `harness.py check` says it and prints the new list of times.

**Why is a job skipped?** Under its name each job says what it looks at, in a line `covers`. If none of that changed since the newest commit that was green, it is skipped. When in doubt, everything runs. The patch notes and the secret scan always run.

That line has to be right: a test that opens a file which its job does not cover turns red on your computer.

**Tests and a game.** Tests that need the game's files are put off while a game runs, and made up later. See [the line for heavy work](line.md).

## Add to it

```
runtime\python.exe aurora_mcp\kept.py new rules/ice_burst "A ball of blue fire" CALL
runtime\python.exe aurora_mcp\kept.py check
runtime\python.exe workflow_harness\harness.py check
git config core.hooksPath .githooks
```

The first keeps a result, the second compares all of them, the third runs every check, and the last makes git ask the harness before each push.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| A kept result is different | Your change altered what a wish becomes | If you meant it: `kept.py accept NAME "why"`. If not: it is a fault |
| Green at home, red on GitHub | Something of your computer was used | `harness.py look` says which job, what failed first and what helps |
| A test is skipped | It needs the game, or what it covers did not change | `check --all` runs everything |
| "Speed" is red | Something is measurably slower than before | `harness.py speed` shows the numbers |

## For agents

- Run only the tests of what you changed while you work, and the harness before you hand it over.
- Never say that something works which you have not seen work. A check that was not run is named as not run.
