<!-- study: feature | 🤝 | Build together | Two or more people on one module, each with an agent of their own, and nothing that anybody made is lost | share_work, sharing | share_harbor.webp -->
# Build together

Anna builds the harbor, Ben builds the inn. Each has a copy of the module on their own computer, and each has an agent of their own. In the evening they put both works together.

The picture above is such an evening. Anna brought three people to the quay and locked the chest. Ben sent a guard, built the inn, and moved the same chest to the market. Now both of them have all of it: the chest is locked **and** stands at the market. Both had called somebody "Guard", and both guards are there.

Nobody had to know which files belong to a harbor, and nobody had to wait until the other was done.

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_share_tall.svg">
  <img src="../../../../docs/images/flow_share.svg" alt="Anna and Ben begin with the same module. Anna builds the harbor, Ben the inn, and each packs it for the other. The two packs are put together piece by piece: what only one of them changed comes in by itself, what both changed is a question. In the end both have the same module again" width="100%">
</picture>

## What comes out of it

| What the two of you did | What comes out |
|---|---|
| Only one of you changed a thing | It comes in by itself |
| Both changed the same thing, but not the same about it: Anna locked the chest, Ben moved it | Both changes are in it |
| Both made something new and gave it the same name, such as two guards | Both stay. One of them gets another file name, and all that points to it follows |
| Both changed the very same words, or moved the same chest to two places | **A question,** with both sides beside each other. You decide |
| One of you took something away, and the other has changed it | A question, too |

This goes for whole areas as well as for one line of a conversation or of a script, for a quest, and for a row in one of your tables.

## Say it like this

| You say | What happens |
|---|---|
| "Pack the harbor for Anna" | You get one file: the area with all that stands in it, its people, conversations, scripts and quests, and what it needs of your own haks |
| "Pack all since yesterday", "... since the last pack" | Only what is new or different since then |
| "Pack everything for Anna" | All of the module. Only this one also tells her what you have taken away |
| "Take in Ben's pack" | You see what would come, and each question. **Nothing is made yet** |
| "His for 1 and 3, mine for the rest" | Your answer to the questions, by their numbers |
| "I work on the harbor" | The others hear it from their agents |
| "Who works where?" | The list of all of you |
| "Make it as it was before" | The copy from before you took in a pack comes back |

## Step by step

**1. Both begin with the same file.** One of you gives the other a copy of the module. From then on, each works on their own.

**2. Anna works on the harbor.** Three people, a lock on the chest, and another greeting for Old Bram, the harbor master: *"No ship leaves before the tide. And none before I have seen its papers."*

**3. Ben works, too.** The inside of the inn, with Hilde behind the bar. A guard, and the chest beside the market stall. He finds that Old Bram should be kinder to strangers: *"Welcome to Gull Harbor. The inn is over there, by the market."*

<div align="center">
<img src="../../../../docs/images/share_inn.webp" alt="The taproom that Ben has built: a woman in a red dress stands behind a long bar with candles, in front of it round tables with chairs and stools on a woven rug" width="100%">
<br><sub>Ben's part: The Salty Gull. Anna walks through it before it is in her module.</sub>
</div>

**4. Ben says:** *"Pack everything for Anna."* He gets one file, and beside it a short page that tells what is in it. He sends the file as he likes: by mail, on a stick, or through a folder that both of them reach. His agent sends nothing.

<div align="center">
<img src="../../../../docs/images/share_pack.webp" alt="The short page beside a pack: from Ben for Anna, with the areas, people, conversations, items, things and models that are in it" width="70%">
</div>

**5. Anna puts the file into the folder `workspace\together` and says:** *"Take in Ben's pack."* The page shows what is new, and one question at the top:

<div align="center">
<img src="../../../../docs/images/share_question.webp" alt="The page What Ben did: first the question about the greeting of Old Bram with Anna's words and Ben's words, then a list of all that is new" width="85%">
</div>

**6. She answers:** *"His for 1."* The page shows it anew. Then: *"Yes, make it like that."* Now his greeting counts, and all else of both is in her module.

**7. Anna packs everything for Ben,** and he takes it in. There is no question for him: what Anna has decided is decided. Now both have the same.

> [!TIP]
> How do you know that both have the same? Take in the last pack once more. *"All of it is in this module already. Nothing to do."* is the proof.

## Who works where

Two plans for one and the same market square seldom fit together. So tell the others before you begin something larger: *"I work on the harbor."*

For that all of you need one folder that everybody reaches, such as one in your network, a cloud folder, or a cloned repository. You name it once: *"Our shared folder is D:\our module, and the others call me Anna."* Your agent asks you whether it may use that folder, for it lies outside of its own. *Always this folder* is the right answer. More about it: [where it may go](../../../../docs/SAFETY.md#where-it-may-go).

When Ben wants to put a sailor into the harbor now, his agent tells him first:

> Anna works on Gull Harbor, since today. What both of you change there has to be decided later.

That is a word among friends and no lock: he may go on. *"The harbor is done"* takes it away again. New packs go into that folder, too, and are found there by themselves.

## With git, if you know it

Do you both use GitHub already? Then you need no packs. Tell your agent:

> *"Save it as a folder for git."*

Each area, each person, each talk and each script becomes a text file of its own. You put that folder into your repository and commit it, such as with GitHub Desktop. Ben fetches it and says *"Take in the folder."* His module then has your harbor, and all that he did since stays.

- **git shows what was changed,** and by whom: *Bob has 99 hit points instead of 12* is one line there, not a file that nobody can read.
- **Both of you changed the same person?** You gave him a sword, and Ben gave him a new name: he gets both. Only if both of you gave him a new name, you are asked.
- **Nobody writes over anybody.** If Ben's work lies in the folder already and your module doesn't have it yet, your agent stops and says so.
- **Somebody new joins?** They fetch the repository and say *"Make a module from the folder D:\our module."*

In our own toolset the same is in **File > A folder for git**, with a question for each thing that both have changed: [see how it looks](../../../study/toolset.md#work-with-git).

Haks aren't in that folder, for they are large and often made by others. Hand them over as before.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "There is no pack ..." | The file isn't in the folder, or its maker has never said their name | The answer names the packs that are there. Say the name of the file, or its whole path |
| "Their module uses x.hak, which isn't here" | They use a hak that somebody else has made. It is never in a pack | Get it where they got it, put it into your folder `hak`, and say it again. Nothing was taken so far |
| "Something is only shown so far and not made yet" | A pack holds what is in the module, and no previews | Say yes to it or drop it, then pack |
| "This pack comes from another module" | You didn't begin with the same file | An area still comes in, as a part. To build together from now on, one of you gives the other a copy of the whole module |
| A line that begins with LOOK | Something that nobody can follow by itself, such as a number in the middle of a script | Ask your agent to look at that script with you |
| A question that you can't judge now | You want to talk to the other first | Leave it open. Yours stays as it is, nothing of theirs is lost, and the question comes again when you take in the same pack again |
| You don't like what came | You said yes too early | *"Make it as it was before"* |

## Small things

- **Three or more people?** Each of you packs everything for the others, and takes in every pack that the others have made. In which order doesn't matter: all of you come to the same module.
- A pack says when something in it was made by others. It also says when a text or a script has a mail address or the name of a folder in it, for everybody could read that there.
- A pack says when a door in it leads to a place that isn't in it. That door leads nowhere until the place has come, too.
- With "since the last pack" nothing is forgotten: your agent knows what each pack held.
- The next evening counts from this one. What you have settled once isn't asked again.

## For agents

One tool, `share_work`, and the user's own words in it. A whole evening:

```python
prefer("my name", "Anna")              # once, if they tell it
share_work("pack the harbor for Ben")  # tell them where the file lies, and what is missing in it
share_work("take in Ben's pack")       # SHOWN ONLY: tell what is new, and both sides of each question
share_work("take in Ben's pack: theirs for 1, mine for the rest")
make_it(1, user_said="Yes, make it like that.")
```

With a shared folder:

```python
prefer("shared folder", "D:\\our module")
share_work("I work on the harbor")       # before something larger, if the user wants it
share_work("who works where")
share_work("the harbor is done")
```

- **Never decide a question yourself,** not even when one side looks better. Give both sides in full, with the number, and ask once for all of them.
- **You never send a pack.** You say where it lies, the user sends it.
- "Tell the user: Anna works on Gull Harbor" means what it says: tell them before they say yes.
- Begin by asking whether both had the same file at the start. If not, give a copy of the module first, and only then share the work.
- **How to check it:** the same `share_work("take in ...")` once more says "Nothing to do". For what matters most to the user, look into the files, such as `verify_object` for the chest.
- To go back: `open_module("NAME", back_to="last")`, only if they want that.

With git:

```python
share_work("save as a folder for git into D:\\our module")   # then the user commits
share_work("take in the folder")                             # after they have fetched. An error with numbers is a question for the user
share_work("take in the folder: theirs for 1, mine for the rest")
share_work("save as a folder for git")                       # after both came together, so that the others get it, too
```

You never commit, push or fetch. That is theirs.

**Mistakes that were made here:** taking the newest file in the folder for the right one without telling whose it is; calling a pack "sent"; and answering "all is in" while a question was still open. Until it is decided, both do not have the same.

**A local agent** needs nothing else. The sentence of the user is the whole call, and the answer names the next one word for word.
