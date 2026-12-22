class InfraTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "InfraTest"; }
	function GetShortName()   { return "INFT"; }
	function GetDescription() { return "Builds every kind of track, road and station piece for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "InfraTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(InfraTest());
