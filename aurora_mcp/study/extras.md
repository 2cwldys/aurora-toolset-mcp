<!-- study: feature | 🧰 | Things to fetch besides | A painter, natural voices, a band of real instruments, a second toolset and nasher: work of other people, each one yes away | none | extras_window.webp -->
# Things to fetch besides

You need none of this. The Aurora toolset MCP works as it is. But six things of other people make it better at something, and each of them is one yes away.

| | What it does for you | Download | Whose it is |
|---|---|---|---|
| 🎨 **The painter** | Paints pictures from your words before something is modeled: [Pictures before models](../libraries/pictures/study/pictures.md) | 7.2 GB, or 5.3 GB for a smaller graphics card | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) (MIT) with the model FLUX.2 klein 4B (Apache 2.0) |
| 🗣️ **Natural voices** | Everybody in your module speaks with a voice of their own: [Conversations and voices](talk.md#plain-or-natural) | 6.4 GB for a graphics card of NVIDIA with 6 GB or more, else 379 MB | [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (Apache 2.0) with PyTorch (BSD). The smaller ones: [Kokoro](https://github.com/hexgrad/kokoro) (Apache 2.0) with onnxruntime (MIT), numpy (BSD) and espeak-ng (GPLv3) |
| 🎻 **Real instruments** | Music from your words is played by recorded instruments, and not by computed ones: [Music of its own](../libraries/music/study/music.md) | 32 MB | [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) by [S. Christian Collins](http://www.schristiancollins.com) (his own licence: free for any music, private or commercial) |
| 🎙️ **Hex** | You speak, and it stands in the box as text: [Speak instead of typing](speak.md). It is the only one of these that goes into Windows | 35 MB, and its speech model, 731 MB for English | [Hex](https://github.com/anomalyco/hex) by anomalyco (MIT) |
| 🌙 **Moonglow** | A second toolset looks over a module and names what is missing or can't be right. Its window stays closed | 63 MB | [Moonglow toolset](https://github.com/jadzziaa/moonglow-toolset) by jadzziaa and those who help (GPLv3) |
| 👑 **Nim** | Builds nasher and the programs of neverwinter.nim, for modules in git: [A module as a nasher project](../libraries/nasher/study/nasher.md) | 108 MB, and some minutes to build | [Nim](https://nim-lang.org) (MIT) with the C compiler [MinGW-w64](https://www.mingw-w64.org) (GPLv3, with an exception for what it builds) |

## Say it like this

| You say, or press | What happens |
|---|---|
| **Yes, paint some**, **Yes, fetch them** on the preview page | It is fetched once, while you go on talking, and used from then on |
| *"turn image help on"*, *"turn natural voices on"*, *"turn real instruments on"* | The same, whenever you like |
| *"turn image help off"* | It isn't used any more. What was fetched stays on the disk |
| *"no image updates"*, *"no voice updates"* | It stays as it is and looks for nothing newer |

The page asks by itself, once in a talk, when one of them would help with what you are doing. This is the card for the voices, on a computer that takes the smaller ones:

<div align="center">
<img src="../../docs/images/voices_offer.webp" alt="The preview page with an elf guard, and at its left a small card: Natural voices? The plain voice of this computer speaks here. There are more natural ones, another one for each person, in English. For the first time they are fetched: 379 MB. Three buttons: Yes, fetch them, Not now, Don't ask again. At the top the switches Image help and Natural voices, both off" width="100%">
</div>

**No is no.** After *Don't ask again* nobody asks again. If you want it later after all: its switch stays at the top of the page.

## Step by step

You need no steps: a yes on the page is enough. Do you want it before you talk to an agent, or for a computer that is soon without internet? Then double-click its script in the folder `tools`.

<div align="center">
<img src="../../docs/images/extras_window.webp" alt="The window of install_voices.cmd. It names what it downloads, 379 MB in all, where from and into which folder, and asks: Shall it? After the yes three files are fetched, 17, 13 and 326 MB, and at the end stands: Ready. Say, give the innkeeper a voice, and you hear it before anything is made" width="90%">
</div>

**1. Start it.** `tools\install_pictures.cmd`, `tools\install_voices.cmd`, `tools\install_instruments.cmd`, `tools\install_moonglow.cmd` or `tools\install_nim.cmd`. Whoever sets up the [local agent](../../docs/LOCAL_AGENT.md#image-help-pictures-before-models) finds the painter's in `local_agent`, too: `setup_stable_diffusion.cmd`.

**2. Read what it says, and answer.** How large it is, where it comes from and where it goes. Without a yes nothing is downloaded.

**3. Wait.** Each file is checked, and at the end the program has to work once. Was the connection cut? Start it again, and it goes on where it was.

| Behind the name of each script | |
|---|---|
| `--try "Welcome, traveler!"` | Uses it once. The painter paints these words, the voices speak them, the instruments play a tune of them, and Moonglow looks over the module that you name |
| `--newer` | Looks for a newer one now |
| `--remove` | Asks, and deletes all of it |
| `--yes` | Doesn't ask |

On Linux the scripts end with `.sh`, and `linux/aurora.sh extras actors` does the same. That works through Wine, and nobody has tried it on a real Linux desktop yet: [tell us how it went](https://github.com/2cwldys/aurora-toolset-mcp/issues).

## Let Moonglow look over your module

```
tools\install_moonglow.cmd --try "The Inn"
```

The name is enough if the module lies in your folder `modules`. It is only read, and the answer comes in sentences, what is wrong first:

```
Moonglow read The Inn.mod: 1 fault, 1 hint.
What is wrong:
  - feat.2da, row 1116, FEAT: string 16777238 doesn't exist: the module has no custom talk table ("Bad Strref")
What may be wrong:
  - perin04.utc, /ScriptRested: nw_ch_aca is missing
```

The fault is one: a new feat without its name. The hint is none here, for that script is missing in the game's own example companions, too, and all that happens is that it isn't run. Ask your agent what of it matters.

You needn't type that. Say *"check my module with Moonglow"*, and your agent asks it and tells you what it says beside [its own look](broken.md). In [the window of our own toolset](toolset.md) it is a button.

**It looked over our own work first.** On its first day here Moonglow read 39 modules that were built with this MCP, in ten seconds. 37 of them had no fault. In the robes it noticed something that nobody had seen: some corners of the cloth
hung on five bones, and the game has room for four. Since then no model leaves this workshop with more. Then Moonglow opened a copy of each of the 39, saved it and read it back: nothing in any of them was lost or changed.

## What happens to your computer

- **All of it stays in one folder:** `tools\pictures`, `tools\actors`, `tools\voices`, `tools\instruments` or `tools\moonglow`. Nothing is installed into Windows. Delete the folder, and it is gone. Only Hex is different: [its own page](speak.md) says why.
- **Nothing that you say, write or build leaves your computer.** They need no account, and once they are here no internet either.
- **You get exactly the files that were tried here.** The size and the checksum of each stand beside the script, and a file that differs is thrown away.
- **They are heavy only when it is their turn.** All that is heavy stands in one line, so your computer stays quick. Beside a game nothing is painted.

## Always up to date

Once a week, while they are in use, the painter and the smaller voices look for a newer program. The large voices stay as they are until an update of this project: their parts only work together.

1. It is fetched into a folder of its own, beside the old one.
2. It has to do the same work as the old one: paint a barrel, speak a sentence.
3. Does it do that as well, and not much slower? Then it takes over, and the old one is deleted. If not, the old one stays, and that version isn't tried again.

The **instruments** look for a newer file only when you say so, with `--newer`. A tune that you have stays as it is.

The **models** change only with an update of this project. With another one everybody in your module would suddenly sound different.

Moonglow comes twice: as this program, and as its source in `submodules/moonglow-toolset`, where your agent reads how the game really behaves. A small helper on GitHub looks every day whether its makers have changed something, and offers that as a change of its own. All checks run on it by themselves, and one press on *Merge* takes it in.

## When it goes wrong

| It happens | Why, and what to do |
|---|---|
| *"Windows doesn't let it start"*, *"Access is denied"* | Something on your computer holds the program back, mostly the virus scanner, because hardly anybody has this file yet. Look there for a message, and allow it if you trust its makers. Nothing here works around your virus scanner |
| *"There is no room"* | It needs about twice its size while it is unpacked. Make room, and start it again |
| *"... was damaged on the way"* | The file was deleted. Start it again |
| *"This needs a graphics card with at least 4 GB"* | The painter can't work on this computer. The others can |
| It never asks | A yes or a no was said once. The switch on the page changes it |

## For agents

| | After the user's yes | Then |
|---|---|---|
| Painter | `prefer("image help", "on")` | `imagine("a dwarven war hammer with glowing runes")`, `guide("pictures")` |
| Voices | `prefer("natural voices", "on")` | `give_voice("the innkeeper")`, `guide("speech")` |
| Instruments | `prefer("real instruments", "on")` | `make_music("a merry dance with a fiddle")`, `guide("music")` |
| Hex | Only the user fetches it: they press the microphone beside a box | What they say comes to you as if they had typed it, see [Speak instead of typing](speak.md#for-agents) |
| Moonglow | The user starts `tools\install_moonglow.cmd` | `triage()` asks it by itself and says what it finds, see [Something is broken](broken.md#a-second-opinion). A fault is one; a hint may be the game's own |

- **You never start a script for them.** The first call fetches what is missing and says how far it is. Go on with something else, and call it again after a few minutes. Never wait in a loop.
- **Offer it where it helps, and once:** in your own words, with its size. The page may have asked already, and the answer to your call tells you so.
- **It isn't ready?** The answer says why. Tell the user in one sentence, and go on without it.
- A local agent uses them just like Claude. The painter and the natural voices share the graphics card with its own model: together if there is room for both, else in turns. What each needs is measured on the user's own card, see [The local agent](../../docs/LOCAL_AGENT.md#image-help-pictures-before-models).
- To add another one, two files are enough: [tools](../../tools) and [docs/ENGINE.md](../../docs/ENGINE.md) say how.
