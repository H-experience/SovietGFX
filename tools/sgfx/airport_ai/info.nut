class AptTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "AptTest"; }
	function GetShortName()   { return "APTT"; }
	function GetDescription() { return "All nine airport types with aircraft, and road depots facing four ways"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "AptTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(AptTest());
