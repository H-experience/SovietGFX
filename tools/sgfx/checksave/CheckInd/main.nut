// Save B: every industry of the climate in a grid, airports, a pond with docks (4 sides) and an oil rig,
// a town for the town-only industries. Company work is done in the name of the CheckIdle AI company.
class CheckInd extends GSController { function Start(); }
CX <- 64; CY <- 64; CID <- -1;
function T(x, y) { return GSMap.GetTileIndex(CX + x, CY + y); }
function L(s) { GSLog.Info(s); }
function chk(ok, what) { if (!ok) GSLog.Warning("FAIL " + what + ": " + GSError.GetLastErrorString()); return ok; }
function LevelAt(x1, y1, x2, y2, h) {   // in 8x8 chunks: one big LevelTiles stops at the terraform burst limit
	for (local cy = y1; cy <= y2; cy += 8) for (local cx = x1; cx <= x2; cx += 8) {
		local t = T(cx, cy);
		for (local i = 0; i < 16 && GSTile.GetCornerHeight(t, GSTile.CORNER_N) < h; i++) GSTile.RaiseTile(t, GSTile.SLOPE_N);
		for (local i = 0; i < 16 && GSTile.GetCornerHeight(t, GSTile.CORNER_N) > h; i++) GSTile.LowerTile(t, GSTile.SLOPE_N);
		local ex = cx + 8 < x2 + 1 ? cx + 8 : x2 + 1, ey = cy + 8 < y2 + 1 ? cy + 8 : y2 + 1;
		if (!GSTile.LevelTiles(t, T(ex, ey)) && GSError.GetLastError() != GSTile.ERR_AREA_ALREADY_FLAT) chk(false, "level " + cx + "," + cy);
	}
}
function Clear(x1, y1, x2, y2) { for (local y = y1; y <= y2; y++) for (local x = x1; x <= x2; x++) if (!GSTile.IsBuildable(T(x, y)) || GSTile.HasTreeOnTile(T(x, y))) GSTile.DemolishTile(T(x, y)); }
PLACED <- [];
function Place(t, name, x, y) {
	local tile = T(x, y);
	if (GSIndustryType.BuildIndustry(t, tile)) {
		local id = GSIndustry.GetIndustryID(tile);
		local loc = GSIndustry.IsValidIndustry(id) ? GSIndustry.GetLocation(id) : tile;
		L("SGFX PLACED " + name + " at " + GSMap.GetTileX(loc) + "," + GSMap.GetTileY(loc));
		PLACED.append(name);
		return true;
	}
	return false;
}
function TryArea(t, name, x0, y0, w) { for (local dy = 0; dy < w; dy++) for (local dx = 0; dx < w; dx++) if (Place(t, name, x0 + dx, y0 + dy)) return true; return false; }
function Spiral(t, name, x0, y0, rmax) {
	for (local r = 1; r < rmax; r++) for (local a = -r; a <= r; a++)
		foreach (p in [[a, -r], [a, r], [-r, a], [r, a]]) if (Place(t, name, x0 + p[0], y0 + p[1])) return true;
	return false;
}
function WaitCompany() {
	for (local w = 0; w < 500; w++) {
		for (local c = GSCompany.COMPANY_FIRST; c <= GSCompany.COMPANY_LAST; c++)
			if (GSCompany.ResolveCompanyID(c) != GSCompany.COMPANY_INVALID) { GSLog.Info("SGFX company id " + c + " after " + w); return c; }
		GSController.Sleep(5);
	}
	GSLog.Warning("FAIL no company"); return 0;
}
function PickCentre(need) {   // the spot near the map centre farthest from the map's own towns
	local mx = GSMap.GetMapSizeX() / 2, my = GSMap.GetMapSizeY() / 2, best = -1;
	foreach (d in [[0, 0], [-16, 0], [16, 0], [0, -16], [0, 16], [-16, -16], [16, 16], [-16, 16], [16, -16], [-32, 0], [32, 0], [0, -32], [0, 32]]) {
		local m = 100000;
		foreach (t, _ in GSTownList()) m = min(m, GSMap.DistanceManhattan(GSTown.GetLocation(t), GSMap.GetTileIndex(mx + d[0], my + d[1])));
		if (m > best) { best = m; CX = mx + d[0]; CY = my + d[1]; }
		if (m >= need) break;
	}
	GSLog.Info("SGFX centre " + CX + "," + CY + " nearest map town " + best);
}
function Company() {
	local c = WaitCompany();
	local cm = GSCompanyMode(c);
	GSCompany.SetName("SovietGFX Check Co");
	return c;
}
function Terraform(land) {
	local cm = GSCompanyMode(CID);
	Clear(-36, -32, 42, 18);
	LevelAt(-36, -32, 12, 18, 1);              // industry grid
	LevelAt(14, -32, 42, 18, 1);               // pond + airports
	if (land == GSGame.LT_ARCTIC) {            // a snowy plateau for the forest cell (row 0, col 3)
		LevelAt(-36 + 33 + 1, -30 + 1, -36 + 33 + 9, -30 + 9, GSGameSettings.GetValue("game_creation.snow_line_height") + 2);
	}
	// pond at sea level (oil rig needs height 0), canals
	LevelAt(17, -30, 34, -18, 0);
}
function Canals() {
	local cm = GSCompanyMode(CID);
	for (local y = -30; y <= -18; y++) for (local x = 17; x <= 34; x++) chk(GSMarine.BuildCanal(T(x, y)) || GSTile.IsWaterTile(T(x, y)), "canal " + x + "," + y);
}
function Rate() { foreach (t, _ in GSTownList()) GSTown.ChangeRating(t, CID, 1000); }
function Docks() {
	local cm = GSCompanyMode(CID);
	// the pond rim tiles are inclined slopes facing the water: one dock per side
	foreach (d in [[25, -31, "NW side"], [25, -17, "SE side"], [16, -24, "NE side"], [35, -24, "SW side"]]) {
		local t = T(d[0], d[1]);
		if (chk(GSMarine.BuildDock(t, GSStation.STATION_NEW), "dock " + d[2])) L("SGFX DOCK " + d[2] + " at " + GSMap.GetTileX(t) + "," + GSMap.GetTileY(t));
	}
	chk(GSMarine.BuildWaterDepot(T(26, -28), T(27, -28)), "ship depot");
}
function Airports() {
	local cm = GSCompanyMode(CID);
	foreach (a in [[GSAirport.AT_INTERCON, 15, -14, "intercontinental"], [GSAirport.AT_INTERNATIONAL, 26, -14, "international"],
	               [GSAirport.AT_HELISTATION, 26, 8, "helistation"], [GSAirport.AT_HELIPORT, 32, 8, "heliport"]]) {
		local ok = false;
		for (local d = 0; d < 4 && !ok; d++) ok = GSAirport.BuildAirport(T(a[1] + d, a[2]), a[0], GSStation.STATION_NEW);
		if (chk(ok, "airport " + a[3])) L("SGFX AIRPORT " + a[3] + " at " + (CX + a[1]) + "," + (CY + a[2]));
	}
	local hq = false, hx = 0, hy = 0;
	for (local r = 0; r < 10 && !hq; r++) for (local d = 0; d < 8 && !hq; d++) { hx = 14 + d; hy = 2 + r; hq = GSCompany.BuildCompanyHQ(T(hx, hy)); }
	if (chk(hq, "HQ")) L("SGFX HQ at " + (CX + hx) + "," + (CY + hy));
}
function RigAtSea(t) {   // nearest open sea (6x6 all water) to the pond
	local sx = GSMap.GetMapSizeX(), sy = GSMap.GetMapSizeY(), cand = [];
	for (local y = 2; y < sy - 8; y += 3) for (local x = 2; x < sx - 8; x += 3) {
		local tile = GSMap.GetTileIndex(x, y);
		if (!GSTile.IsSeaTile(tile)) continue;
		local ok = true;
		for (local dy = 0; dy < 6 && ok; dy++) for (local dx = 0; dx < 6 && ok; dx++) ok = GSTile.IsSeaTile(GSMap.GetTileIndex(x + dx, y + dy));
		if (ok) cand.append([GSMap.DistanceManhattan(tile, T(26, -24)), x, y]);
	}
	cand.sort(function(a, b) { return a[0] - b[0]; });
	foreach (i, c in cand) { if (i > 40) break; if (Place(t, "Oil Rig (sea)", c[1] - CX, c[2] - CY)) return true; }
	return false;
}
function RigOnPond(t) { local cm = GSCompanyMode(CID); return TryArea(t, "Oil Rig", 18, -29, 10); }
function FoundNear(x, y, name) {
	for (local r = 0; r < 8; r++) foreach (d in [[0, 0], [r, 0], [0, r], [-r, 0], [0, -r], [r, r]])
		if (GSTown.FoundTown(T(x + d[0], y + d[1]), GSTown.TOWN_SIZE_SMALL, false, GSTown.ROAD_LAYOUT_ORIGINAL, name)) { L("SGFX TOWN " + name + " at " + (CX + x + d[0]) + "," + (CY + y + d[1])); return true; }
	return chk(false, "found " + name);
}
function CheckInd::Start() {
	PickCentre(90);
	local land = GSGame.GetLandscape();
	CID = Company();
	L("SGFX company " + CID + " landscape " + land + " snowline " + GSGameSettings.GetValue("game_creation.snow_line_height"));
	if (land == GSGame.LT_ARCTIC) { GSGameSettings.SetValue("game_creation.snow_line_height", 5); L("SGFX snowline now " + GSGameSettings.GetValue("game_creation.snow_line_height")); }
	Terraform(land);
	Canals();
	// town for banks / water tower, south of the grid
	local town = -1;
	if (GSTown.FoundTown(T(-12, 36), GSTown.TOWN_SIZE_LARGE, true, GSTown.ROAD_LAYOUT_BETTER_ROADS, "Gorod Bankov")) {
		town = GSTile.GetClosestTown(T(-12, 36));
		GSTown.ExpandTown(town, 250);
		L("SGFX TOWN at " + (CX - 12) + "," + (CY + 36) + " pop " + GSTown.GetPopulation(town));
	} else chk(false, "found town");
	local types = GSIndustryTypeList();
	local order = [];
	foreach (t, _ in types) order.append(t);
	local cell = 0, coal = null;
	foreach (t in order) {
		local name = GSIndustryType.GetName(t);
		if (name == "Sawmill" && land == GSGame.LT_TEMPERATE) continue;   // placed next to the coal mine below
		if (name == "Oil Rig") continue;
		if (name == "Bank" || name == "Water Tower") {
			if (!Spiral(t, name, -12, 36, 16)) chk(false, "industry " + name);
			continue;
		}
		if (land == GSGame.LT_ARCTIC && cell == 3) cell++;
		local gx = -36 + 11 * (cell % 4);
		local gy = -30 + 11 * (cell / 4);
		if (land == GSGame.LT_ARCTIC && name == "Forest") { gx = -3; gy = -30; } else cell++;
		local ok = TryArea(t, name, gx + 1, gy + 1, 5);
		if (!ok) { L("SGFX not in its cell: " + name + " (" + GSError.GetLastErrorString() + "), searching"); ok = Spiral(t, name, gx + 3, gy + 3, 60); }
		if (!ok) chk(false, "industry " + name + " can " + GSIndustryType.CanBuildIndustry(t));
		if (ok && name == "Coal Mine") coal = [gx, gy];
	}
	if (land == GSGame.LT_TEMPERATE) foreach (t in order) if (GSIndustryType.GetName(t) == "Sawmill") {
		local ok = false;
		for (local dx = 5; dx < 9 && !ok; dx++) for (local dy = 0; dy < 3 && !ok; dy++) ok = Place(t, "Sawmill (next to the coal mine)", coal[0] + dx, coal[1] + 1 + dy);
		if (!ok) chk(Spiral(t, "Sawmill", coal[0] + 6, coal[1] + 2, 30), "sawmill");
	}
	Rate();
	Docks();
	foreach (t in order) if (GSIndustryType.GetName(t) == "Oil Rig")
		if (!RigOnPond(t)) { L("SGFX oil rig not on the pond (" + GSError.GetLastErrorString() + "), trying the sea"); chk(RigAtSea(t), "oil rig"); }
	FoundNear(36, -4, "Aeroport");
	FoundNear(40, 14, "Vertolyotnaya");
	Rate();
	Airports();
	L("SGFX DONE");
	while (true) this.Sleep(1000);
}
