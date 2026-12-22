class ShowcaseInfo extends GSInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "IndustryShowcase"; }
	function GetDescription() { return "Builds one of every industry near the map centre for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "Showcase"; }
	function GetShortName()   { return "SGFX"; }
	function GetAPIVersion()  { return "14"; }
}
RegisterGS(ShowcaseInfo());
