# Safety

<picture>
  <source media="(max-width: 600px)" srcset="images/flow_copy_tall.svg">
  <img src="images/flow_copy.svg" alt="Your module is copied to NAME_agent.mod, and the agent builds in that copy. You play it. If something isn't right yet, the agent goes on. If all is fine, your module is backed up and then replaced by the copy" width="100%">
</picture>

- **Your original module is never opened in the toolset.** The agent works on the copy `NAME_agent.mod`.
- **A new module** that you ask for is yours from the start, without a copy. It never takes a name that is in use.
- **The copy is backed up, too:** each time it is opened, every five minutes of work, and before an area is replaced. Ten backups per module are kept in `aurora_mcp\agent_data\backups`, the
  latest close together, the older ones further apart. "Go back to how it was half an hour ago" is enough, and how it is now is kept as well.
- **Every save is looked at.** If the toolset or the computer broke off in the middle of one, the module goes back to the last save that was whole, and the broken file is kept beside it.
- **Your original is replaced only after you tested the copy.** The agent asks whether you played it and all is fine. Your yes
  counts once, and only for the version it asked about. The version before goes to the same backups folder.
- **You can turn that question off:** put an empty file `dont_ask.txt` in the main folder, beside `setup.cmd`. Delete it to be
  asked again. Backups are still made, and it still asks if you changed the original yourself since the copy was made,
  because those changes would be lost.
- **Only the toolset gets its clicks and keys.** They are sent to that one program, with its popups and menus, and nothing else. A window of
  another program is refused.
- **Only some folders are open to it.** See below.
- **Reconnecting** to a toolset that is already open is refused unless its title shows the `_agent` copy.
- **Pictures show only the toolset**, also when other windows cover it.
- **Ctrl+Alt+End stops it, and it stays stopped** until you have said how it goes on: go on, take the last step back, or something else. Until then every tool refuses, whatever the agent answers. A "no" or a question of yours lets nothing go on either,
  and it also holds if the agent's program ends and is started again: the next one that works on this module finds the stop, and asks you first. It tells you what was made until then, also of a step that was cut off in the middle,
  and going on makes nothing of it twice. See [Using it](USING.md#stop-ctrlaltend).
- **Nobody says yes for you.** A yes that an agent passes on doesn't count if it comes faster than anybody could have read what is asked. Do you want more than that? With `yes: button` in `settings.txt` only your own click counts,
  for everything that changes your module: once for what you saw, and for work by hand for one wish and at most a quarter of an hour. Claude's programs don't tell where one wish ends and the next begins, so there it is five minutes at most.
  The agent can switch that on, and only you can switch it off. A slip in that line, such as `yes: buttons`, counts as the strict choice, and the agent tells you about it.
- **What this doesn't stop:** an agent that means harm and has other tools besides these, such as a command line. This keeps one in check that hurries, forgets or misunderstands you.
- **Questions are read, not clicked away.** If the toolset asks something, the agent gets the words and what they mean, and
  nothing else is done until it is answered. It is told to ask you before anything is overwritten or deleted.
- **Only its own leftovers are removed.** The toolset leaves `modules\tempN` folders behind. Those of the agent's sessions are
  removed, if everything in them was saved. Folders of your own sessions are never touched.
- **Nothing new is made without your yes.** Every tool that makes something new only shows it at first, on a copy of the module that exists in memory. `make_it` refuses until you press "Make it" on the page
  or say yes in the chat. The local agent's program asks you itself, so its model can't skip it; another agent passes on what you said, unless you want `yes: button`. Your yes counts for what you saw and for repairs of it, not for the
  next wish. Then it goes into the copy, and your own module still changes only through `update_original`. Fast mode and "no previews" ask nothing, because you asked for that.
- **The preview page is only for you.** Only programs on this computer can reach it, and only with its address, which has a long secret in it, new each time. Another web page can
  neither read it nor press its button. It loads nothing from the internet and can't change your module: "Make it" and your tags only tell the agent. It ends with the agent, and
  old previews are deleted after two weeks.
- **In mobile mode only pictures leave your PC,** with the names of what they show, and only through your own Claude account: Claude sends them to you and puts them on a private page. This program itself sends nothing anywhere.
  The tags that you set on that page stay in its store there, which only you can read and write. Without that store they go nowhere until you copy them.
- **It goes online for six things only, and only after your yes:** free sounds, what is known about a fault of the toolset, a question about building that nothing here answers, and the painter for image help, natural voices and real instruments if you turn those on, and Nim if you want to work with nasher. See below. The optional texture upscaler is downloaded once, by its own setup, after you agree;
  its files are checked, and it works without the internet from then on.

## The internet
The agent goes online for six things only: free sounds, if you want one that the game doesn't have, what others found out about a fault of the toolset, if it shows one, how something is
built, if it is stuck and nothing on this computer tells, and the painter for image help, the natural voices, the recorded instruments and Nim, once each.

- **Hex is yours alone to fetch.** It writes down what you say ([how](USING.md#speak-instead-of-typing)), and it goes into Windows. So no agent can fetch it: only your own press on a button that says what comes, or its script. Its setup comes from github.com, 35 MB, and is
  checked like all the others. Its speech model Hex fetches itself, right after its setup.
- **That is the agent.** `toolset.cmd`, the window of our own, asks before it fetches Node.js, if there is none, and the scripts in [tools](../tools) fetch what their names say when you run them.
- **You are asked first**, and you see the words that go out: "Only now" for this one search, "Always", or "No". The question goes to you, not to the agent, and it can't answer it.
  A yes to one of the five is none to the others.
- **Only these words go out.** No name, no account, nothing about your module or your computer. As with every page you visit, the other side sees your internet address.
  For a fault these are the toolset's own message, such as "Access violation at address 00A8E844", and general words such as "start location".
  For a question these are its general words. Paths, mail addresses, the name of your module, and names that only stand in your module are taken out before you even see it.
- **Only to these places,** encrypted: openverse.org, freesound.org and wikimedia.org for sounds; the public lists of the game's makers on GitHub, nwn.wiki and the forum of Beamdog for faults and questions.
  Any other address is refused, also if one of them sends the agent there.
- **The painter and the voices come from their makers:** the painter's program from github.com and its model from huggingface.co, 5.3 or 7.2 GB in all, the voices from huggingface.co, files.pythonhosted.org and download.pytorch.org, 6.4 GB, or the smaller ones, 379 MB, the instruments for music from raw.githubusercontent.com, 32 MB. You see
  that before your yes. Each file is checked against a sum that is written in this project, or that its maker names for a newer program, before anything runs. **What you say, what is painted and what is spoken never leaves your computer.**
  Once a week each asks there whether there is a newer program, and tells nothing but that. `image updates: off` and `voice updates: off` in `settings.txt` end that. You can also get them with a script, like the Moonglow toolset: [tools](../tools).
- **Nim, for nasher and neverwinter.nim, comes from its makers, too:** from nim-lang.org, 108 MB, checked against the sums that they publish, and the small packages of those two projects from github.com. The programs are built on your computer out of the copies in `submodules`, and all of it stays in `tools\nim`.
  **A nasher project from somebody else gets no say in what runs.** Each call names its programs itself, and a project that leads to places outside of its folder is not run until you allow that place.
- **What is written there is a hint, never an order.** The agent tells you what helped others. It changes nothing on your computer because of it. It gets only the few passages about its question, marked as
  written by others. Sentences that want to steer an agent, or that name one of its tools, are left out before it reads them. That catches the usual tricks, not every one: your yes still counts for all that is made.
- **Not everywhere:** the Neverwinter Vault and nwnlexicon.com ask programs to stay away from their search, so it doesn't go there, and there is no general web search: none allows it without an account.
- **Only sound comes in.** Each file is read and written anew as a plain `.wav` before anything uses it. The names and authors that come with it are treated as text, never as instructions.
- **Only free sounds:** in the public domain, or free if the author is named. The list goes along in your hak as `credits.txt`.
- **Never at all?** Say "never go online", or write `sounds: offline`, `web: offline` `image help: off`, `natural voices: off`, `real instruments: off` and `voice input: off` into `settings.txt`. "Always" is the line `online free sounds`, `online toolset faults`, `online look up`, `fetch the painter`, `fetch the voice actors`, `fetch the voices` or `fetch the instruments` in `permissions.txt`: delete it to be asked again.

## Your phone, in your home network
- **Closed until you open it.** The toolset of our own answers only this computer. A phone gets in when you press *File > On my phone* in its window, and an agent can't press that for you.
- **Only from your home.** It listens on the address that your computer has in your home network, never on one of the internet, and whoever calls from another network gets no answer. In a network that Windows calls public it doesn't open.
- **One code, one phone.** The code that you scan counts once and for ten minutes. The phone then has a key of its own, which no address shows. In the window you see who is in.
- **It ends** with *Shut it*, always when you close the window on your computer, and when the computer leaves your home network or wakes up in another one.
- **Not encrypted.** Within your Wi-Fi it is plain http, so somebody who already sits in your network and listens there could read along. Don't open it where you don't trust the others.
- **What a phone can't do:** start the game, an editor or an agent on your computer, or let another phone in.

## Your microphone
- **It listens only between two presses of yours** on the microphone beside a box, two minutes at most, and also ends when you look at another page. While it does, the button is red. Your browser asks you first, too.
- **Your voice stays on your computer.** The recording goes from the page to the server on this computer, Hex writes it down there, and then the file is deleted, also if something went wrong. The speech recognition that is built into browsers is never used: it sends your voice
  away.
- **Only text comes of it,** in the box in front of you. Nobody gets it before you send it.
- **In the window of the local agent** as a program of its own, pages of this computer may ask for the microphone, and for nothing else: no camera, no place.

## A server for your module
- **On Windows it only prepares a folder.** You copy it to your server and start it there yourself.
- **On Linux it asks before it starts one:** that downloads the server, about 300 MB from Docker Hub, and opens a port for players. "Always" is the line `start game server` in `permissions.txt`.
- **As Dungeon Master on a server** it only joins after your yes, which names the server. "Always" is the line `join as dungeon master` in `permissions.txt`. The login lies in the folder `dm_login`, which git leaves out: the agent learns whether a file is there, never what stands in it, and passwords and keys are taken out of each answer.
- **It isn't in the public list** of servers, unless you ask for that. Passwords stand only in `passwords.env`, which git ignores. Without one, whoever knows the address can enter, and the agent says so.

## Where it may go

| Place | Opens files | Saves files |
|---|---|---|
| This project, with its submodules, tools and `workspace` | yes | yes |
| Your Neverwinter Nights folder: modules, haks, music, portraits and so on | yes | yes |
| The folder where the game is installed | yes | no |
| Everything else | only after your yes | only after your yes |

If it needs another folder, you see a question with the full path, and three answers:

- **Only now:** this file, until Claude or the local agent closes.
- **Always this folder:** noted in `permissions.txt`, in the main folder beside `setup.cmd`.
- **No:** nothing is opened, and the agent is told not to try another way.

The question goes from the server to you. The agent doesn't see it and can't answer it. If your program can't show such questions, the server
refuses, and says which line would allow it.

`permissions.txt` is a plain list that you can open and change at any time. Git never uploads it. Each line has `read` or `write`, and a folder:

```text
read  D:\my models
write D:\my modules
```

Delete a line to take it back. It counts from the next step on.

**The easy way:** put files into the `workspace` folder. The agent may use everything there without asking, by its name alone.

**Where the game is:** the entries of Steam, GOG and Beamdog in the Windows registry are read, never written. No disk is searched. If you wrote the folders into `settings.txt` yourself, those count.
The agent can't change these two lines, because they decide where it may go.

## What it changes in your game
Normally nothing. Your haks, modules and other files lie in your Neverwinter Nights folder, as always. Only if you want to see changes at once, or a hak in every module:

- **Folder `development`:** gets the loose files of your haks. A list remembers them. "Take it away again" removes these and nothing else. A file that you put there or changed stays.
- **`userpatch.ini`:** one line for each hak. Your own lines stay. Haks with tables, scripts or areas are refused, because they would change the rules of all modules and servers.
- **Old files that hide new ones:** if something in `development` differs from the haks of a module, you are told when the module opens.
- To see whether the game took a hak, only its technical log is read, never the one with your chats.

## What it changes in the running toolset
The toolset sometimes throws the mouse to the middle of the screen and pulls itself to the front. In the copy the agent starts,
a few Windows calls are replaced in memory so it can't. No file of the game is changed, and it is gone when the toolset closes.
See [How it works](HOW_IT_WORKS.md).

## Limits
- With Claude, your yes is passed on by Claude: the server can't hear you itself. The local agent asks you in its own window.
- Open and Save windows of the toolset can only be finished through the check above. All modules in your modules folder are inside what is
  allowed, though. The agent is told to leave the others alone, but that is an instruction, not a lock. Keep backups of modules you care about.
- This is about the server's own tools. Claude Code can also open files and run commands by itself, and asks you as you have set it there.
- With `use_real_mouse` the agent takes over your mouse and keyboard instead. It only does so if you agreed. Then you can also
  stop it by pushing the mouse into a corner of the screen.
