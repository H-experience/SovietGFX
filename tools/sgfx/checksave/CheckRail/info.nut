class CheckRail extends GSInfo {
	function GetAuthor() { return "SovietGFX"; } function GetName() { return "CheckRail"; } function GetShortName() { return "ChRa"; }
	function GetDescription() { return "SovietGFX check save builder"; } function GetVersion() { return 1; } function GetDate() { return "2026-12-23"; }
	function CreateInstance() { return "CheckRail"; } function GetAPIVersion() { return "16"; }
}
RegisterGS(CheckRail());
