// au_free: OnOpen of the front of a cage. Whoever opens it takes the bars away, and those inside can come out. Made by the Aurora toolset MCP, GPLv3.
void main()
{
    SetPlotFlag(OBJECT_SELF, FALSE);
    DestroyObject(OBJECT_SELF, 0.3);
}
