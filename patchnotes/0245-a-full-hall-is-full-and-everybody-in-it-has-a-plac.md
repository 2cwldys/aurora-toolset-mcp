# Update 245: A full hall is full, and everybody in it has a place and something to say

2026-12-25 · follows [update 244](0244-a-village-lives-around-its-well.md)

## What changed

The wish it is about: *"I want to make a dining hall filled with the king and his loyal servants. Do their dialogue and clothes, and make it a castle interior."*

- **Servants serve at the tables,** and guests sit at them. Before, all of them sat down to eat.
- **Whoever comes later goes to the others:** to the room with the king and most of the people, a cook to the kitchen that you named, a king to the room with the throne.
- **Everybody has something to say,** also those who only fill the hall.
- **One conversation for each.** What somebody said in their first line grows into the conversation that you write later, instead of a second one beside it.
- **"Servant Tom: a man who serves food at the table"** is a servant who stands at the table.
- **In a chapel the benches are its pews,** so "in the pews" finds them.

## What it does for you

"Filled with" is meant as you say it: you come in, and the hall is full of people who belong there.

## Good to know

- **Local agents** fill it by themselves: if the model brings only four people into a hall for sixty, the program makes the call that the answer wrote out, also after the model's own look at its work. A hall now only counts as right when the servants stand in it with the king.
- **Pitfalls** "no pews is there" in a chapel full of them stands in [the list](../docs/PITFALLS.md) now.

<!-- together: one wish, the dining hall with the king and his loyal servants, for both agents -->

## Commits in it

- A hall that shall be full gets servants who serve at the tables, and everybody there has something to say
- The local agent fills a hall itself when its model made only a few of the people the wish asks for
- The local agent hears that a filled hall lacks its servants also after a look of its own, and long speeches at the end are cut short
- Whoever is asked to fill a hall is told that a servant with a name keeps the trade in it
- Life: "Servant Tom: a man who serves food at the table" stands at the table, and his trade is known from his name
- Life: servants and guests who come later go to the room where the king and most people are, and a cook to the kitchen that was named
- Life: a king who sits on "the main throne" goes to the room with the throne, and who only "plays" makes music
- Engine: the benches of a chapel are its pews
- Engine: the one line that make_person gave somebody grows into their conversation, and leaves no second one behind
- Trials: a hall is only right when the servants stand in it with the king
- The local model's end check sees who stands there, and a word that only colors somebody sends it back to no work
- Trials: a dog is known by its looks, whoever is at work counts, and one must be able to walk to everybody
