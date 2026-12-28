# Update 517: A file that was just taken away counts as not found

2026-12-28 · follows [update 516](0516-how-players-come-to-houses-of-their-own-and-a-trad.md)

## What changed

- **A file that was just taken away gives no odd error any more.** Take a model or a table out of your override folder while your agent works, and it hears that there is no such file. Before, it got *"No such file or directory"* in the middle of something else.
- The list of the game's files is made anew right then.

## What it does for you

You can tidy up your folders while your agent builds.

## Good to know

- **Local agents** nothing to do for it.
- **Pitfalls** one: the list of the game's files is made only once, so a file in it may be gone.
- **Wiki** none: nobody has to know it to build, and the pitfall tells it to whoever works on the program

## Commits in it

- A file of the game that was taken away a moment ago counts as not found
