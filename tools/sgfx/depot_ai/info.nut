class DepotTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "DepotTest"; }
	function GetShortName()   { return "DEPT"; }
	function GetDescription() { return "Builds ship depots on canals, sea and a river, with ships passing through, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "DepotTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(DepotTest());
