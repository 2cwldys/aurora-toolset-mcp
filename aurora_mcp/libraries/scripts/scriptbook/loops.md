# loops
version: NWN:EE
sure: compiled
words: for each player all objects in the area inventory iterate while GetFirst GetNext
related: GetFirstPC, GetNextPC, GetFirstObjectInArea, GetNextObjectInArea
sources: nwscript.nss

## Does
Lists are walked with a GetFirst... and then GetNext... while the object is valid.

## Use
All players, all objects of an area or a shape, the items somebody carries.

## Pitfalls
- The GetNext must be at the end of the loop, or it never ends (TOO MANY INSTRUCTIONS).
- Don't nest two walks of the same kind: the inner one loses the outer's place.
- No continue: it would jump over the GetNext.

## Example
```nss
void main()
{
    object oPC = GetFirstPC();
    while (GetIsObjectValid(oPC))
    {
        SendMessageToPC(oPC, "The gates close.");
        oPC = GetNextPC();
    }
}
```

## Check
on: script
find: (?s)\b(\w+)\s*=\s*GetFirst\w+\s*\([^;]*;\s*while\s*\(\s*GetIs\w*Valid\s*\(\s*\1\s*\)\s*\)
unless: \bGetNext\w*\s*\(|\bbreak\b|\breturn\b|\bGetFirst\w+[\s\S]*\bGetFirst\w+
hint: this loop never ends: there is no GetNext... for the next one
bad: void main() { object o = GetFirstPC(); while (GetIsObjectValid(o)) { SendMessageToPC(o, "a"); } }
good: void main() { object o = GetFirstPC(); while (GetIsObjectValid(o)) { o = GetNextPC(); } }
