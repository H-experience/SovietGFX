class WoodsTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "WoodsTest"; }
	function GetShortName()   { return "WOOD"; }
	function GetDescription() { return "Track, a road and hills in a wood for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "WoodsTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(WoodsTest());
