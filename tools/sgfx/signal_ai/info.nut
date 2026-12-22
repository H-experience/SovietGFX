class SignalTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "SignalTest"; }
	function GetShortName()   { return "SIGT"; }
	function GetDescription() { return "Builds signals of every type in all twelve track directions for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "SignalTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(SignalTest());
