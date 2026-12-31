# What you can fetch besides

You don't need any of this. The Aurora toolset MCP works as it is. These seven things of other people make it better at something, and each is one yes away.

| | What it does for you | Get it with | Download | Made by |
|---|---|---|---|---|
| 🎨 **The painter** | Paints pictures from your words before something is modeled. You take the one you like, and your agent builds after it | `install_pictures.cmd` | 7.2 GB, or 5.3 GB for a graphics card with less than 10 GB | [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) (MIT) with the model FLUX.2 \[klein\] 4B (Apache 2.0) |
| 🗣️ **Natural voices** | The people of your module speak their conversations, each with a voice, an accent and moods of their own, in English. Everybody keeps theirs | `install_voices.cmd` | 6.4 GB for a graphics card of NVIDIA with at least 6 GB, else smaller ones of 379 MB | [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (Apache 2.0) with PyTorch (BSD) and transformers (Apache 2.0). The smaller ones: [Kokoro-82M](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX) (Apache 2.0), with onnxruntime (MIT), numpy (BSD) and espeak-ng (GPLv3) |
| 🎻 **Real instruments** | Music that is made from your words is played by recorded instruments: a fiddle, a harp, horns, an organ. Without them it is computed | `install_instruments.cmd` | 32 MB | [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) by [S. Christian Collins](http://www.schristiancollins.com) (his own licence: free for any music, private or commercial) |
| 🌙 **Moonglow** | A second toolset looks over your module and names what is missing or can't be right, without opening a window. Say *"check it with Moonglow"*, or `install_moonglow.cmd --try "MY MODULE"` | `install_moonglow.cmd` | 63 MB | [Moonglow toolset](https://github.com/jadzziaa/moonglow-toolset) (GPLv3) |
| 🎙️ **Hex** | Speak where you would type: press the microphone beside a box, and what you say stands there as text. You read it, change it and send it yourself | `install_hex.cmd` | 35 MB, and its speech model, for English 731 MB, which it fetches itself right after its setup | [Hex](https://github.com/anomalyco/hex) by anomalyco (MIT) |
| 👑 **Nim** | Builds two projects for people who work with teams and git: [nasher](https://github.com/squattingmonk/nasher), which makes a module out of a folder of text files, and the programs of [neverwinter.nim](https://github.com/niv/neverwinter.nim), which read and write the files of the game. Both are built from the copies in [submodules](../submodules), so an update of theirs is an update here | `install_nim.cmd` | 108 MB, and a few small packages. The build takes some minutes | [Nim](https://nim-lang.org) (MIT) with the C compiler [MinGW-w64](https://www.mingw-w64.org) (GPLv3, with an exception for what it builds) |
| 🪟 **Node.js** | Runs the window of our own toolset, `toolset.cmd`. Only for a computer that has no Node.js 22 or newer: `toolset.cmd` asks for it by itself then | `install_node.cmd` | 36 MB | [Node.js](https://nodejs.org) (MIT) |

## Three ways to get one

1. **Just say so.** Turn on *Image help*, *Natural voices* or *Real instruments* on the preview page, or tell your agent. It names the size, asks once, and fetches the program while you go on talking. *Voice input* stands there, too; for that one only you press the button, not your agent.
2. **Double-click its script** in this folder (two are in `local_agent`, too: `setup_stable_diffusion.cmd` for the painter, `setup_hex.cmd` for Hex). It names the size and where it comes from, asks once, then downloads. What was cut off goes on where it was.
3. **On Linux** run the script with the same name and `.sh`, or `linux/aurora.sh extras actors`. They work through Wine, and nobody has tried that on a real Linux desktop yet: [tell us how it went](https://github.com/2cwldys/aurora-toolset-mcp/issues). Hex is an exception: there you install it as [its page](https://github.com/anomalyco/hex#downloads) says, and it is found by itself. Nim is the other one: there it comes from your package manager or from [choosenim](https://github.com/nim-lang/choosenim).

Each script knows the same words:

| | |
|---|---|
| `install_voices.cmd --yes` | downloads without asking |
| `install_voices.cmd --try "Welcome, traveler!"` | uses it once, to see whether it works. The painter paints these words, the instruments play a tune of them, Moonglow checks the module that you name, Hex writes down a recording that you name, and Nim starts the program that you name: `install_nim.cmd --try "nasher --version"` |
| `install_voices.cmd --newer` | looks for a newer program now. Nim, nasher and neverwinter.nim get theirs with an update of this project |
| `install_voices.cmd --remove` | asks once, then deletes all of it. For Hex it says where Windows does that |

`runtime\python.exe tools\extras.py` shows which of them you have.

## What happens to your computer

- **Everything stays in this folder:** `tools\pictures`, `tools\actors`, `tools\voices`, `tools\instruments`, `tools\moonglow`, `tools\node`. Nothing is installed into Windows, and to be rid of one you can also just delete its folder.
- **Hex is the one exception.** Its key works in every box of every program, so its own setup puts it into Windows. That setup opens after your yes, you go through it yourself, and *Settings > Apps* takes Hex away again.
- **Nothing you write, say or build leaves your computer.** All of them work here, without an account and, once they are here, without the internet.
- **You get exactly the files that were tried.** The list beside each program (`extra_voices.json`) has the address, the size and the checksum of every file, and one that differs is thrown away.
- **They stay up to date by themselves.** Once a week, while they are in use, the painter and the smaller voices look for a newer program; Moonglow and the instruments do it with `--newer`, Hex gets its own newer setup with `--newer`, and Node.js and the large voices stay as they are until an update of this project. The new one has to do the same work beside the old one first, and it only takes over if it does that as well and not much slower. Tunes that you have stay as they are. The models change only with an update of this project: with another one everybody in your module would suddenly sound different. To stop that: *"no image updates"*, *"no voice updates"*.
- **They wait for you.** The painter and the large voices never work beside a game, and all of them stand in the same line as everything else that is heavy, so your computer stays quick.

**Windows says that access is denied?** Then something on your computer holds the program back, mostly the virus scanner, because hardly anybody has the file yet. Look there for a message and allow it if you trust its makers. Nothing here works around your virus scanner.

## For agents

Claude and the local agents use them in the same way, and none of them starts a script for it. A page of the wiki with pictures explains them: [Things to fetch besides](../aurora_mcp/study/extras.md).

| | Turn it on after the user's yes | Then |
|---|---|---|
| Painter | `prefer("image help", "on")` | `imagine("a dwarven war hammer with glowing runes")`, see `guide("pictures")` |
| Voices | `prefer("natural voices", "on")` | `give_voice("the innkeeper")`, see `guide("speech")` |
| Instruments | `prefer("real instruments", "on")` | `make_music("a merry dance with a fiddle")`, see `guide("music")` |
| Moonglow | the user starts its script | `triage()` asks it by itself |
| Hex | the user presses the microphone beside a box, or starts its script. `prefer("voice input", "on")` only keeps the wish | nothing to do: what they say comes to you as if they had typed it |
| Node.js | nothing to do: `toolset.cmd` asks the user | the user works in our own toolset |

- **Offer it where it helps**, once: the preview page does that by itself with a small card. After *Don't ask again* it is off, and you don't bring it up.
- **It isn't here yet?** The first call fetches it and says how far it is. Go on with something else and call again in a few minutes. Don't wait in a loop.
- **It doesn't work?** The answer says why. Tell the user in one sentence and go on without it: everything can be built without them.

## What the licence of the instruments says

You may use GeneralUser GS without restriction for your own music, private or commercial, so a module that plays such a tune may be sold or given away as you like. Its author also says that he can't be fully sure where every
single recording came from; nobody has complained since the year 2000. The script shows the whole licence before it asks, and it lies beside the file. He asks that websites link to [his page](http://www.schristiancollins.com)
and not to the file itself.

## To add another one

Two files make an extra, and nothing else has to know about it: `extra_NAME.json` with what is fetched, and `extra_NAME.py` with a class that says what it is made of, whether it suits this computer, how it is tried, and what it can do. `extras.py` brings the rest: asking, downloading, checking, trying a newer one, removing. A library then uses it with [`fetching.py`](../aurora_mcp/fetching.py). `test_extras.py` names what is still missing. The parts of each are explained in [docs/ENGINE.md](../docs/ENGINE.md).
