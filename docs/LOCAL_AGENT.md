# The local agent

Talk to a model that runs **on your own computer**, and it builds in the toolset with the same tools Claude uses. There is no
account and no usage limit. It is a smaller model than Claude, so give it smaller tasks and check its work.

> [!NOTE]
> The two smaller models have built in the real toolset here. They were tried on short jobs, not on whole modules.

## Install
1. Run `window.cmd` in the project folder.
2. The first time it looks at your graphics card, advises a model and asks once. Then it downloads it. You can stop that: next time it goes on where it stopped.
3. Say what you want.

Do you prefer a console? In the folder `local_agent`, `install_agent.cmd` gets the model and `agent.cmd` is the same talk.

**It is self-contained.** It gets [Ollama](https://ollama.com), the program that runs the model, as a private copy. Ollama (1.8 GB
to download) and the model go into `local_agent\ollama`. Nothing is installed into Windows, and Ollama only runs
while the agent does. Once it is there it needs no internet, and you can copy the whole project folder to another computer.

| | |
|---|---|
| `install_agent.cmd --yes` | Doesn't ask, and takes the advised model |
| `install_agent.cmd --model NAME` | Another model from ollama.com that can use tools; it should also be able to see pictures |
| `install_agent.cmd --remove` | Deletes Ollama and its models |
| `setup_ollama.cmd` | Gets only Ollama, without a model |
| `setup_stable_diffusion.cmd` | Gets Stable Diffusion onto your computer, the painter for [image help](#image-help-pictures-before-models). The local agent and Claude share it |
| `setup_hex.cmd` | Gets Hex, with which you [speak instead of typing](#speak-to-it) |

| Graphics memory | Model | Download | Good for |
|---|---|---|---|
| 4 to 8 GB | `qwen3.5:4b` | 3.3 GB | Clear tasks. Needs about 5 GB, so it is slower on a 4 GB card |
| 12 to 16 GB | `qwen3.5:9b` | 6.6 GB | The usual choice |
| 24 GB or more | `qwen3.8:27b` | 18 GB | Longer tasks; not tried here yet |

**How they were chosen:** each got the same kind of job on an RTX 5060 Ti with 16 GB: open a module and place a building, and while it works,
change an area setting and place an object next to something.

| Model | Result |
|---|---|
| `qwen3.5:9b` | All three right, in 57 seconds |
| `qwen3.5:4b` | All three right, in 53 seconds; earlier tries had a wrong spot |
| `qwen3.5:2b` | Placed the wrong things |
| `gemma4:12b-it-qat` | Wrote a call that could not be read; several detours |
| `gemma4:26b-a4b-it-qat` | Too large for 16 GB: not loaded after almost three minutes |

**People and things from a sentence:** `qwen3.5:4b` got these five wishes at once and did all of them right, in 214 seconds: open a module; a red skinned tiefling blackguard
in black armor with a purplish red glowing axe at a certain spot; two dwarf guards with red beards and red cloaks next to him; white hair for the tiefling; a big oak
table with four chairs around it.

With less memory it still runs, but slowly. NVIDIA cards are recognized, and AMD Radeon RX and Pro cards too, though AMD is untried.
Change the size with a click on the model's name in the window, or with `agent.cmd --setup`.

## The window
`window.cmd` opens the local agent in a window of its own: your talk with it, and beside it the living preview.

- **Questions are buttons.** "Shall I make it as the preview shows it?" has a yes and a no, and you can write what should be different instead.
- **You see what it does.** Each step stands there with its time. A click on it shows what the tool answered. When a wish is done, its steps become one line.
- **At the left** are your wishes in this talk, what you said about your whole world, your modules, earlier talks to go on with, and your own scripts. A click opens a module, or takes a line about your world so that you can say it in another way.
- **At the top** you see the open module, the model, and how full the memory of your graphics card is. A click on the model lets you choose another one.
- **Write at any time.** Esc stops it. Closing the window stops it, too, and ends the model.

**Make it a program.** At first the window is one of Edge or Chrome, without their bars. A click at the lower left gets [Electron](https://www.electronjs.org), 159 MB, once.
Then the window is a program of its own: it needs no browser, and its button in the taskbar lights up when a question waits for you or a wish is done.
Electron goes into the folder `window/electron`. Nothing is installed into Windows, and deleting that folder brings the browser back.

Only your computer reaches this page: it has a port of its own and a secret in its address, and loads nothing from the internet. The program can't even show another page.
On Linux: `linux/aurora.sh window` opens it in your browser.

## Talk to it
Type what you want, as you would to Claude. It shows each step while it works.

```text
❯ Add a goblin camp north of the pond
● I'll open the module and look at the meadow first.
  › Opens the module test
  › Brings goblinmeadow into view
❯ make it three tents, not two
  Noted, for the next step.
```

**You can type at any time,** also several wishes, one after the other. Your words come first: it drops the steps it had planned but
not begun, and plans anew with what you said. When it thinks it is finished, the program compares your wishes with the steps that
really ran, and sends it back for what is missing.

**Of a long wish the program does the most itself.** The libraries know many calls from your words alone: which place, who comes and what they do, what lies where. For a wish of 30 words or more the program makes these, one after
another, all in one preview and for one yes. The model gets only what is left.

**If the model makes a slip, you won't notice.** Small models sometimes write a step with a word missing, and Ollama then refuses the whole answer. The agent reads from the model's own
words what it meant, and goes on. If nobody can read it, the model writes it again. What you asked for is never dropped.

**A window of the toolset that asks something stops nothing.** The program puts the question to the model at once, by itself and with the window's own buttons as the only answers, presses the button and lets the job
go on. If something could be deleted or overwritten, it asks you.

**It looks at its own work.** When a new place is all shown, the program takes two pictures of it through the previewer: what a player sees who comes in, and the middle of what goes on there. The model compares them
with your wish and mends at most three things, before you are asked. Nothing opens for that. With `AURORA_LOOK=off` in the environment it doesn't look.

**It can use everything that Claude can.** About 30 tools are always in front of it, so a small model isn't buried in them. The others open by themselves when your words or an answer need them.

**A slow model waits while you type,** so it doesn't build on what you are about to change. After 20 seconds without a key it goes on.
A quick one, under 4 seconds an answer, just keeps working.

**See it first:** what is new appears in your browser before anything is made, all of your wish together. Then the program asks once: "Shall I make it as the preview shows it?" Say yes, there or here,
and it is made. Say what should be different, and only that changes. "Forget it" drops it. Without your yes nothing is made, whatever the model believes. Put numbered tags on the page and say "make my 2nd tag darker": it knows what you mean. More in
[Using it](USING.md#see-it-before-it-is-made).

**Pictures first:** turn on *image help*, and before something gets a look of its own you see some pictures of it and take one. See [below](#image-help-pictures-before-models).

**Fast mode:** say "quickly", "fast mode" or "autopilot" in your request, or type `/fast` before it. The program itself listens for these words, so it works
with every model. In one try the 4B opened a module, raised a hill, led a road up to it and placed two things in 27 seconds, against 44 at the
normal pace. The model thinks as long as before; only the toolset gets quicker.
What the model asks for in one answer is done together then, with one import and one save ([Speed](SPEED.md)).

**Mobile mode:** say "I'm on my phone" or "mobile mode", and "I'm back" later. The program hears that, too. After each change the window says where the picture of it is, in `workspace\phone`.
It sends nothing anywhere. Did you set tags on the page for the phone? Press "Copy for the chat" there and paste the line here: the program reads it, and the model hears what each tag stands on. More in [Using it](USING.md#mobile-mode).

**You stopped it?** Then it asks: go on, take the last step back, or what shall be different? The program hears your answer itself, and its model can't answer for you. "Take it back" is done at once, before the model says anything.
"No", "wait" or a question lets nothing go on: the model answers you, and it is asked again. What you had typed before you stopped it is no answer to it, but a wish for later. Do you quit in between, the next start finds the stop and asks you first. Only a line that says how it goes on ends it.

**It saves often:** after each job, and by itself every two minutes between steps.

| | |
|---|---|
| `Esc` | Stops the current job, and asks how it goes on: *Go on*, *Take the last step back*, or what you write |
| `Ctrl+Alt+End` | The same, from any program and in the middle of a step |
| `/new` | Starts a new talk |
| `/resume` | Goes on with the last one, also days later |
| `/forget` | Deletes all saved talks |
| `/fast` | Your next request runs in fast mode |
| `/think` | Lets it think before each step: slower, but better for hard tasks. Again turns it off |
| `/mend` | Looks for the fault in the tools behind the last call that failed, see [below](#it-mends-its-own-tools) |
| `/mend Human woman` | The last call went through, but its answer is wrong: it should have said these words |
| `/model`, `/help`, `/quit` | |

After a stop, just type how to go on.

**Leave its window open.** The model is loaded once, when you start it, and stays in the graphics card's memory until you type `/quit`.
On an RTX 5060 Ti the start takes about 15 seconds, and each step then about one second plus the time the toolset needs.

## Speak to it
**In its window** a microphone stands beside the box. Press it, say what you want, and press it once more: your words stand in the box, you read them and send them. While you speak, the agent waits before its next step, as it does while you type.

**In the terminal** the key of Hex does the same: hold it and speak, and your words land in the line that you are typing. Enter sends it. One line at the start says so, once Hex is there. Both work while the agent is building.

[Hex](https://github.com/anomalyco/hex) (MIT) writes down what you say, on your computer. It isn't here at first:

| | |
|---|---|
| `/speak` | says what would be fetched and how large it is, or, once Hex is there, how it works |
| `/speak yes` | fetches it, 35 MB. Its own setup opens, and you go through it |
| `/speak remove` | takes Hex away again. It says first what happens, and `/speak remove yes` opens the uninstaller of Hex |
| `/speak off`, `/speak on` | nobody speaks of it again, and back |
| `setup_hex.cmd` | the same without the agent. `setup_hex.cmd --try D:\hello.wav` writes down a recording of yours |

What to do if no words come: [Speak instead of typing](../aurora_mcp/study/speak.md#when-it-goes-wrong).

## Image help: pictures before models
A name says little about a look. With image help on, your agent paints a few pictures of *"a dwarven war hammer with glowing blue runes"* first. You take the one you like, or say what shall be different about it, as often as you want. Then it
builds after that picture. Claude and the local agent share it.

<div align="center">
<img src="images/imagine_change.webp" alt="The preview page with three painted hammers side by side. The first is called: as it was. On the other two the head is bigger and the handle longer. Below each two buttons: Take this one, and Change this one" width="85%">
</div>

**It is off until you turn it on.** The preview page asks once in a talk, in a small card: *Yes, paint some*, *Not now* or *Don't ask again*. Changed your mind?

- The switch **Image help** stays at the top of the preview page, also after a no.
- Or say "turn image help on", or "off".
- Or write `image help: on` into `settings.txt`, beside `setup.cmd`.

**The painter runs on your computer, too.** It is [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) with the model FLUX.2 klein 4B, both free to use. Your words and the pictures never leave your computer.
The first time your agent says how large the download is and asks. It goes into `tools\pictures`, and nothing is installed into Windows. You can also get it yourself: double-click `setup_stable_diffusion.cmd` here in `local_agent`. `install_pictures.cmd` in
`tools` does the same. What else it can do, such as trying it once or deleting all of it, stands in [tools](../tools).

| Graphics memory | Download |
|---|---|
| 4 to 9 GB | 5.3 GB |
| 10 GB or more | 7.2 GB |

**Nothing has to be hooked up.** The server has a tool for it, `imagine`, and every agent that talks to the server has that tool: the local agent, Claude, and any other program that speaks MCP. The first call after your yes fetches the painter, starts
it, and ends it again when the pictures are there. An agent that can't see pictures reads what is on yours in words: how high it is for its width, how wide each part is, and its colors.

| | What you do | What the agent does |
|---|---|---|
| 1 | Say *"paint me first how it could look: a dwarven war hammer with glowing blue runes"* | `imagine("a dwarven war hammer with glowing blue runes")` |
| 2 | Not quite right? Write *"the runes in red"* and press **Change this one**, or say *"number 2, but the runes in red"* | `imagine(take=2, different="the runes in red")`: exactly that picture is changed |
| 3 | Take one on the page, or say *"the second one"* | `imagine(take=2)`, and it reads what is on it |
| 4 | Look at the model beside the picture, say what shall be different, say yes | `make_thing`: a weapon or a shield is built after that very picture. It shows it, and makes it after your yes |

**Your own picture works, too, also without the painter:** put it into the folder `workspace` and say *"a war hammer like hammer.png"*.

Steps 2 and 3 are done by the agent's program itself, before its model begins to think: *"the second one"* and *"number 2, but with red runes"* need no large model. What isn't plain, such as *"the second or the third?"*, the model asks about.

With more pictures, from the first card on the page to the finished tower: [Pictures before models](../aurora_mcp/libraries/pictures/study/pictures.md).

**The two models never fight for the graphics card.** If the card has room for both, both stay, and the model that talks to you goes on while something is painted. If not, they take turns: the model leaves the card before something is painted, and comes back with its next answer. While another agent on this computer has something painted, it waits.

Nobody has to set that. How much memory a picture of each size needs, and how long it takes, is measured whenever the painter has the card for itself, and remembered in `tools/pictures/notes.json`. The first picture of a size therefore always gets the card alone. Before each one it is looked at how much is free just then, and 3 GB have to be left over, for Windows doesn't give all of the card to programs. If it goes wrong or gets slow all the same, the picture is painted once more alone, and next time they need more room.

**What to expect:** on our card with 16 GB the model `qwen3.5:9b` takes 6 GB, a picture 5 GB, and the screen with all that is open 3 GB. That is too tight, so they take turns there: 17 seconds for a picture, and 12 until the model is back. A smaller model or a card with 20 GB or more has room for both. The memory is read from the driver of an NVIDIA card on Windows. On other computers they take turns, as before.
Nothing is painted while a game runs.

**It keeps itself up to date.** Once a week it looks for a newer painter, tries it beside the old one, and takes it only if it paints as well. `image updates: off` in `settings.txt` leaves it as it is.

## Natural voices
Conversations can be spoken aloud ([how](USING.md#voices)). At first the plain voice of Windows does that. With natural voices on, everybody in your module has a voice of their own, with an accent and a temper, made by [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) from a description.
Claude and the local agent share them, and they speak English.

**They are off until you turn them on,** in the same way as image help: with the card or the switch **Natural voices** on the preview page, with "turn natural voices on", or with `natural voices: on` in `settings.txt`. They are fetched once, 6.4 GB, into
`tools\actors`, by your agent or with `tools\install_voices.cmd`. Without a graphics card of NVIDIA with 6 GB it takes smaller ones instead: [Kokoro](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX), 379 MB, into `tools\voices`.

**They share the graphics card with your model**, just as the painter does: both stay if both have room, else your model leaves while they speak, and comes back by itself with its next question. The first line takes about half a minute, because the voices are loaded first. After that four lines at once, 19 seconds of speech, took 10 seconds on our computer (RTX 5060 Ti).
The smaller ones speak on the processor and leave the card alone.

## Real instruments
Music from your words ([how](USING.md#music-of-your-own)) is computed at first. With the switch **Real instruments** on the preview page, or with "turn real instruments on", recorded ones play it: [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS)
by [S. Christian Collins](http://www.schristiancollins.com), free for any music. They are fetched once, 32 MB, into `tools\instruments`, by your agent or with `tools\install_instruments.cmd`. Claude and the local agent share them, and they use no graphics card.

## As a helper for Claude
The same model can do small jobs for Claude, without credits: guests for a tavern, furniture, names, ideas, searches. It is off until you say so. More in [Using it](USING.md#claude-and-your-local-model-together).
If your local agent is open at the same time, both use one model, so your graphics card holds it only once.

## It mends its own tools
A call failed, and the fault is in the tools and not in your wish? Write `/mend`, or *"fix that in the MCP"*. The program leads through it, and the model only ever writes one function anew:
1. **Played again:** the call that failed is played on paper, in a copy of the project on a branch of its own. If it works there, nothing is changed.
2. **Looked for:** the model reads the message, the line where it broke off with the values there, and the few functions that the fault went through, and gives back one of them, mended. Of a long function it only changes a few lines.
3. **Checked:** the call is played once more. Then come the tests of those who use that function, five files at most: the rest is named to you. Is one red that was green before, all is taken back and it tries again, three times at most.
4. **Shown to you:** you see the lines that changed, and are asked whether they shall become a commit. Nothing is ever pushed, and your server stays as it is until you merge the branch.

- **No error, but the answer is wrong?** You asked for an old woman, and it says *Human man*. Then write what it should have said: `/mend Human woman`. Hundreds of functions take part in such an answer. The program puts those first that
  speak of these words, and the model picks three of them to read. If its change changes nothing, it looks at others.
- **The call becomes a test,** so the same fault can't come back unseen. Its words stand in there, and whoever gets the commit can read them.
- **What guards you stays out of reach:** what it may touch, what needs your yes, and the stop key are never shown to the model. A function that suddenly deletes files, starts programs or goes to the internet is refused before it ran.
- **Not mended?** Then a report lies in `local_agent\agent_data\mending`, with all that was tried, for a larger model or for a person.
- **Needs Git,** and the project as it came from `git clone`. Without the chat: `runtime\python.exe local_agent\mending.py --help`. More in [A local agent that mends its own tools](../aurora_mcp/study/mending.md).

## What it remembers
- **Its talks** are saved in `aurora_mcp\agent_data\talks`, without pictures.
- **A long talk doesn't end.** When it gets too long for the model, the older half becomes a short summary.
- **Notes about the toolset** are shared with Claude.

It cleans up after itself: the last 10 talks are kept, for at most 30 days.

## Limits
- It asks you before it closes the toolset, installs custom content or replaces your own module ([`dont_ask.txt`](SAFETY.md) turns only the last one off). It can never use your real mouse.
- It asks you before it opens a file outside of its own folders, and you answer with a number: 1 only now, 2 always this folder, 3 no. The model can't
  answer that itself. More in [Safety](SAFETY.md).
- The server and the model run on this computer, and what you say stays on it. The install needs the internet. After it, only [a few things](SAFETY.md#the-internet) go online, such as [free sounds](USING.md#sounds) or
  [a question that nothing here answers](USING.md#when-it-is-stuck), and you are asked first.
- Running a model and the game together may be too much for one graphics card.

Settings, as environment variables: `AURORA_MODEL` (another model) and `AURORA_OLLAMA`. Set the second to `http://127.0.0.1:11434` to
use an Ollama you installed yourself, with its models, instead of the private copy. `AURORA_OLLAMA_HOME` is the folder of the private copy, if it shall lie on another drive.
