# The local agent

Talk to a model that runs **on your own computer**, and it builds in the toolset with the same tools Claude uses. There is no
account and no usage limit. It is a smaller model than Claude, so give it smaller tasks and check its work.

> [!NOTE]
> `qwen3.5:9b` has answered questions here on a 16 GB card. How well each model builds has hardly been tried yet.

## Install
Everything about it is in the folder `local_agent`.

1. Run `install_agent.cmd` there. It looks at your graphics card, advises a model and asks once. If the download is interrupted, run it
   again: it goes on where it stopped.
2. Run `agent.cmd`.

**It is self-contained.** It gets [Ollama](https://ollama.com), the program that runs the model, as a private copy. Ollama (1.8 GB
to download) and the model go into `local_agent\ollama`. Nothing is installed into Windows, and Ollama only runs
while the agent does. Once it is there it needs no internet, and you can copy the whole project folder to another computer.

| | |
|---|---|
| `install_agent.cmd --yes` | Doesn't ask, and takes the advised model |
| `install_agent.cmd --model NAME` | Another model from ollama.com that can use tools; it should also be able to see pictures |
| `install_agent.cmd --remove` | Deletes Ollama and its models |
| `setup_ollama.cmd` | Gets only Ollama, without a model |

| Graphics memory | Model | Download | Good for |
|---|---|---|---|
| 8 GB | `qwen3.5:4b` | 3.3 GB | Single, clear tasks |
| 12 to 16 GB | `qwen3.5:9b` | 6.6 GB | The usual choice |
| 24 GB or more | `qwen3.6:27b` | 18 GB | Longer tasks |

With less memory it still runs, but slowly. NVIDIA cards are recognized, and AMD Radeon RX and Pro cards too, though AMD is untried.
Change the size with `agent.cmd --setup`.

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

**You can type at any time.** It reads that before its next step.

| | |
|---|---|
| `Esc` | Stops the current job |
| `Ctrl+Alt+End` | The same, from any program and in the middle of a step |
| `/new` | Starts a new talk |
| `/resume` | Goes on with the last one, also days later |
| `/forget` | Deletes all saved talks |
| `/think` | Lets it think before each step: slower, but better for hard tasks. Again turns it off |
| `/model`, `/help`, `/quit` | |

After a stop, just type how to go on.

**Leave its window open.** The model is loaded once, when you start it, and stays in the graphics card's memory until you type `/quit`.
On an RTX 5060 Ti the start takes about 15 seconds, and each step then about one second plus the time the toolset needs.

## What it remembers
- **Its talks** are saved in `aurora_mcp\agent_data\talks`, without pictures.
- **A long talk doesn't end.** When it gets too long for the model, the older half becomes a short summary.
- **Notes about the toolset** are shared with Claude.

It cleans up after itself: the last 10 talks are kept, for at most 30 days.

## Limits
- It asks you before it closes the toolset, installs custom content or replaces your own module ([`dont_ask.txt`](SAFETY.md) turns only the last one off). It can never use your real mouse.
- The server and the model run on this computer, and nothing is sent elsewhere. Only the install needs the internet.
- Running a model and the game together may be too much for one graphics card.

Settings, as environment variables: `AURORA_MODEL` (another model) and `AURORA_OLLAMA`. Set the second to `http://127.0.0.1:11434` to
use an Ollama you installed yourself, with its models, instead of the private copy.
