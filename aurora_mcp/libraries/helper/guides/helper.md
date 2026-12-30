<!-- wiki: 🤝 | A helper of your own | Your local model does small jobs for Claude, without credits | The whole module -->
# The local model as a helper
Who builds with a bigger model can give small jobs to the local one: helper(task, area). It works beside you, on this computer, and costs no credits. think_tank(about) asks it for ideas.

**Only if the user wants it.** Off from the start. The first call says how to ask. "Yes, let it help": user_said="yes, let it help", for this talk. "Always": prefer("helper", "on"). In our own toolset they choose "Both" below the picture: their words say so then, you lead, and that is their yes. Tell them that it is on now, and at the
end what came from it. Never beside a running game: it needs the graphics card.

## Give a job away
helper(task="Four drunken sailors in blue shirts at the round tables, one of them asleep. Leave Old Bess behind the bar as she is.", area="The Rusty Anchor")
- **The task in whole sentences.** It sees nothing of your talk: who, what, where, how many, which style, what stays as it is.
- **An area of its own.** It changes only that one, and you leave it alone meanwhile. Two helpers never get the same. A new area gets just the name you give.
- **It answers at once:** go on with your own part. Other answers now and then say how far it is.
- helper(1) waits for it and tells what it made. helper() lists all, helper(1, stop=true) ends one.

**Good to give away:** one more room of a kind that is there already, furniture, people for a tavern, lines for those who are silent, a look through blueprints, scripts of the game or tables, checks of a finished area, names and rumors.
**Yours:** the plan, the first area of a kind, the main people and what they say, scripts of your own, everything that needs the toolset's windows, and every yes of the user. It can't do these: they are refused.

## Judge it
All it makes is a draft in the open preview, together with your own steps: nothing is in the module before the user says yes to all of it. So look first: preview(area="The Rusty Anchor").
- Something is wrong: helper(1, task="The one who sleeps lies on the floor now. Let him sit at a table.") It knows what it did.
- Nothing worth keeping: preview(2, drop="4-6"), with the numbers from its answer.
- Wrong twice: do it yourself. Don't send it a third time.
- Its own words may be wrong. Count what the answer says that it made.

What is it good for? It costs no credits, and you go on with your own part meanwhile. For one more barrel it isn't worth it: that you place yourself.

## Ideas
think_tank("three ideas for the smugglers' cave", area="Smugglers' Cave"), "what could go wrong in this quest: ...", "ten names for dwarven smiths", "rumors for the inn".
- Four short rounds with four roles, then the best three with a reason. Names and rumors come as a plain list. It takes up to a minute.
- Put into about what it has to know: it sees the user's world and the area that you name, and nothing else.
- What never belongs into this world is left out by itself.
- They are suggestions. Take what fits, join it, make it better, and tell the user what came from their local model.

A local agent has think_tank, too, with its own model. helper it doesn't need: it is the helper itself.
