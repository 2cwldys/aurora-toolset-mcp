# Update 560: A server that does not answer holds nothing back

2026-12-28 · follows [update 559](0559-every-chest-in-the-cellar-but-the-old-one-in-one-c.md)

## What changed

- **What came from the server with Ubuntu's packages once is kept for the next check,** so most checks ask no server any more.
- **If such a server doesn't answer nevertheless,** the line of pushes tries the same again and doesn't count it as a failure.

## What it does for you

Your pull request is judged by what is in it. That somebody else's computer was down that hour doesn't make it red.

## Good to know

- Nothing about using the tools has changed.
- It is tried four times at most. After that somebody has to look.
- **Local agents** read in the answer of `harness.py` that nothing of theirs is at fault. It ends with 75 then.
- **Pitfalls** one new: forty-four jobs were green, and the bundle was held back all the same.
- **Wiki** none: only for who works on the project itself

## Commits in it

- A server of somebody else that doesn't answer holds nothing back any more
