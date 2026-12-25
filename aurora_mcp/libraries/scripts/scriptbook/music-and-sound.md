# music-and-sound
version: NWN:EE
sure: compiled
words: change music ambient sound object play stop battle
related: MusicBackgroundChangeDay, MusicBackgroundChangeNight, MusicBackgroundPlay, SoundObjectPlay, SoundObjectStop
sources: nwscript.nss

## Does
Scripts change an area's background music tracks and start or stop placed sound objects.

## Use
A mood change when something happens: change day and night track, then play.

## Pitfalls
- Change the day and the night track, or it falls back at dusk.
- A sound object is found by tag and must be placed in the area.

## Example
```nss
void main()
{
    object oArea = GetArea(OBJECT_SELF);
    MusicBackgroundStop(oArea);
    MusicBackgroundChangeDay(oArea, 5);
    MusicBackgroundChangeNight(oArea, 5);
    MusicBackgroundPlay(oArea);
    SoundObjectPlay(GetNearestObjectByTag("bell"));
}
```
