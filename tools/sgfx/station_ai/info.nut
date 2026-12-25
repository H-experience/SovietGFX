class StationTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "StationTest"; }
	function GetShortName()   { return "STAT"; }
	function GetDescription() { return "Builds railway stations of every size with trains standing in them, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "StationTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(StationTest());
