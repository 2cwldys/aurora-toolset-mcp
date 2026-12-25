# Update 62: Every push is checked by itself

2026-12-25 · follows [update 61](0061-your-computer-stays-free-for-you.md)

## What changed

- **Before each push git runs every check by itself,** the same ones as GitHub: the tests, the docs, the patch notes. A push with something red in it is refused, and you see why.
- **What was green already goes out at once.** Nothing is checked twice.
- **Give it a link:** `harness.py look LINK` takes the address of a run or a job on GitHub, and tells what failed there first, what that means and what helps.

## What it does for you

For people who change the tool: a red mark on GitHub is seen here before it gets there, without having to think of it.

## Good to know

- Turn it on once for your copy: `git config core.hooksPath .githooks`
- It takes a minute or two. `git push --no-verify` goes without it.
- After the push GitHub runs the same checks again. `harness.py ship` waits for them.
- **Local agents** don't push anything. Nothing changes for them.

## Commits in it

- Every push passes the workflow harness by itself, and it reads links to GitHub's runs and jobs
