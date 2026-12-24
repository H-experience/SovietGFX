class CheckTown extends GSInfo {
	function GetAuthor() { return "SovietGFX"; } function GetName() { return "CheckTown"; } function GetShortName() { return "ChTo"; }
	function GetDescription() { return "SovietGFX check save builder"; } function GetVersion() { return 1; } function GetDate() { return "2026-12-23"; }
	function CreateInstance() { return "CheckTown"; } function GetAPIVersion() { return "16"; }
}
RegisterGS(CheckTown());
