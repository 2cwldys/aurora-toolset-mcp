"""A saved module, looked at from outside: is it whole? Only its file is read, and whoever made it isn't asked. So what was written as files alone (byfiles.py) is checked by somebody else than
who wrote it, on a computer that has neither the Aurora toolset nor anything else that could open it.

    runtime\\python.exe aurora_mcp\\checkup.py MODULE.mod ...     says what is wrong with each

wrong(module) -> [a sentence for each fault]. It looks at

    its parts      each can be read, is of the kind that its ending says, and is there once
    module.ifo     it lists each area that is there and no other, players begin inside of one, its haks are installed
    each area      its three files belong together, it has as many tiles as it is large, each is one of its tileset and fits to its neighbors, all things stand inside of it and nobody in a
                   wall or inside of somebody else, what people wear and hold is whole, and sounds with a spot can come from there
    all pointers   doors to doors, lines of a talk to their answers, palettes to blueprints and back, people to their faction, everything else to scripts, sounds and tables that are there
    all fields     each is of the type that it has in the game's own modules
    all scripts    each is compiled. What their code names isn't looked for: it may ask first whether that is there

What only looks odd is no fault here, such as a door that leads nowhere or an empty chest: verify_transitions, verify_loot and review_area tell that. Of a module whose areas lie in a hak,
as with three of the game's own, it only says that they are missing. Engine."""
import math
import re
import struct
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path[:0] = [str(HOME)]
import find_game  # noqa: E402,F401  (must come before nwn.environ is used)
from nwn import gff  # noqa: E402

import colortext  # noqa: E402
import copies  # noqa: E402
import gameplay  # noqa: E402
import gamesounds  # noqa: E402
import hakbox  # noqa: E402
import module_check  # noqa: E402
import palette  # noqa: E402
import release  # noqa: E402
import rulebook  # noqa: E402
import terrain  # noqa: E402
import tilebook  # noqa: E402
import walk  # noqa: E402
import wavebox  # noqa: E402
import whole  # noqa: E402
from jobs import ENDINGS  # noqa: E402

NO_FILE = re.compile(r"[<>:\"/\\|?*\s]|^$")  # the toolset unpacks a module into a folder, and there no file can be called so
MOST = 6  # so many of a kind are named in one sentence
GFFS = {*release.GFFS, "gic", "utw", "itp", "fac", "jrl"}  # the files that hold fields
TYPES = {name.replace("+", " "): kind for kind, names in {
    gff.Byte: "AnimLoop AnimationState Appearance_Head ArmorPart_Belt ArmorPart_LBicep ArmorPart_LFArm ArmorPart_LFoot ArmorPart_LHand ArmorPart_LShin ArmorPart_LShoul ArmorPart_LThigh ArmorPart_Neck "
        "ArmorPart_Pelvis ArmorPart_RBicep ArmorPart_RFArm ArmorPart_RFoot ArmorPart_RHand ArmorPart_RShin ArmorPart_RShoul ArmorPart_RThigh ArmorPart_Robe ArmorPart_Torso AutoRemoveKey "
        "BlackMarket BodyBag BodyPart_Belt BodyPart_LBicep BodyPart_LFArm BodyPart_LFoot BodyPart_LHand BodyPart_LShin BodyPart_LShoul BodyPart_LThigh BodyPart_Neck BodyPart_Pelvis "
        "BodyPart_RBicep BodyPart_RFArm BodyPart_RHand BodyPart_RShin BodyPart_RShoul BodyPart_RThigh BodyPart_Torso Cha ChanceAppear Charges CloseLockDC Cloth1Color Cloth2Color Color_Hair "
        "Color_Skin Color_Tattoo1 Color_Tattoo2 Con Continuous CostTable Cursed Cursor DayNightCycle Dex DisarmDC Disarmable Dropable Fort Gender GenericType GoodEvil Hardness HasInventory "
        "HasMapNote Identified Infinite Int Interruptable IsChild IsImmortal IsNight IsPC KeyRequired LawfulChaotic Leather1Color Leather2Color LightingScheme LinkedToFlags Lockable Locked "
        "Looping Lootable MapNoteEnabled Metal1Color Metal2Color Mod_DawnHour Mod_DuskHour Mod_IsSaveGame Mod_MinPerHour Mod_StartDay Mod_StartHour Mod_StartMonth Mod_XPScale ModelPart1 "
        "ModelPart2 ModelPart3 MoonFogAmount MoonShadows NaturalAC NoPermDeath NoRest OpenLockDC PaletteID Param1 Param1Value PerceptionRange Pickpocketable PlayInToolset PlayerOnly "
        "PlayerVsPlayer Plot Positional PreventZoomIn Race Random RandomPosition Rank Ref Reset ShadowOpacity SingleSpawn SkyBox SpellCasterLevel SpellFlags SpellMetaMagic StartingPackage Static "
        "Stolen Str SunFogAmount SunShadows Tail Tile_AnimLoop1 Tile_AnimLoop2 Tile_AnimLoop3 Tile_MainLight1 Tile_MainLight2 Tile_SrcLight1 Tile_SrcLight2 Times TrapDetectDC TrapDetectable "
        "TrapDisarmable TrapFlag TrapOneShot TrapType Useable Volume VolumeVrtn Will Wings Wis",
    gff.ResRef: "Area_Name Conversation EndConverAbort EndConversation EquippedRes InventoryRes Mod_Entry_Area Mod_OnAcquirItem Mod_OnActvtItem Mod_OnClientEntr Mod_OnClientLeav Mod_OnCutsnAbort "
        "Mod_OnHeartbeat Mod_OnModLoad Mod_OnModStart Mod_OnPlrChat Mod_OnPlrDeath Mod_OnPlrDying Mod_OnPlrEqItm Mod_OnPlrLvlUp Mod_OnPlrRest Mod_OnPlrUnEqItm Mod_OnSpawnBtnDn Mod_OnUnAqreItem "
        "Mod_OnUsrDefined Mod_StartMovie OnClick OnClosed OnDamaged OnDeath OnDisarm OnEnter OnEntered OnExhausted OnExit OnFailToOpen OnHeartbeat OnInvDisturbed OnLock OnMeleeAttacked OnOpen "
        "OnOpenStore OnSpellCastAt OnStoreClosed OnTrapTriggered OnUnlock OnUsed OnUserDefined RESREF ResRef Script ScriptAttacked ScriptDamaged ScriptDeath ScriptDialogue ScriptDisturbed "
        "ScriptEndRound ScriptHeartbeat ScriptOnBlocked ScriptOnEnter ScriptOnExit ScriptOnNotice ScriptRested ScriptSpawn ScriptSpellAt ScriptUserDefine Sound TemplateResRef Tileset",
    gff.List: "Categories ClassList Creature+List CreatureList Door+List Encounter+List EntriesList EntryList Equip_ItemList Expansion_List FactionList FeatList Geometry ItemList KnownList0 KnownList1 "
        "KnownList2 KnownList3 KnownList4 KnownList5 KnownList6 KnownList7 KnownList8 KnownList9 LIST List MAIN MemorizedList0 MemorizedList1 MemorizedList2 MemorizedList3 MemorizedList4 "
        "MemorizedList5 MemorizedList6 MemorizedList7 MemorizedList8 MemorizedList9 Mod_Area_list Mod_CacheNSSList Mod_CutSceneList Mod_Expan_List Mod_GVar_List Mod_HakList Placeable+List "
        "PropertiesList RepList RepliesList ReplyList SkillList SoundList Sounds SpawnPointList SpecAbilityList StartingList StoreList TemplateList Tile_List TriggerList VarTable WaypointList "
        "WillNotBuy WillOnlyBuy",
    gff.Int: "AmbientSndDay AmbientSndDayVol AmbientSndNight AmbientSndNitVol BM_MarkDown BaseItem CRAdjust ChanceLightning ChanceRain ChanceSnow Class Creator_ID Difficulty DifficultyIndex EnvAudio "
        "Height IdentifyPrice MarkDown MarkUp MaxBuyPrice MaxCreatures ModListenCheck ModSpotCheck Mod_Creator_ID MusicBattle MusicDay MusicDelay MusicNight Phenotype RecCreatures ResetTime "
        "Respawns SpawnOption StoreGold Tile_Height Tile_ID Tile_Orientation WalkRate Width WindPower",
    gff.Dword: "AddCost Animation Cost DecayTime Delay DelayEntry DelayReply Faction FactionID1 FactionID2 FactionParentID FactionRep Flags GeneratedType GenericType_New Hours Index Interval "
        "IntervalVrtn Mod_StartYear Mod_Version MoonAmbientColor MoonDiffuseColor MoonFogColor NumWords QuestEntry STRREF SunAmbientColor SunDiffuseColor SunFogColor Tail_New Version Wings_New "
        "XP",
    gff.Float: "Bearing CR ChallengeRating Elevation FogClipDist HighlightHeight MaxDistance MinDistance Mod_Entry_Dir_X Mod_Entry_Dir_Y Mod_Entry_X Mod_Entry_Y Mod_Entry_Z Orientation PitchVariation "
        "PointX PointY PointZ RandomRangeX RandomRangeY X XOrientation XPosition Y YOrientation YPosition Z ZOrientation ZPosition",
    gff.Word: "Appearance_Type CostValue End Expansion_Pack FactionGlobal FactionID Feat LoadScreenID Picture PortraitId PropertyName Repos_PosX Repos_Posy SoundSetFile Spell StackSize Subtype "
        "TemplateID",
    gff.CExoString: "Comment Comments Deity FACTION FactionName KeyName LinkComment LinkedTo Mod_CustomTlk Mod_Hak Mod_MinGameVer Mod_Tag NAME Quest Speaker Subrace Tag",
    gff.CExoLocString: "DescIdentified Description FirstName LastName LocName LocalizedName MapNote Mod_Description Mod_Name Text",
    gff.Short: "ClassLevel CurrentHP CurrentHitPoints HP HitPoints MaxHitPoints fortbonus refbonus willbonus",
    gff.Struct: "AreaProperties",
    gff.VOID: "Mod_ID",
}.items() for name in names.split()}  # what the game's own modules have, measured in twelve of them. Left out are the seven names that mean something else in another place, such as Type and Value


def wrong(module, game=True):
    """[a sentence for each fault] of a saved module, [] if it is whole. game: also whether each script, sound and row that it names is there. A made-up game has hardly any of them"""
    if broken := copies.flaws(module):  # then nobody can read the rest
        return sorted(broken)
    data, files = Path(module).read_bytes(), {name.lower(): part for name, part in module_check.read_module(module).items()}
    read, out = {}, [*of_its_parts(files, struct.unpack_from("<I", data, 16)[0])]
    for name, part in files.items():
        if name.rpartition(".")[2] in GFFS:
            try:
                read[name] = module_check.load_gff(part)[0]
            except Exception as err:  # whatever a reader stumbles over
                out.append(f"{name} can't be read: {type(err).__name__}: {err}")
    if any("no file can be called so" not in line for line in out):  # a name alone keeps nobody from reading the rest
        return out
    parcel = release.Parcel(module)
    haks = tuple(parcel.haks)
    areas = [name[:-4] for name in files if name.endswith(".are")]
    out += of_the_module(read, areas, haks)
    for area in areas:
        out += of_an_area(area, files, read, haks)
    out += [line for line in gameplay.transitions(files)[1] if not line.startswith("one way: ")]  # that may be meant so
    for name, fields in read.items():
        out += [*of_its_fields(name, fields), *(of_a_talk(name, fields) if name.endswith(".dlg") else ())]
    out += [*of_the_palettes(read, parcel.shelf), *of_the_sides(read), *of_its_scripts(files)]
    return out + (release.lacking({name: data for name, data in files.items() if not name.endswith(".nss")}, parcel.shelf, parcel.tlk)[0] if game else [])


def some(those):
    """The first of them, and how many more there are"""
    those = [*map(str, those)]
    return ", ".join(those[:MOST]) + (f" and {len(those) - MOST} more" if len(those) > MOST else "")


def of_its_parts(files, many):
    """many: how many files it says that it has"""
    if many != len(files):
        yield f"it has {many} files, but only {len(files)} different ones: of two with the same name one is lost"
    for name, data in files.items():
        stem, _, ending = name.rpartition(".")
        if NO_FILE.search(stem):
            yield f"{name}: no file can be called so"
        if ending in GFFS and data[:8] not in (f"{ending.upper():4}V3.2".encode(), f"{ending.upper():4}V3.3".encode()):
            yield f"{name} isn't what its ending says: it begins with {data[:8]!r}"


def of_the_module(read, areas, haks):
    info = read["module.ifo"]
    listed, begin = [str(one["Area_Name"]).lower() for one in info.get("Mod_Area_list", ())], str(info.get("Mod_Entry_Area", "")).lower()
    if not areas:
        yield "it has no area, so nobody can play it"
    if lost := sorted({*listed} - {*areas}):
        yield f"module.ifo lists areas that aren't there: {some(lost)}"
    if lost := sorted({*areas} - {*listed}):
        yield f"module.ifo doesn't list {some(lost)}, so the game doesn't know of it"
    if twice := sorted({name for name in listed if listed.count(name) > 1}):
        yield f"module.ifo lists {some(twice)} more than once"
    if begin not in areas:
        yield f"players begin in {begin or 'no area'}, which isn't there" if areas else "nowhere is said where players begin"
    elif not inside(read[f"{begin}.are"], x := float(info.get("Mod_Entry_X", 0)), y := float(info.get("Mod_Entry_Y", 0))):
        yield f"players begin outside of {begin}, at {x:g}, {y:g}"
    if gone := [hak for hak in haks if not hakbox.hak_path(hak).is_file()]:
        yield f"haks that aren't installed: {some(gone)}"


def inside(ground, x, y):
    return 0 <= x <= int(ground.get("Width", 0)) * terrain.TILE and 0 <= y <= int(ground.get("Height", 0)) * terrain.TILE  # an area without a size is told of by of_an_area


def of_an_area(area, files, read, haks):
    ground, stands, notes = read[f"{area}.are"], read[f"{area}.git"], read.get(f"{area}.gic")
    tiles, many = ground.get("Tile_List", ()), int(ground.get("Width", 0)) * int(ground.get("Height", 0))
    if not many or len(tiles) != many:
        yield f"{area} is {int(ground.get('Width', 0))} x {int(ground.get('Height', 0))} tiles large, and has {len(tiles)}"
    if str(ground.get("ResRef", area)).lower() != area:
        yield f"{area}.are says that it is {str(ground['ResRef']).lower()}"
    try:
        tileset = tilebook.load(str(ground.get("Tileset", "")), haks)
    except ValueError as err:
        yield f"the tileset of {area}: {err}"
    else:
        if unknown := sorted({int(tile["Tile_ID"]) for tile in tiles} - {*tileset.tiles}):
            yield f"{area} has tiles that its tileset hasn't: {some(unknown)}"
        elif many and many == len(tiles):
            if clashes := terrain.read_corners(files[f"{area}.are"], tileset)[3]:
                yield f"{area} has tiles that don't fit to their neighbors, at the corners {some(clashes)}"
            paths = walk.Walk(files[f"{area}.are"], tileset, haks)
            spots = [(str(one.get("Tag", "")), (float(one["XPosition"]), float(one["YPosition"]))) for one in stands.get("Creature List", ())]
            if twice := [f"{tag} and {other}" for n, (tag, spot) in enumerate(spots) for other, there in spots[:n] if math.dist(spot, there) < 0.05]:
                yield f"two stand on one and the same spot of {area}: {some(twice)}"
            if stuck := [tag for tag, spot in spots if paths.stuck(*spot)]:
                yield f"these stand in {area} where nobody can walk, and the toolset never saves such an area: {some(stuck)}"
    placed = [(str(one.get("Tag", "")), str(part["Sound"]).lower()) for one in stands.get("SoundList", ()) if int(one.get("Positional", 0)) for part in one.get("Sounds", ())]
    if wide := {name for name in {name for _, name in placed} if wavebox.channels(gamesounds.data_of(name, haks) or b"") > 1}:  # the game's own makers have one of those, and 27047 with one channel
        yield f"only a sound with one channel comes from a spot, and these in {area} have two: {some(dict.fromkeys(f'{tag} ({name})' for tag, name in placed if name in wide))}"
    if notes is None:
        yield f"{area}.gic is missing"
    for name, number in whole.LISTS.items():
        rows = stands.get(name, ())
        if notes is not None and len(notes.get(name, ())) != len(rows):
            yield f"{area}.gic has {len(notes.get(name, ()))} notes for the {len(rows)} of {name}"
        if other := [row for row in rows if row.struct_id != number]:
            yield f"{area}.git counts {some(sorted({str(row.get('Tag', '')) for row in other}))} among another kind than {name}"
        if out := [str(row.get("Tag", "")) for row in rows if not inside(ground, float(row.get("XPosition", row.get("X", 0))), float(row.get("YPosition", row.get("Y", 0))))]:
            yield f"outside of {area}: {some(out)}"
    if empty := whole.lacking(stands):
        yield f"what these have in {area} is empty or only a name: {some(str(one.get('Tag', '')) for one in empty)}"


def of_its_fields(name, fields):
    others, todo, half = {}, [fields], []
    for one in todo:  # it grows on the way
        for field, value in one.items():
            if (kind := TYPES.get(field)) and type(value) is not kind:
                others[field] = f"{field} is {type(value).__name__} and not {kind.__name__}"
            todo += [value] if isinstance(value, dict) else [part for part in value if isinstance(part, dict)] if isinstance(value, list) else []
            if type(value) is gff.CExoLocString and any("<c" in text for text in value.entries.values()):
                half += [colortext.plain(right)[:40] for (its, _), right in colortext.halves(one).items() if its == field]
    if half:
        yield f"{name} has half a sign for a color in {some(map(repr, half))}"
    if others:
        yield f"{name} has fields of another type than the game's own: {some(others.values())}"


def of_a_talk(name, talk):
    said, answers = talk.get("EntryList", ()), talk.get("ReplyList", ())
    if not talk.get("StartingList"):
        yield f"{name} has no line to begin with"
    for rows, links, others in (([talk], "StartingList", said), (said, "RepliesList", answers), (answers, "EntriesList", said)):
        if lost := sorted({int(link["Index"]) for row in rows for link in row.get(links, ())} - {*range(len(others))}):
            yield f"{name} points to lines that aren't there: {some(lost)} of {len(others)} in {links}"


def of_the_palettes(read, shelf):
    """The toolset shows a blueprint only where its palette lists it"""
    for kind, file in palette.FILES.items():
        its = {name[:-4] for name in read if name.endswith(f".{ENDINGS[kind]}")}
        rows, todo = [], [read.get(f"{file}palcus.itp", {}).get("MAIN", ())]
        for entries in todo:
            rows += [str(one["RESREF"]).lower() for one in entries if "RESREF" in one]
            todo += [one["LIST"] for one in entries if "LIST" in one]
        if lost := sorted(its - {*rows}):
            yield f"the palette of {kind}s doesn't list {some(lost)}"
        if gone := sorted(code for code in {*rows} - its if ENDINGS[kind] not in shelf.endings.get(code, ())):
            yield f"the palette of {kind}s lists {some(gone)}, and there is no such blueprint"
        if twice := sorted({code for code in rows if rows.count(code) > 1}):
            yield f"the palette of {kind}s lists {some(twice)} more than once"


def of_the_sides(read):
    """Whether everybody is on a side that there is, and nobody on that of the players"""
    many, lost, theirs = len(read.get("repute.fac", {}).get("FactionList", ())), [], []
    for name, fields in read.items():
        for one in ([fields] if name.endswith(".utc") else fields.get("Creature List", ()) if name.endswith(".git") else ()):
            lost += [str(one.get("Tag", ""))] if int(one.get("FactionID", 0)) >= many else []
            theirs += [str(one.get("Tag", ""))] if one.get("FactionID") == 0 else []
    if lost:
        yield f"repute.fac has {many} factions, and these belong to another one: {some(dict.fromkeys(lost))}"
    if theirs:
        yield f"the faction PC is for the players alone, and the game makes these their enemies: {some(dict.fromkeys(theirs))}"


def of_its_scripts(files):
    for name, data in files.items():
        if name.endswith(".nss") and module_check.ENTRY_POINT.search(module_check.without_comments(data.decode("cp1252", "replace"))) and not files.get(f"{name[:-4]}.ncs", b"").startswith(b"NCS V1.0"):
            yield f"{name} isn't compiled"


def main(given):
    if not given:
        print(__doc__)
        return 2
    broken = 0
    for path in given:
        faults = wrong(path)
        broken += bool(faults)
        print("\n".join([f"{Path(path).name}: {len(faults)} faults" if faults else f"{Path(path).name}: nothing is wrong", *(f"  {line}" for line in faults)]))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
