class CheckInd extends GSInfo {
	function GetAuthor() { return "SovietGFX"; } function GetName() { return "CheckInd"; } function GetShortName() { return "ChIn"; }
	function GetDescription() { return "SovietGFX check save builder"; } function GetVersion() { return 1; } function GetDate() { return "2026-12-23"; }
	function CreateInstance() { return "CheckInd"; } function GetAPIVersion() { return "16"; }
}
RegisterGS(CheckInd());
