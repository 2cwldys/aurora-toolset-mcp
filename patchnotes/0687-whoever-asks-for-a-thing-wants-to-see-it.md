# Update 687: Whoever asks for a thing wants to see it

2026-12-31 · follows [update 686](0686-the-blade-lies-in-a-chest.md)

## What changed

- **"Whoever wants to learn here has to bring Hedda the broken blade"** is a quest, without the word *quest*.
- **She looks before she pays.** If the blade lies in a chest of the same wish, *"Here it is"* is only offered once the blade is in the player's pack. She takes it then. Before, saying it was enough.

## What it does for you

Say *"Whoever wants to learn here has to bring Hedda the broken blade from the cellar. The blade lies in a chest behind the barrels."*

## Good to know

- Where the thing lies nowhere in the module, her question stays as it was. Else nobody could ever end the quest.
- **Local agents** `make_quest` does it by itself when the thing lies in the module. The two scripts are `has_it` and `quest_brought`
- **Pitfalls** [Who asks for a thing has to look whether the player has it](../docs/PITFALLS.md), and one about whom a sentence is told of
- **Wiki** feature: [Quests](../aurora_mcp/libraries/campaigns/study/quests.md)

## Commits in it

- Who asks for a thing wants to see it before they pay
- The page of quests: who asks for a thing wants to see it

<!-- together: the quest asks for what the wish put into a chest -->
