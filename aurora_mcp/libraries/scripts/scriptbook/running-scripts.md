# running-scripts
version: NWN:EE
sure: compiled
words: call another script include library reuse code ExecuteScript
related: ExecuteScript
sources: nwscript.nss, https://github.com/nwnxee/unified/blob/master/NWNXLib/API/API/CVirtualMachine.hpp

## Does
ExecuteScript runs a compiled script at once, with another object as OBJECT_SELF. #include copies the functions of another file into this one.

## Use
Keep a default script running beside your own. Share functions with an include.

## Pitfalls
- An include has no main(), and a script that includes it must be compiled again after it changes.
- A script name that doesn't exist does nothing.
- The game has room for eight scripts that run one inside another. For many systems at one event let one script call each in turn: that needs only two.

## Example
```nss
void main()
{
    ExecuteScript("nw_c2_default5", OBJECT_SELF);
    SpeakString("Ow.");
}
```
