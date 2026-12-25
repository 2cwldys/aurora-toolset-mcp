# custom-tokens
version: NWN:EE
sure: compiled
words: name or number in conversation text CUSTOM token dynamic dialog
related: SetCustomToken
sources: nwscript.nss

## Does
SetCustomToken(1001, "x") makes <CUSTOM1001> in a conversation show x.

## Use
Set it in a condition script of the line above, or in the OnConversation of the speaker.

## Pitfalls
- It is one value for the whole module: in multiplayer set it right before the line is shown.
- Use numbers of your own, well above the low ones that the game's scripts use.

## Example
```nss
int StartingConditional()
{
    SetCustomToken(1001, GetName(GetPCSpeaker()));
    return TRUE;
}
```
