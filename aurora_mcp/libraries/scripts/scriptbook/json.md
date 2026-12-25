# json
version: NWN:EE
sure: compiled
words: json array object list data structure values
related: JsonArray, JsonObject, JsonObjectSet, JsonArrayInsert, JsonDump
sources: nwscript.nss

## Does
JSON values are copies. The functions that change one return the changed copy.

## Use
Lists and records, which NWScript has no arrays for.

## Pitfalls
- Assign the result back: a = JsonArrayInsert(a, v);
- A wrong kind gives json null: check with JsonGetError.

## Example
```nss
void main()
{
    json jList = JsonArray();
    jList = JsonArrayInsert(jList, JsonString("rat"));
    WriteTimestampedLogEntry(JsonDump(jList));
}
```

## Check
on: statement
find: (?:JsonObjectSet|JsonObjectDel|JsonArrayInsert|JsonArraySet|JsonArrayDel)\(.*\)$
hint: this returns a changed copy that is thrown away. Assign it back to the variable
bad: void main() { json a = JsonArray(); JsonArrayInsert(a, JsonInt(1)); }
good: void main() { json a = JsonArray(); a = JsonArrayInsert(a, JsonInt(1)); }
