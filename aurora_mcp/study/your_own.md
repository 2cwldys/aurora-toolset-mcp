<!-- study: contribute | 🔑 | Make it your own | Your world, your recipes, your own library: how all of this works for you alone, and goes on working after an update | none | flow_own.svg -->
# Make it your own

You don't have to give anything back. Take it, and use it for what you have in mind: a story for two friends, a server with a hundred players, something that nobody has thought of yet.

**What you make with it is yours.** Modules, haks, models and scripts are not under this project's [license](../../LICENSE.md). Only if you pass on a changed version of the *program* itself, its source goes along, under the same license.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_own_tall.svg">
  <img src="../../docs/images/flow_own.svg" alt="What you say about your world, your recipes and your own library go into the engine with all its libraries, beside the updates that come from here. What comes out is your module, and it is yours" width="100%">
</picture>

## Step by step

From the smallest step to the largest. Stop wherever it is enough.

**1. Tell it your world,** once:

> It's a cold northern kingdom. Guards wear black and silver. Always dusk and fog. No elves.

From then on, whatever you leave open comes from there. It is a plain text file that you can change by hand, too: `workspace\worlds\NAME.txt`. More in [Your world stays one world](../../docs/USING.md#your-world-stays-one-world).

**2. Keep what came out well:**

> Save that as guard_post. Who stands there and where may change.

And in another module: *"Make a guard_post with two elven archers at the old bridge."* Such a recipe is one file in `workspace\scripts`. You can give it to a friend, and whoever gets it sees what it does before its first run.

**3. Give it your own files.** Models, sounds and pictures go into the folder `workspace`: *"Make a well from well.glb."*

**4. Let it learn from your other modules:**

> Put Chapter1 into the store. How does it open a door with a lever? Do the same here.

It only reads them. More in [The store](../../docs/USING.md#the-store-how-other-modules-do-it).

**5. Give it a library of its own.** Do you explain the same thing for the third time? Then it is time for this:

```
runtime\python.exe aurora_mcp\shelf.py new my_world
```

You get a folder with a guide that the agent reads before such a job, the words that call for it, and a tool. Let Claude fill it with you: *"Here are my notes about the houses of the north. Make them the library my_world."*

Shall it stay yours alone? Write this line into the file `.git\info\exclude`. Git doesn't see the folder then: it can't slip into a pull request, and no update touches it.

```
aurora_mcp/libraries/my_world/
```

**6. Keep your names to yourself.** The name of your server, your world, your players: one on each line of `.git\private_words.txt`. Whatever you push is searched for them first, once you have said `git config core.hooksPath .githooks`.

**7. Stay up to date.** `git pull` brings what is new. Then close Claude and run `setup.cmd` once more: it makes the small Python in `runtime` anew, and touches nothing of yours. What changed, and what it does for you, stands in the [updates](../../patchnotes/README.md).

## Where does what belong?

| You want to keep | You say or do | It stands in |
|---|---|---|
| What holds for this whole world | *"Guards wear black and silver"* | `workspace\worlds\NAME.txt` |
| What you decided in this module | *"The cellar comes later"* | the memory of that module, told again when you open it |
| Steps that you like | *"Save that as guard_post"* | `workspace\scripts` |
| Whether the preview opens by itself | *"Never open my browser"* | `settings.txt` |
| A whole field of knowledge | `shelf.py new my_world` | `aurora_mcp\libraries\my_world` |

## What is looked for

Nobody looks at your own version. These five questions are worth asking all the same:

- **Does it stand in a folder of its own?** Then an update never gets in its way. A guide of the project that you changed by hand does.
- **Is there a test?** In half a year you won't remember how it was meant to be.
- **Do your players have what they need?** *"What do players need for this module?"* tells it, and *"make a release"* packs it.
- **May you pass on what is in it?** Sounds and models of others have a license. Those that the agent got for you stand in `credits.txt`.
- **Would others like it, too?** Then it may become [a pull request](pull_requests.md) after all.

## For agents

- What the user says about all of their world goes into `world(says="guards wear black and silver")`. What they decide about this one module goes into `story(keep="the cellar comes later")`. Both in their own words.
- Before you ask the user something about their world, look whether it is known: `world()` and `story(ask="cellar")`.
- They like what you did? Offer once to keep it: `save_skill(name="guard_post", description="two guards at a fire", params={"where": "the well"})`.
- Never write the user's own world into a guide of this project. The next update would collide with it, and the next push would make it public.
- There is a private library? Then never `git add -A`. Name each file that goes into a commit.
- They explain the same thing for the third time? Say that it could become a library, and what that would save them.
