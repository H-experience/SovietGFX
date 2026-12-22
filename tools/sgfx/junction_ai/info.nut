class JunctionTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "JunctionTest"; }
	function GetShortName()   { return "JNCT"; }
	function GetDescription() { return "Builds every rail junction combination and real crossing layouts for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "JunctionTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(JunctionTest());
