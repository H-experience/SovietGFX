// Save C: a big city at the map centre, three villages round it, company HQ + statue (CheckIdle AI company).
class CheckTown extends GSController { function Start(); }
CX <- 64; CY <- 64; CID <- -1;
function T(x, y) { return GSMap.GetTileIndex(CX + x, CY + y); }
function L(s) { GSLog.Info(s); }
function chk(ok, what) { if (!ok) GSLog.Warning("FAIL " + what + ": " + GSError.GetLastErrorString()); return ok; }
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
function Found(x, y, size, city, layout, name) {
	for (local r = 0; r < 8; r++) foreach (d in [[0, 0], [r, 0], [0, r], [-r, 0], [0, -r], [r, r], [-r, -r]]) {
		local t = T(x + d[0], y + d[1]);
		if (GSTown.FoundTown(t, size, city, layout, name)) { local id = GSTile.GetClosestTown(t); L("SGFX FOUNDED " + name + " at " + (CX + x + d[0]) + "," + (CY + y + d[1])); return id; }
	}
	chk(false, "found " + name); return null;
}
function CompanyWork(city) {
	local cm = GSCompanyMode(CID);
	chk(GSTown.PerformTownAction(city, GSTown.TOWN_ACTION_BUILD_STATUE), "statue");
	chk(GSTown.PerformTownAction(city, GSTown.TOWN_ACTION_FUND_BUILDINGS), "fund buildings");
	local done = false;
	for (local r = 10; r < 30 && !done; r++) foreach (d in [[r, 0], [0, r], [-r, 0], [0, -r], [r, 2], [2, r]]) {
		if (GSCompany.BuildCompanyHQ(T(d[0], d[1]))) { L("SGFX HQ at " + (CX + d[0]) + "," + (CY + d[1])); done = true; break; }
	}
	chk(done, "HQ");
}
function CheckTown::Start() {
	PickCentre(60);
	CID = Company();
	L("SGFX company " + CID + " landscape " + GSGame.GetLandscape());
	local city = Found(0, 0, GSTown.TOWN_SIZE_LARGE, true, GSTown.ROAD_LAYOUT_BETTER_ROADS, "Krasnogorsk");
	foreach (v in [[-24, -14, "Berezovka"], [22, -18, "Sosnovka"], [-6, 26, "Ivanovka"]]) {
		local id = Found(v[0], v[1], GSTown.TOWN_SIZE_SMALL, false, GSTown.ROAD_LAYOUT_ORIGINAL, v[2]);
		if (id != null) { GSTown.ExpandTown(id, 25); L("SGFX village " + v[2] + " pop " + GSTown.GetPopulation(id) + " houses " + GSTown.GetHouseCount(id)); }
	}
	for (local i = 0; i < 6; i++) GSTown.ExpandTown(city, 80);
	L("SGFX city pop " + GSTown.GetPopulation(city) + " houses " + GSTown.GetHouseCount(city));
	foreach (t, _ in GSTownList()) GSTown.ChangeRating(t, CID, 1000);
	CompanyWork(city);
	L("SGFX DONE");
	while (true) this.Sleep(1000);
}
