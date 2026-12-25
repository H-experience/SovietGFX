class GarageTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "GarageTest"; }
	function GetShortName()   { return "GARG"; }
	function GetDescription() { return "Builds road, tram and rail depots of every type in all four directions, with vehicles going in and out, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "GarageTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(GarageTest());
