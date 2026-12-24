class GlowTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "GlowTest"; }
	function GetShortName()   { return "GLOW"; }
	function GetDescription() { return "Level crossings with a train on them most of the time"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-24"; }
	function CreateInstance() { return "GlowTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(GlowTest());
