class ExtraTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "ExtraTest"; }
	function GetShortName()   { return "EXTT"; }
	function GetDescription() { return "Electrified track, all signal types, drive-through stops, trams, one-way roads"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "ExtraTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(ExtraTest());
