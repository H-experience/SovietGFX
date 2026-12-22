/* Build one industry of every type in a ring round the map centre, log where. */
class Showcase extends GSController {
	function Start();
}

function Showcase::Start()
{
	local size = GSMap.GetMapSizeX();
	local cx = size / 2, cy = size / 2;
	local types = GSIndustryTypeList();
	local placed = [];
	foreach (t, _ in types) {
		local name = GSIndustryType.GetName(t);
		local ok = false;
		for (local r = 4; r < 60 && !ok; r += 2) {
			for (local a = 0; a < 16 && !ok; a++) {
				local dx = [0, 1, 2, 2, 2, 2, 2, 1, 0, -1, -2, -2, -2, -2, -2, -1][a];
				local dy = [-2, -2, -2, -1, 0, 1, 2, 2, 2, 2, 2, 1, 0, -1, -2, -2][a];
				local x = cx + dx * r / 2, y = cy + dy * r / 2;
				if (x < 2 || y < 2 || x > size - 8 || y > size - 8) continue;
				local tile = GSMap.GetTileIndex(x, y);
				if (GSIndustryType.BuildIndustry(t, tile)) {
					ok = true;
					GSLog.Info("PLACED " + name + " " + tile + " " + x + " " + y);
				}
			}
		}
		if (!ok) GSLog.Info("FAILED " + name + " " + GSError.GetLastErrorString() + " can " + GSIndustryType.CanBuildIndustry(t));
	}
	/* airports and the HQ need a company: use the local player's */
	local cid = -1;
	for (local w = 0; w < 30 && cid < 0; w++) {
		for (local c = GSCompany.COMPANY_FIRST; c <= GSCompany.COMPANY_LAST; c++) {
			if (GSCompany.ResolveCompanyID(c) != GSCompany.COMPANY_INVALID) { cid = c; break; }
		}
		if (cid < 0) this.Sleep(20);
	}
	GSLog.Info("company " + cid);
	GSCompany.ChangeBankBalance(cid, 50000000, GSCompany.EXPENSES_OTHER, GSMap.GetTileIndex(cx, cy));
	local cm = GSCompanyMode(cid);
	if (false) GSCompany.ChangeBankBalance(0, 50000000, GSCompany.EXPENSES_OTHER, GSMap.GetTileIndex(cx, cy));
	for (local t = 0; t <= 8; t++) {
		local ok = false;
		for (local r = 10; r < 60 && !ok; r += 3) {
			for (local a = 0; a < 16 && !ok; a++) {
				local dx = [0, 1, 2, 2, 2, 2, 2, 1, 0, -1, -2, -2, -2, -2, -2, -1][a];
				local dy = [-2, -2, -2, -1, 0, 1, 2, 2, 2, 2, 2, 1, 0, -1, -2, -2][a];
				local x = cx + dx * r / 2, y = cy + dy * r / 2;
				if (x < 2 || y < 2 || x > size - 12 || y > size - 12) continue;
				local tile = GSMap.GetTileIndex(x, y);
				if (GSAirport.BuildAirport(tile, t, GSStation.STATION_NEW)) {
					ok = true;
					GSLog.Info("PLACED airport" + t + " " + tile + " " + x + " " + y);
				}
			}
		}
		if (!ok) GSLog.Info("FAILED airport" + t + " " + GSError.GetLastErrorString());
	}
	for (local r = 6; r < 60; r += 2) {
		local x = cx - r, y = cy + 3;
		local tile = GSMap.GetTileIndex(x, y);
		if (GSCompany.BuildCompanyHQ(tile)) { GSLog.Info("PLACED HQ " + tile + " " + x + " " + y); break; }
	}
	GSLog.Info("SHOWCASE DONE");
	while (true) this.Sleep(1000);
}
