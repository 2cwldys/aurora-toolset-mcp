# language
version: NWN:EE
sure: compiled
words: types compile error arrays float int string syntax basics
related: IntToString, IntToFloat, FloatToInt
sources: nwscript.nss

## Does
NWScript is like C without arrays, bool or pointers. Case matters. A float is written with a point.

## Use
guide('nwscript') has the language and what each compiler error means.

## Pitfalls
- 1 is an int, 1.0 a float: DelayCommand(1.0, ...).
- A string and a number don't add: IntToString(n).
- if (a = b) puts b into a; to compare write ==.
- Declare a function before the line that uses it.

## Example
```nss
void main()
{
    int nGold = 5;
    float fSeconds = IntToFloat(nGold);
    SpeakString("You have " + IntToString(nGold) + " gold.");
    DelayCommand(fSeconds, SpeakString("Still here."));
}
```

## Check
on: script
find: \b(?:if|while)\s*\(\s*[A-Za-z_]\w*\s*=(?!=)\s*(?:-?\d+|[A-Z][A-Z0-9_]+)\b
hint: = puts a value into the variable. To compare write ==
bad: void main() { int n = 2; if (n = 1) return; }
good: void main() { int n = 2; if (n == 1) return; }
