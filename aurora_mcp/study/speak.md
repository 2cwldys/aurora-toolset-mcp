<!-- study: feature | 🎙️ | Speak instead of typing | Press the microphone, say what you want, read it, and send it yourself | none | speak_preview.webp -->
# Speak instead of typing

A long wish is quicker said than typed. So a microphone stands beside each box in which you say what you want. You press it, you speak, you press it once more, and your words stand in the box.

<div align="center">
<img src="../../docs/images/speak_preview.webp" alt="The preview page with the common room of an inn. In the box at the bottom stands a half written wish, and beside it the microphone is red and shows that two seconds have passed. Above it a line says: It listens. Press the microphone once more when you are done. Esc forgets it" width="90%">
</div>

**You send it, and nobody else.** What you said is text now, like any other: you read it, put a wrong word right, and press Enter. Until then your agent hears nothing of it.

**You can speak while it builds.** The agent works, you say what comes to your mind, and it hears you with its next step, just as if you had typed.

## Say it like this

| You press, or say | What happens |
|---|---|
| **The microphone** beside a box | It listens: the button is red, moves with your voice and counts the seconds |
| **The microphone** once more, or Enter while you are on it | Your words stand in the box, where the cursor was |
| **Esc** | It forgets what you said. Nothing is written down |
| *"a small inn by the river with four tables, and the innkeeper is an old dwarf"* | That is what stands there then. Speak as you would to a person |
| **No, take the microphone away** | It is gone from all pages. The switch **Voice input** at the top of the preview page brings it back |

You find it here:

- **On the preview page:** beside *What should be different?*, beside the words for a tag, and beside a question that you answer in your own words.
- **In [our own toolset](toolset.md):** beside the wish in the palette, and beside each question that is answered in words, such as what is in a new area or how a quest begins. Not beside a name, a tag or a script.
- **In the window of the [local agent](../../docs/LOCAL_AGENT.md#speak-to-it):** beside its box.

<div align="center">
<img src="../../docs/images/speak_question.webp" alt="The question for a new area in our own toolset. Beside the box What is there, in your words, the microphone is red, and below it stands: It listens. A second microphone stands beside Its mood, and none beside Its name" width="70%">
</div>

A phone has no such button: there the microphone is on its own keyboard already.

## Step by step

[Hex](https://github.com/anomalyco/hex) by anomalyco (MIT) writes down what you say. It isn't here at first, and nothing is fetched before you say yes.

**1. You are asked.** As soon as you open our own toolset at its palette, the preview page or the window of the local agent, a card beside the microphone asks once whether you want it, and says what would come. *Not now* is kept: from then on the card comes only when you press the microphone.

<div align="center">
<img src="../../docs/images/speak_offer.webp" alt="A card above the microphone: Speak instead of typing? What you say stands in the box as text. For that Hex is fetched once, 35 MB from github.com, its own setup puts it into Windows, and after that it fetches its speech model, for English 731 MB. Three buttons: Yes, fetch it, Not now, and No, take the microphone away" width="60%">
</div>

**2. Yes, fetch it.** 35 MB come from github.com. Go on with your work meanwhile. Then the setup of Hex opens, and you go through it yourself.

**3. Wait for its speech model,** 731 MB for English. Hex fetches it right after its setup, and beside the box you see how far it is. For other languages you choose another model in Hex.

**4. Press the microphone.** Your browser asks whether the page may hear you. Say yes, speak, and press once more.

You want it before you talk to an agent? Double-click `tools\install_hex.cmd`, or `setup_hex.cmd` in the folder `local_agent`. On Linux you install Hex as [its own page](https://github.com/anomalyco/hex#downloads) says, and it is found by itself.

## Take Hex away again

Nobody has to keep it. You type as before, and you can fetch it again whenever you like.

| Where | What you do |
|---|---|
| On any page | Press the **right** button of your mouse on the microphone, then *Yes, remove Hex* |
| In [our own toolset](toolset.md) | *File > Options > Voice input > Remove Hex* |
| In the window of the local agent, or its terminal | Write `/speak remove` |
| Without any of them | *Settings > Apps > Installed apps > Hex* in Windows, or `tools\install_hex.cmd --remove` in a command line |

<div align="center">
<img src="../../docs/images/speak_remove.webp" alt="A card above the microphone: Remove Hex? Hex writes down what you say, here and in every other program in which you hold its key. Without it you type as before. Its own uninstaller opens, and you go through it. Below it an empty tick: Also delete what it has gathered, 742 MB: its speech model, its settings and its history. Two buttons: Yes, remove Hex, and No, keep it" width="60%">
</div>

- **The uninstaller of Hex itself opens,** and you go through it. If you close it, nothing was changed.
- **What Hex has gathered stays,** unless you set the tick: its speech model, its settings and the history of what you said. If you mean to come back, leave it, and nothing big has to be fetched a second time.
- **You only want the microphones gone?** That is *No, take the microphone away*, or `voice input: off`. Hex stays then, with its key.

## Without the button

While Hex is open, it has a key of its own. Hold it, speak, let go: your words land where the cursor is, in every program. So you can speak to Claude in a terminal, too, or to the local agent, or into a script. Which key it is you see in the settings of Hex, and there you can change it.

The microphone beside the boxes doesn't need that key, and Hex doesn't have to be open for it.

## The names of your world

A speech model has never heard of *Waukeen* or *Tilverton*, so it writes something that sounds alike. Hex has a list for that: *Vocabulary*, in its settings. Say to your agent *"list the names of my people and places, one below the other"*, and put into the list what you say most.
With the model for English that list only counts if *Vocabulary help* is switched on in the part *Labs* of Hex.

## Your voice stays with you

- **It listens only between your two presses,** for two minutes at most, and it stops when you look at another page.
- **Nothing leaves your computer.** The page gives the recording to the server on this computer, Hex writes it down there, and the recording is deleted at once, also if something went wrong.
- **The recognition of your browser is never used.** That one sends your voice to a company.
- **Hex is an own program.** What its key hears never comes to us: it goes from Hex into the box where your cursor is.

It goes into Windows, because its key works everywhere. How it leaves again: [take Hex away again](#take-hex-away-again).

## When it goes wrong

| It happens | Why, and what to do |
|---|---|
| There is no microphone | Somebody pressed *No, take the microphone away*. Turn on the switch **Voice input** at the top of the preview page, or write `voice input: ask` into `settings.txt`. A phone never has one |
| *"Your browser doesn't let this page hear you"* | It asked once, and somebody said no. Press the sign in front of the address and allow the microphone |
| *"No microphone was found"* | Plug it in, or switch it on in Windows: *Settings > Privacy & security > Microphone* |
| *"The microphone was silent"* | The browser listens to another one. Choose the right one in Windows under *Settings > System > Sound*, or in the settings of your browser |
| *"Hex heard no words in that"* | It was too short or too quiet. Say it once more, a little longer |
| *"Hex wrote nothing down: ..."* | Behind it stands what Hex itself says. Mostly its speech model isn't there: open Hex once, and it fetches it |
| *"The setup of Hex was closed, and Hex isn't there"* | Nothing was changed. Press the microphone again when you want it |
| *"Hex is still here: its uninstaller was closed"* | Nothing was changed. Do it once more when you want it gone |
| The words stand there, and some are wrong | Put them right before you send them. If it is always the same name: [the names of your world](#the-names-of-your-world) |
| The key of Hex writes nothing into your terminal | Hex has to be open. Does your terminal paste with Ctrl+V? If not, a click with the right mouse button pastes |

## For agents

| | |
|---|---|
| What they say | comes to you as if they had typed it. You can't tell the two apart, and needn't |
| They ask how they can speak | *"Press the microphone beside the box"*, and in a terminal: *"hold the key of Hex"*. `guide("study speak")` has the rest |
| They were never asked | The page does that by itself, once. Don't ask a second time in the chat. Without any page, `prefer("voice input", "on")` tells you what to say |
| They want it back after a no | `prefer("voice input", "ask")` |
| They never want to be asked | `prefer("voice input", "off")` |
| They want Hex gone from their computer | *"Right-click the microphone and press Yes, remove Hex"*, in a terminal `/speak remove` |

- **Never fetch Hex, never remove it, and never start its script.** It puts itself into Windows, so only the user does that. After `prefer("voice input", "on")` the answer tells you what to say to them.
- **A name that sounds odd** may be one that was heard wrong: *"till verton"* is Tilverton. Look at the names in the module before you ask, and before you make a new place of that name.
- **Ask when a number or a name decides much.** *"Fifteen"* and *"fifty"* sound alike.
- Nothing about the microphone goes through you or the engine: the page, its server and `aurora_mcp/dictation.py` do it, so it works while you work.
