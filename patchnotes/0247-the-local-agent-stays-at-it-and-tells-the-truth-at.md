# Update 247: The local agent stays at it, and tells the truth at the end

2026-12-25 · follows [update 246](0246-whoever-is-drunk-sways-and-hiccups.md)

## What changed

- **The same try doesn't come a third time.** A call that failed twice in the same way ends there, whoever makes it. You hear what stood in the way.
- **Its last words come from what the steps answered,** not from what the model believes.
- **What an answer wrote out for it is run,** also after its last check. Before, the model said "I do it now", and nobody did.
- **Lists that aren't quite right are read:** in quotation marks, or with a bracket too many. If a list breaks off, it hears where.
- **If Ollama breaks off,** it asks again after a while instead of giving up.
- **It passes on what you said** with every call, so the story of your module is told in your words.
- **A wish with a hak of its own** is made in a new module, too.

## What it does for you

You can leave it alone with a wish. It ends when the work is done or when it can't go on, and says which of the two it was.

## Good to know

- Each trial keeps what the program itself said at the end, so that one can look up why it stopped.
- **Local agents** are what all of this is about, with any model.
- **Pitfalls** a popup that was answered 55 times, a step that was tried sixty times, and four times "should be a valid list" stand in [the list](../docs/PITFALLS.md) now.

## Commits in it

- The local agent also understands a list that the model put into quotation marks
- The local agent's last words come from what the steps answered, its check asks for one call, and making that fails twice ends
- Trials of the local agent keep what the program itself says at the end
- The local agent asks again, with some time between, when Ollama breaks off before it answered
- The local agent sends the user's wish along with every call, so the story of a module writes itself
- The local agent runs what an answer wrote out for it, also after its last check
- The local agent reads a list with one closing bracket too many, and says where a list breaks off
- The local agent gives nothing a third try that failed twice in the same way, and says what stood in its way
- Making what the preview shows ends when the same step stops the same way twice, instead of sixty tries
- Engine: a wish that brings a hak is made in a new module, too, for nothing is imported there before its first area is in
