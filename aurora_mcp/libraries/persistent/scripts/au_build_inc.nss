// au_build_inc: plots on which players build houses of their own: what a house needs, and how it stands with it. The library "persistent" wrote it. It may be changed: compile au_town and au_town_if then.
// Thanks to Mithreas and all who worked on City of Winds, to Snafulator, to Gigaschatten and to Zunath, from whom we learned how others do it. The code is our own. See CREDITS_SETTLEMENTS.txt of the library.
//
// A plot is a sign with AU_FRONT = "plot", and a waypoint AU_PLOT_ID for the middle of the house, turned to where its door shall look. ID is the tag of the sign and its AU_FRONT_KEY. AU_TOWN is the settlement that it belongs to, or nothing.
//   AU_PRICE             what the plot costs, once
//   AU_RENT              the upkeep of a finished house for each real week
//   AU_SIZE              how much room there is. 1: small houses. 2: larger ones, too. 3: all of them
// What counts for all of them stands in variables of the module:
//   AU_BUILD_COST        what the material of a small house is worth, in gold. A large one takes twice as much, a tower four times
//   AU_BUILD_WORK        so many days of work for each of the four stages of a small house
//   AU_BUILD_MOST        so many plots can one player have, whatever character they come with
//   AU_BUILD_TOWN        1: the leaders of a settlement can have a house torn down
//   AU_BUILD_WAR         1: in a war the houses of the other side can be raided
//   AU_BUILD_INSIDE      the area that each house is a copy of inside. In it are a waypoint AU_B_IN, a way out with AU_FRONT = "out", and a chest with AU_FRONT = "chest"
//   AU_GOODS_MIX, _ART   words in the names of things that count as mortar, and as glass and paint. The other five kinds are those of au_town_inc
#include "au_town_inc"

const int GRACE = 2592000;    // 30 days: so long a house stands for which nobody pays, and a site on which nobody works
const int RUIN = 1209600;     // 14 days: so long a ruin still belongs to whoever lived there
const int NOTICE = 259200;    // 3 days between the order to tear a house down and the day
const int RAID = 3600;        // an hour
const int STAGES = 4;
const int MENDING = 5;        // not a stage, but what a damaged house needs
const int KINDS = 7;

int BuildRule(string sName)
{
    return GetLocalInt(GetModule(), "AU_BUILD_" + sName);
}

string BuildKind(int n)
{
    return n == 5 ? "MIX" : n == 6 ? "ART" : KindWord(n);
}

string BuildWord(int n)
{
    return n == 5 ? "mortar" : n == 6 ? "glass and paint" : GetStringLowerCase(KindWord(n));
}

// Hundredths of the whole material that a stage takes, in the order food, wood, cloth, metal, stone, mortar, glass and paint. No stage is made by one craft alone
int Share(int nStage, int n)
{
    string sAll = nStage == 1 ? "02 00 03 00 15 05 00" : nStage == 2 ? "02 18 03 04 00 00 00" : nStage == 3 ? "02 15 00 04 00 04 00" : nStage == 4 ? "00 04 05 06 00 00 08" : "00 12 00 05 00 05 03";
    return StringToInt(GetSubString(sAll, n * 3, 2));
}

string StageName(int nStage)
{
    return nStage == 1 ? "the foundation" : nStage == 2 ? "the frame" : nStage == 3 ? "the walls and the roof" : nStage == 4 ? "doors, windows and paint" : "what is broken";
}

// ---- the houses, by their rows in placeables.2da ---------------------------------------------------------------------------------
string LookName(int nLook)
{
    return nLook == 15366 ? "A narrow house" : nLook == 15367 ? "A house with an arch" : nLook == 15368 ? "A house with a gable" : nLook == 15369 ? "A round house of stone" : nLook == 15370 ? "A long house" : nLook == 15371 ? "A house with a wide roof" : "A tower";
}

int Size(int nLook)
{
    return nLook == 15372 ? 3 : nLook >= 15369 ? 2 : 1;
}

int Factor(int nLook)
{
    return Size(nLook) == 3 ? 4 : Size(nLook);
}

// Which AU_SIZE a plot has to have for it
int Room(int nLook)
{
    return nLook == 15370 ? 3 : Size(nLook);
}

// ---- how it stands ---------------------------------------------------------------------------------------------------------------
int HouseHas(string sId, string sColumn)
{
    return Many("SELECT " + sColumn + " FROM house WHERE id=@a", sId);
}

// "" while it is built, "whole", "damaged", "ruin", or "gone" for the moment in which it is taken away
string HouseState(string sId)
{
    return Text("SELECT state FROM house WHERE id=@a", sId);
}

// The stage on which one works now
int Stage(string sId)
{
    return HouseState(sId) == "damaged" ? MENDING : HouseHas(sId, "stage");
}

int Needed(string sId, int n)
{
    int nShare = Share(Stage(sId), n), nAll = BuildRule("COST") * Factor(HouseHas(sId, "look")) * nShare / 100;
    return nShare > 0 && nAll < 1 ? 1 : nAll;
}

int Missing(string sId, int n)
{
    int nLeft = Needed(sId, n) - Many("SELECT has FROM part WHERE house=@a AND kind=@b", sId, BuildKind(n));
    return nLeft < 0 ? 0 : nLeft;
}

// "wood for 180 gold, metal for 40 gold", or "" when all of it is there
string Lacks(string sId)
{
    int n;
    string sAll;
    for (n = 0; n < KINDS; n++)
    {
        int nLeft = Missing(sId, n);
        if (nLeft > 0)
            sAll += (sAll == "" ? "" : ", ") + BuildWord(n) + " for " + S(nLeft) + " gold";
    }
    return sAll;
}

int WorkFor(string sId)
{
    int nWork = BuildRule("WORK") * Size(HouseHas(sId, "look"));
    if (Stage(sId) == MENDING)
        nWork = nWork / 2;
    return nWork < 1 ? 1 : nWork;
}

// ---- the trade -------------------------------------------------------------------------------------------------------------------
// Whoever works on houses gets better at it. A day's work of a builder counts twice, of a master three times. Larger houses take one who has learned it
int Rank(string sWho)
{
    int nPoints = Many("SELECT points FROM builder WHERE who=@a", sWho);
    return nPoints >= 48 ? 3 : nPoints >= 16 ? 2 : nPoints >= 4 ? 1 : 0;
}

string RankName(int nRank)
{
    return nRank == 3 ? "master builder" : nRank == 2 ? "master of the trade" : nRank == 1 ? "builder" : "helper";
}

int HasWord(string sName, string sWords)
{
    while (sWords != "")
    {
        int nAt = FindSubString(sWords, " ");
        string sWord = nAt < 0 ? sWords : GetStringLeft(sWords, nAt);
        sWords = nAt < 0 ? "" : GetSubString(sWords, nAt + 1, GetStringLength(sWords));
        if (sWord != "" && FindSubString(sName, sWord) >= 0)
            return TRUE;
    }
    return FALSE;
}

// Which of the seven kinds a thing is, or -1. Mortar and paint come first: there is tin in "painting"
int BuildKindOf(object oItem)
{
    string sName = GetStringLowerCase(GetName(oItem) + " " + GetTag(oItem)), sKind;
    int n;
    if (HasWord(sName, GetLocalString(GetModule(), "AU_GOODS_ART")))
        return 6;
    if (HasWord(sName, GetLocalString(GetModule(), "AU_GOODS_MIX")))
        return 5;
    sKind = KindOf(oItem);
    for (n = 0; n < 5; n++)
        if (sKind == KindWord(n))
            return n;
    return -1;
}

string TownOfPlot(string sId)
{
    return Text("SELECT town FROM front WHERE id=@a", sId);
}

int Plots(string sTown)
{
    return Many("SELECT COUNT(*) FROM front WHERE town=@a AND kind='plot' AND owner<>''", sTown);
}
