class VehYard extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "VehYard"; }
	function GetShortName()   { return "VEHY"; }
	function GetDescription() { return "Every road vehicle and every engine of the climate on test loops, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "VehYard"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(VehYard());
