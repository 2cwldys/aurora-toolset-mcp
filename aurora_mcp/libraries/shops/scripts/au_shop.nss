// Opens the shop of whoever speaks here: what the player says for it is a line of the conversation, and this is its action. The local variable
//   AU_STORE  has the tag of the store, which stands beside its keeper. Of several with that tag the nearest one opens
// A keeper without a conversation needs none of this: there a click opens the store, see AU_SHOP in au_react.

void main()
{
    object oStore = GetNearestObjectByTag(GetLocalString(OBJECT_SELF, "AU_STORE"));
    if (GetObjectType(oStore) == OBJECT_TYPE_STORE) OpenStore(oStore, GetPCSpeaker());
    else SpeakString("I have nothing to sell today.");
}
