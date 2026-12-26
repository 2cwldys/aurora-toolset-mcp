# Update 283: A preview can't become ugly any more without somebody noticing it

2026-12-25 · follows [update 282](0282-big-modules-and-big-haks-are-answered-much-faster.md)

## What changed

- **What you see is measured now, not only what is there.** The files of a room can all be right, and its preview shows an empty corner, the back of a wall or little but the dark. So the first picture of some previews is drawn before each push, by a browser without a window, and measured: how many of the people one sees, how large they are, how bright it is, how much of it is black, how much of it is filled.
- **It is told in words**, such as *"the preview Throne Room: how many people are seen: 5 was kept, 3 is it now"*. Is another picture wanted, somebody says why, as for every other result.
- **Some things nobody can accept.** A preview that is too dark, that shows a wall right before the eye, or that shows none of its people is mended, whatever else is new.
- It begins with three: a throne room from within, a desert from outside, and four people side by side. The same happens on GitHub for each pull request.

## What it does for you

Previews are how you say yes. What you get to see of a room, of a landscape and of people stays at least as good as it is today, on the phone, too.

## Good to know

- The pictures are those of the small made-up game of our tests, with people made of boxes. So the numbers tell whether one can see something, not whether it is beautiful. That still takes your eyes.
- It takes about ten seconds for each picture. Whoever works on this project looks with `kept.py check --drawn`, and [Quality](../docs/QUALITY.md) tells how to keep another one.
- **Local agents** gain nothing and lose nothing by it: the previews are the same for them.
- **Pitfalls** three are written down in [the list](../docs/PITFALLS.md): the made-up walls of our tests faced the wrong way, so the page looked through them and said that everybody was seen; a check that was asked about something it doesn't look at said "0 of 0 are as they were" and was green; and a new kept result needs its line on the page about speed, too.

## Commits in it

- A preview can't become ugly any more without somebody noticing it: how it looks is kept and compared
