# Update 321: The wiki follows by itself, whoever merges and however

2026-12-26 · follows [update 320](0320-a-sword-that-you-see-first-keeps-its-name-its-pric.md)

## What changed

- **A merge is enough.** When something new is on `main` and all checks are green, a job on GitHub brings the wiki up to it, three minutes later. Until now somebody had to start a command on their own computer, and a merge with GitHub's button left the wiki behind.
- **Nothing is written twice.** Did somebody publish the wiki by hand in these three minutes? Then the job sees that both are the same and does nothing.
- **What people wrote into the wiki by hand is not lost without a word.** The wiki is made from the files of the project, so a change on GitHub's own wiki page would be gone with the next update. The job that compares both still says so.
- **The page [People](../aurora_mcp/libraries/people/study/people.md)** says how you name a place for somebody: *"next to the bar"*, *"by the hearth"*.

## What it does for you

The pages that you read are those of the program that you have.

## Good to know

- The job may write into the project's wiki and nowhere else, and it never runs for a copy of the project or for a pull request.
- **Local agents** read the pages from the program's folder, so nothing changes for them.
- **Pitfalls** in [On paper, kept results and tests](../docs/PITFALLS.md): a test that is green on your computer and red on GitHub's Windows, because one folder has two names there. The tests here get such a folder now, too.
- **Wiki** system: [Notes, updates and this wiki](../aurora_mcp/study/from_change_to_page.md)

## Commits in it

- The wiki follows main by itself, also after a merge with the button on GitHub
- The wiki says that a place is found by the word that one would use
- A page counts as its library's under the short name of the folder, too, and tests here get such a name as on GitHub
- The folder with a short name is removed by another program, for a test's guards refuse that
