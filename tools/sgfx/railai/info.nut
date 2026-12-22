/* SovietGFX test AI: lays small test loops and runs trains on them (tools/sgfx/railgame.sh). */
class SgfxRail extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "SgfxRail"; }
	function GetShortName()   { return "SGFR"; }
	function GetDescription() { return "Builds test loops with trains for sprite checks"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "SgfxRail"; }
	function GetAPIVersion()  { return "16"; }
	function UseAsRandomAI()  { return false; }
}
RegisterAI(SgfxRail());
