# Update 384: The badge "security scan": nothing private in anything that was ever published

2026-12-27 · follows [update 383](0383-say-what-you-want-in-the-toolset-and-make-a-new-ar.md)

## What changed

- **The secret scan has a workflow of its own, and its badge in the README.** So far it was one job among many, and looked at what is new. That job stays. The new one looks at everything that was ever published: each file, each picture and each commit, also what was taken out again long ago.
- **A second program looks, too.** gitleaks knows the keys of many services. Our own rules know what it doesn't: folders with somebody's name in them, addresses, data hidden in pictures.
- **It runs by itself** on each push, each pull request, and once a week also without a change.
- **The live badges stand in one row,** a little below the others.

## What it does for you

One look at the README says whether anything is in the project that is nobody's business. If you make your own version of it, your keys and your name are looked for there as well.

## Good to know

- **Before it was switched on** all that had been published until then was looked through on our computer: nothing was found.
- **What is found is only hinted at.** GitHub's logs are public, so the answer itself would be a leak.
- **Local agents** have nothing to do with it. Who changes the project for you with one: `leaks.py check` says the same before anything goes out.
- **Pitfalls** none, because nothing was broken.
- **Wiki** system: [How it is tested](../aurora_mcp/study/testing.md)

## Commits in it

- The security scan is a workflow of its own, with a badge
