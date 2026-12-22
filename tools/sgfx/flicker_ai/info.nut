class FlickerTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "FlickerTest"; }
	function GetShortName()   { return "FLKT"; }
	function GetDescription() { return "Builds a 4-platform station, double-track X crossings, fields and running trains for flicker checks"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "FlickerTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(FlickerTest());
