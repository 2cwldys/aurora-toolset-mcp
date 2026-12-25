# random
version: NWN:EE
sure: compiled
words: dice chance roll random number one of several
related: Random, d6, d100
sources: nwscript.nss

## Does
Random(n) gives 0 to n-1. d6(2) rolls two dice of six sides.

## Use
Random lines, loot by chance.

## Pitfalls
- Random(10) never gives 10.
- Each call rolls again: keep the roll in a variable to use it twice.

## Example
```nss
void main()
{
    int nRoll = Random(3);
    if (nRoll == 0)
        SpeakString("Fine day.");
    else if (nRoll == 1)
        SpeakString("Bread is dear.");
    else
        SpeakString("Move along.");
}
```
