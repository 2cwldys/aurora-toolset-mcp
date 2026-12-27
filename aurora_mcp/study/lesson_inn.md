<!-- study: lesson | 🍺 | A tavern with people in it | A whole place from one sentence: room, people, talk, a check against the user's words, and one question | none | -->
# A tavern with people in it

A good first task for any agent, and a good test for a new one. It takes seven to ten calls. Claude and a local model of 9 billion parameters use the same calls, and both hear after each step what is still missing.

## The task

The user says, in one message:

> Make a cosy tavern called The Gilded Oak, with a barkeep in a brown dress who welcomes everybody, a bard with a green hat, two dwarves who drink at a table and a fire in the hearth. The barkeep tells what there is to eat.

A module is open. Nothing may be made before the user has said yes.

**Before you read on:** write down what the user named. The check counts thirteen things. Which one can't be done with what the game has? And which word of the sentence can no program judge?

## One way to do it

**1. Read what comes first,** once for each talk:

```python
guide("start")
guide("rooms")
```

**2. The room, with its own words.** Leave the people out of `rooms`: they are the next step.

```python
new_area(name="The Gilded Oak", tileset="tin01", width=3, height=2, rooms="a cosy tavern with a bar, a hearth and round tables")
```

The answer says where the bar is, where the hearth is, and that nothing was made yet. Read it. You need those two words in a moment.

**3. Hand over the user's words, all of them, unchanged.** From now on each answer tells what is still missing.

```python
review_area(area="The Gilded Oak", wish="Make a cosy tavern called The Gilded Oak, with a barkeep in a brown dress who welcomes everybody, a bard with a green hat, two dwarves who drink at a table and a fire in the hearth. The barkeep tells what there is to eat.")
```

**4. The people, one sentence for each,** with looks, clothes, and what they do. What they do decides where they stand, so no meters are needed.

```python
make_person(who="Marta, a barkeep in a brown dress who serves behind the bar and welcomes everybody", area="The Gilded Oak")
make_person(who="a bard who plays", area="The Gilded Oak", next_to="the hearth")
make_person(who="two dwarves who drink at a table", area="The Gilded Oak")
```

**5. The talk.** After a line of hers stand the player's answers, and after an answer what she says next.

```python
write_conversation(name="marta", speaker="Marta", lines=[{"text": "Come in, come in! The fire is warm and the ale is cold.", "replies": [
    {"text": "What is there to eat?", "replies": [{"text": "Stew, bread and cheese."}]}, {"text": "Good night."}]}])
```

**6. Look at it yourself** before the user does:

```python
preview(area="The Gilded Oak > way in")
```

Is somebody in the wall? Does the barkeep look at her guests? Would you like to sit there?

**7. One question,** with what is missing in it: *"The tavern is on the page. The green hat is missing, for the game has none. Shall I make it like that?"* And after the yes, with the user's words and not with yours:

```python
make_it(1, user_said="Yes, forget the hat")
```

## How to check it

```python
inspect_module("The Gilded Oak")
review_area(area="The Gilded Oak", wish="Make a cosy tavern called The Gilded Oak, with a barkeep in a brown dress who welcomes everybody, a bard with a green hat, two dwarves who drink at a table and a fire in the hearth. The barkeep tells what there is to eat.")
```

| Look for | It is right if |
|---|---|
| The list of the wish | 12 of 13. Only the hat is missing. `cosy` is not counted at all: whether it looks cosy only the user can say |
| The people | The barkeep stands behind the bar, the dwarves at a table, the bard by the hearth. Nobody stands in a table |
| The talk | It belongs to Marta, and each branch ends |
| The door | It leads somewhere, or it is locked and says so |
| What you tell the user | What was made, in which file, and what is missing. No word more than you have checked |

## What often goes wrong

| It happens | Why | Better |
|---|---|---|
| The agent asks after the room, after each person and after the talk | It takes every "shown only" for a question to the user | All steps belong to one preview. One question at the end |
| The whole sentence goes into `rooms` | It seemed to be one job | People, talk and place are three. A tavern that is called "barkeep with a brown dress" helps nobody |
| "The tavern is ready" while the answer began with `SHOWN ONLY` | It was read too quickly | The first line of an answer is the most important one |
| `user_said="The user agrees"` | Nobody had asked them | Their words, or no call |
| The hat isn't mentioned | It would spoil a good report | Say it first. The user sees the list anyway |
| A small model places people with meters | It learned that from other tools | "Next to the hearth" is enough, and it is right also when the room changes |

## The same with two agents

If the user has switched on the helper, Claude makes room and people, and the local model writes what the guests say meanwhile, without credits:

```python
helper(task="What do two dwarves talk about who have walked three days through the rain? Three short lines for each", area="The Gilded Oak")
```

A helper changes only its own area, and never the same one as you. What it brings is a draft: read it before it counts.

**For a local agent alone** the task is the same. If it loses its way, give it half of it: first the room with Marta, and in the next message the guests and the talk. What it can do in one go and what it can't is measured with whole wishes of 29 to 57 demands, see [The local agent](../../docs/LOCAL_AGENT.md).
