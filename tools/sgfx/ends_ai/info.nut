class EndsTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "EndsTest"; }
	function GetShortName()   { return "ENDS"; }
	function GetDescription() { return "Builds every rail junction combination and real crossing layouts for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "EndsTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(EndsTest());
