class PlaneYard extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "PlaneYard"; }
	function GetShortName()   { return "PLNY"; }
	function GetDescription() { return "Builds two airports and lets every aircraft fly between them, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "PlaneYard"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(PlaneYard());
