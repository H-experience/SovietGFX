/* SovietGFX test AI: lays small test loops and runs trains on them (tools/sgfx/railgame.sh). */
class SgfxMono extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "SgfxMono"; }
	function GetShortName()   { return "SGFM"; }
	function GetDescription() { return "Monorail and maglev test yard"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-22"; }
	function CreateInstance() { return "SgfxMono"; }
	function GetAPIVersion()  { return "16"; }
	function UseAsRandomAI()  { return false; }
}
RegisterAI(SgfxMono());
