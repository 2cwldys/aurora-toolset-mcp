# Update 540: A dead server no longer holds up an update

2026-12-28 · follows [update 539](0539-drop-your-files-in-and-it-is-a-hak.md)

## What changed

- **A dead server no longer holds everything up.** Before an update goes out, it is also tried on Linux with Wine. If the server with Wine's packages doesn't answer, the job now asks the next one.

## What it does for you

Finished updates reach you sooner. The last bundle of 26 waited for a second round only because of that server.

## Good to know

- GitHub's machines have a list of three such servers. Before, each new try went to the same one.
- **Local agents** nothing changes for them.
- **Pitfalls** one new one: asking the same server three times is one try.
- **Wiki** small: no page tells about it, for only the checks at GitHub are other ones

## Commits in it

- A dead package server no longer holds up the check with Wine
