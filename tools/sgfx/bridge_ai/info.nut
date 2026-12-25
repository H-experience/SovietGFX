class BridgeYard extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "BridgeYard"; }
	function GetShortName()   { return "BRDG"; }
	function GetDescription() { return "Builds every bridge type at several lengths and heights with vehicles on them, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "BridgeYard"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(BridgeYard());
