# StartingConditional
version: NWN:EE
sure: compiled
words: text appears when condition dialog branch show line only if
related: GetPCSpeaker, GetLocalInt
sources: nwscript.nss

## Does
A script in Text Appears When. It returns TRUE to show the line, FALSE to skip it. It is int StartingConditional(), not void main().

## Use
A greeting for a second visit, a line only for some classes, a quest state.

## Pitfalls
- It may run often and for lines that are never picked: only look, change nothing.
- Lines are tried from the top: put the line with a condition above the one without.
- A list that differs from player to player needs one line for each row it can have, each with a condition that sets its own token and says FALSE when there is nothing for it.

## Example
```nss
int StartingConditional()
{
    object oPC = GetPCSpeaker();
    return GetLocalInt(oPC, "rats_done") == TRUE;
}
```
