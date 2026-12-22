class TramTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "TramTest"; }
	function GetShortName()   { return "TRMT"; }
	function GetDescription() { return "Trams, locks, aqueducts, sloped track"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "TramTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(TramTest());
