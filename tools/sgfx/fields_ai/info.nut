class FieldsTest extends AIInfo {
	function GetAuthor()      { return "SovietGFX"; }
	function GetName()        { return "FieldsTest"; }
	function GetShortName()   { return "FLDS"; }
	function GetDescription() { return "Farms on flat land and on hills, with their fields, for screenshots"; }
	function GetVersion()     { return 1; }
	function GetDate()        { return "2026-12-25"; }
	function CreateInstance() { return "FieldsTest"; }
	function GetAPIVersion()  { return "15"; }
}
RegisterAI(FieldsTest());
