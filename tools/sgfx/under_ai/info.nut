class UnderTest extends AIInfo {
	function GetAuthor()      { return "ChicagoNightGFX"; }
	function GetName()        { return "UnderTest"; }
	function GetShortName()   { return "UNDR"; }
	function GetDescription() { return "Every bridge type over tracks, roads and canals"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "UnderTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(UnderTest());
