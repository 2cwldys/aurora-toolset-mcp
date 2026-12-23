# Conversations, journal and factions (tried on the real toolset)
## Conversation
1. `choose_menu` "conversation editor". The lines are a tree under Root: the NPC speaks first, then player replies, in turn.
2. Add a line: `choose_item` ["Root"] with right_click_command "#1", `type_text`, `press_button` OK. To add under a line, use that
   line's row instead of Root. A player reply without text shows as "Continue", or ends the talk if nothing follows.
   The right-click menu has no readable names: #1 Add, #2 Copy, #3 Cut, #4 Paste, #5 Paste As Link, #6 Bookmark, #8 Save,
   #9 Close, #10 Test, #11 Spell Check.
3. Select a line, then use its tabs: "Text Appears When" takes a conditional script (`int StartingConditional()`), "Actions Taken" a
   normal script (`void main()`). Compile them first, then `set_field` "cbCondition" or "cbActionScript". In both, GetPCSpeaker() is the player and OBJECT_SELF the NPC.
4. NPC lines at one level are tried from top to bottom, and the first whose condition is true is said. Put the line without a
   condition last.
   Lines can't be moved. To put one last: "#3" (Cut) on it, then "#4" (Paste) on Root. Its replies come along.
   Greeting someone differently the second time: the default line gets an Actions Taken script that sets a local int on GetPCSpeaker(),
   and a line above it has a condition that reads it.
5. Save with right_click_command "#8" (Ctrl+S does not work there), type the name (at most 16 characters), Save, then
   `press_button` Done.
6. Attach it: the creature's Properties > Basic > Conversation, `set_field` "cbConversation". A creature that is
   hostile to players doesn't talk. Its OnConversation script must be the standard one, or call BeginConversation().
7. Check: `read_fields` "NAME.dlg", and the creature's Conversation field in the area's .git.

## Journal
`choose_menu` "journal editor". Select Root, press the Add icon at the left, and give the category a Name and a Tag. Select the category
and add entries: a number (ID), the text, and Finish Category on the last. OK closes and keeps. In scripts:
AddJournalQuestEntry("tag", number, oPC). Check `read_fields` "module.jrl".

## Factions
`choose_menu` "faction editor" > Add Faction: name, parent (it copies the parent's feelings), OK. Creatures are put in it through
Properties > Advanced > Faction. In an old module the next save may rewrite many blueprints in today's format: that is
normal, their factions stay the same. Check `read_fields` "repute.fac".
