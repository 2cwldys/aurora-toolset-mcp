# Update 300: The wiki says what the docs say, and keeps what you write there

2026-12-26 · follows [update 299](0299-what-the-makers-of-another-toolset-found-out-is-at.md)

## What changed

- **What somebody writes on the wiki by hand stays.** The wiki is made anew with each update. Until now a sentence that you had changed there yourself was gone with the next one, and nobody heard of it. Now it is taken over into the new page, and named with each update until it stands in the project itself. Only where both changed the same line, the project's own text counts, and yours stays in the history of the page.
- **A check compares the wiki with the project.** After each change of the wiki, whoever made it, and once a week, every page and every picture is compared. If something is different, the check shows what it is and which file it belongs into.
- **"It is online" means that you can see it.** After publishing, the program opens the front page of the wiki as anybody would, and looks whether the update stands there. If not, it says so.
- **Pictures that no page uses any more** leave the wiki, too.

## What it does for you

You can correct a mistake right where you find it, on the page of the wiki, and it is not lost. And what the wiki tells you is always what the program does today.

## Good to know

- The check also says how many guides and tools have a long page of their own by now.
- For those who work on the project: `workflow_harness\wiki.py compare` does the same on your own computer.
- **Local agents** nothing changes for them. They read the same pages from the project itself.
- **Pitfalls** what somebody wrote on the wiki was gone after the next update; something was called online that nobody could see yet.
- **Wiki** small: [A pull request that gets in](../aurora_mcp/study/pull_requests.md)

## Commits in it

- The wiki says what the docs say, and nobody's words on it are lost
