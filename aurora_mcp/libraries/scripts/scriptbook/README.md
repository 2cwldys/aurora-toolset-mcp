# The script notes

Our own notes on writing scripts for Neverwinter Nights: Enhanced Edition, one file for each topic or function. Claude and the local agent find them with
`search_scripts(text, where="functions")`, together with the signature from the game's own `nwscript.nss`. After a script compiles, their checks give short hints about it.

## The form

A file is named like its first line (`AssignCommand.md`, `waypoints.md`). Short and plain: a small model reads it.

````markdown
# name
version: NWN:EE
sure: compiled
words: what somebody would ask for, in everyday words
related: FunctionOne, FunctionTwo, another-note
sources: nwscript.nss, game script nw_c2_default9, https://...

## Does
What it does, in your own words. At most 400 letters.

## Use
When to use it.

## Not
When not to. Only if there is something to say.

## Pitfalls
- What goes wrong, the most likely first. The first two are in the short answer.

## Example
```nss
void main()
{
}
```

## Check
on: call
find: a regular expression
unless: (only if needed) a regular expression that, found anywhere in the script, silences the check
hint: what to tell the writer
bad: one line of code that must be found
good: one line of code that must not
````

- `sure` is `compiled` (the example compiles), `seen in the game` (somebody watched it work) or `only read`. Say what is true.
- `sources`: links, `nwscript.nss` (the game's own comments) or `game script NAME`.
- A check is only for what the code shows **for certain**: a wrong hint is worse than none. `on: call` matches one call at a time, with the calls inside it emptied
  and no space after commas (`ApplyEffectToObject(DURATION_TYPE_TEMPORARY,EffectHaste(),oPC)`); `on: statement` matches one whole statement in the same shape;
  `on: script` searches all of the code. Comments and the contents of strings are removed first. `find` matches from the start of a call or statement.

## Adding or correcting a note

1. Edit or add one file here, and send it as a pull request. One note for each pull request is easy to review.
2. Facts may be learned anywhere. Sentences and examples are your own: nothing copied, and nothing reworded sentence by sentence, unless its license allows that and
   the file says whose it is. Don't paste signatures or comments of `nwscript.nss`: they belong to the game and are read on the user's computer.
3. No names, texts or paths from your own module.
4. `runtime\python.exe aurora_mcp\libraries\scripts\test_scriptbook.py` (also part of `test.cmd`) checks the form, the checks and, where the game is installed, every name and example. GitHub runs it on each pull request.

What an agent learns while you work stays on your computer (`aurora_mcp/agent_data/scriptbook`). Ask it to make a contribution of a note: it shows you all of it, and
you send it yourself. Nothing is sent by itself.
