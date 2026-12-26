class ShipTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "ShipTest"; }
	function GetShortName()   { return "SHPT"; }
	function GetDescription() { return "Ships sailing in all eight directions, at docks on all four sides, through locks and over aqueducts, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "ShipTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(ShipTest());
