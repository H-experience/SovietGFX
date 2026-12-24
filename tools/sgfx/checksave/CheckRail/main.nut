// Save A: monorail + maglev check yard. Local coords from BX,BY (logged as SGFX BASE).
class CheckRail extends GSController { function Start(); }
BX <- 0; BY <- 0;
function T(x, y) { return GSMap.GetTileIndex(BX + x, BY + y); }
function chk(ok, what) { if (!ok) GSLog.Warning("FAIL " + what + ": " + GSError.GetLastErrorString()); return ok; }
TR <- [GSRail.RAILTRACK_NE_SW, GSRail.RAILTRACK_NW_SE, GSRail.RAILTRACK_NW_NE, GSRail.RAILTRACK_SW_SE,
       GSRail.RAILTRACK_NW_SW, GSRail.RAILTRACK_NE_SE];
X <- 1; Y <- 2; N <- 4; S <- 8; W <- 16; E <- 32;
function bits(x, y, b) { for (local i = 0; i < 6; i++) if (b & (1 << i)) chk(GSRail.BuildRailTrack(T(x, y), TR[i]), "bits " + x + "," + y + " " + b); }
DXh <- [1, 0, -1, 0]; DYh <- [0, 1, 0, -1]; OUT <- [2, 1, 0, 3]; IN <- [0, 3, 2, 1];
function Piece(a, b) {
	local lo = a < b ? a : b, hi = a < b ? b : a;
	if (lo == 0 && hi == 2) return GSRail.RAILTRACK_NE_SW;
	if (lo == 1 && hi == 3) return GSRail.RAILTRACK_NW_SE;
	if (lo == 0 && hi == 3) return GSRail.RAILTRACK_NW_NE;
	if (lo == 1 && hi == 2) return GSRail.RAILTRACK_SW_SE;
	if (lo == 2 && hi == 3) return GSRail.RAILTRACK_NW_SW;
	return GSRail.RAILTRACK_NE_SE;
}
/* octagonal loop like railai's, local coords, skipping tiles in skip (table "x,y") */
function Loop(x0, y0, L, m, skip) {
	local x = x0, y = y0, h = 0, came = IN[0];
	for (local side = 0; side < 4; side++) {
		for (local i = 0; i < L + m; i++) {
			local mv = h;
			if (i >= L) mv = ((i - L) % 2 == 0) ? (h + 1) % 4 : h;
			if (!((x + "," + y) in skip)) chk(GSRail.BuildRailTrack(T(x, y), Piece(came, OUT[mv])), "loop " + x + "," + y);
			x += DXh[mv]; y += DYh[mv]; came = IN[mv];
		}
		h = (h + 1) % 4;
	}
	if (x != x0 || y != y0) GSLog.Warning("loop did not close " + x + "," + y);
}
function sig(x, y, fx, fy, t) { chk(GSRail.BuildSignal(T(x, y), T(fx, fy), t), "signal " + x + "," + y); }
function raiseRect(x1, y1, x2, y2) { for (local y = y1; y <= y2; y++) for (local x = x1; x <= x2; x++) GSTile.RaiseTile(T(x, y), GSTile.SLOPE_N); }
function Engine(rt, wagon, name) {
	foreach (e, _ in GSEngineList(GSVehicle.VT_RAIL)) {
		if (!GSEngine.IsBuildable(e) || GSEngine.IsWagon(e) != wagon) continue;
		if (name != null && GSEngine.GetName(e) != name) continue;
		if (wagon) { if (GSEngine.GetRailType(e) == rt && GSCargo.GetCargoLabel(GSEngine.GetCargoType(e)) == "PASS") return e; }
		else if (GSEngine.GetRailType(e) == rt) return e;
	}
	GSLog.Warning("FAIL no engine " + name + " rt " + rt); return null;
}

/* one network: loop, 4-platform station with fans, 1-platform station, 2 depots, signals, level crossing,
   bridge over a road, tunnel through a hill, a hump; two trains */
function Net(ox, oy, rt, locos, bridge, label) {
	GSRail.SetCurrentRailType(rt);
	local L = 24, x0 = ox + 4, y0 = oy + 2, xE = x0 + L + 1, yS = y0 + L + 3, xW = x0 - 2;
	// terrain first: tunnel hill on side 4 (two levels), hump on side 2
	raiseRect(xW - 2, y0 + 9, xW + 3, y0 + 19);
	raiseRect(xW - 1, y0 + 10, xW + 2, y0 + 18);
	raiseRect(xE, y0 + 8, xE + 1, y0 + 10);
	local skip = {};
	for (local x = x0 + 8; x <= x0 + 12; x++) skip[x + "," + y0] <- 1;
	for (local y = y0 + 15; y <= y0 + 17; y++) skip[xE + "," + y] <- 1;
	for (local x = x0 + 10; x <= x0 + 14; x++) skip[x + "," + yS] <- 1;
	for (local y = y0 + 8; y <= y0 + 19; y++) skip[xW + "," + y] <- 1;
	Loop(x0, y0, L, 3, skip);
	// big station + fans
	chk(GSRail.BuildRailStation(T(x0 + 8, y0), GSRail.RAILTRACK_NE_SW, 4, 5, GSStation.STATION_NEW), label + " big station");
	bits(x0 + 5, y0, E); bits(x0 + 5, y0 + 1, W);
	bits(x0 + 6, y0 + 1, X | E); bits(x0 + 6, y0 + 2, W);
	bits(x0 + 7, y0 + 1, X); bits(x0 + 7, y0 + 2, X | E); bits(x0 + 7, y0 + 3, W);
	for (local r = 1; r <= 3; r++) bits(x0 + 13, y0 + r, X);
	bits(x0 + 14, y0 + 1, X); bits(x0 + 14, y0 + 2, X | S); bits(x0 + 14, y0 + 3, N);
	bits(x0 + 15, y0 + 1, X | S); bits(x0 + 15, y0 + 2, N);
	bits(x0 + 16, y0, S); bits(x0 + 16, y0 + 1, N);
	for (local r = 0; r <= 3; r++) sig(x0 + 13, y0 + r, x0 + 14, y0 + r, GSRail.SIGNALTYPE_PBS_ONEWAY);
	sig(x0 + 2, y0, x0 + 3, y0, GSRail.SIGNALTYPE_PBS_ONEWAY);
	// depot 1 north of side 1
	chk(GSRail.BuildRailDepot(T(x0 + 19, y0 - 1), T(x0 + 19, y0)), label + " depot 1");
	bits(x0 + 19, y0, W);
	sig(x0 + 22, y0, x0 + 23, y0, GSRail.SIGNALTYPE_PBS_ONEWAY);
	// side 2: signals, level crossing, small station
	sig(xE, y0 + 3, xE, y0 + 4, GSRail.SIGNALTYPE_PBS_ONEWAY);
	chk(GSRoad.BuildRoad(T(xE - 4, y0 + 5), T(xE + 4, y0 + 5)), label + " level crossing road");
	sig(xE, y0 + 12, xE, y0 + 13, GSRail.SIGNALTYPE_PBS_ONEWAY);
	chk(GSRail.BuildRailStation(T(xE, y0 + 15), GSRail.RAILTRACK_NW_SE, 1, 3, GSStation.STATION_NEW), label + " small station");
	sig(xE, y0 + 19, xE, y0 + 20, GSRail.SIGNALTYPE_PBS_ONEWAY);
	sig(xE, y0 + 23, xE, y0 + 24, GSRail.SIGNALTYPE_NORMAL);
	// side 3: road under a bridge, block signals, depot 2
	chk(GSRoad.BuildRoad(T(x0 + 12, yS - 4), T(x0 + 12, yS + 4)), label + " road under bridge");
	chk(GSBridge.BuildBridge(GSVehicle.VT_RAIL, bridge, T(x0 + 14, yS), T(x0 + 10, yS)), label + " bridge");
	sig(x0 + 20, yS, x0 + 19, yS, GSRail.SIGNALTYPE_NORMAL);
	sig(x0 + 7, yS, x0 + 6, yS, GSRail.SIGNALTYPE_NORMAL);
	chk(GSRail.BuildRailDepot(T(x0 + 4, yS + 1), T(x0 + 4, yS)), label + " depot 2");
	bits(x0 + 4, yS, E);
	// side 4: tunnel
	chk(GSTunnel.BuildTunnel(GSVehicle.VT_RAIL, T(xW, y0 + 19)), label + " tunnel");
	GSLog.Info("SGFX tunnel other end " + (GSMap.GetTileY(GSTunnel.GetOtherTunnelEnd(T(xW, y0 + 19))) - BY - y0));
	sig(xW, y0 + 23, xW, y0 + 22, GSRail.SIGNALTYPE_PBS_ONEWAY);
	sig(xW, y0 + 5, xW, y0 + 4, GSRail.SIGNALTYPE_PBS_ONEWAY);
	// trains
	local wag = Engine(rt, true, null);
	foreach (i, ln in locos) {
		local e = Engine(rt, false, ln);
		if (e == null) continue;
		local v = GSVehicle.BuildVehicle(T(x0 + 19, y0 - 1), e);
		if (!chk(GSVehicle.IsValidVehicle(v), label + " train " + ln)) continue;
		for (local k = 0; k < 4 - i; k++) { local w = GSVehicle.BuildVehicle(T(x0 + 19, y0 - 1), wag); GSVehicle.MoveWagon(w, 0, v, GSVehicle.GetNumWagons(v) - 1); }
		GSOrder.AppendOrder(v, T(x0 + 8, y0 + i), GSOrder.OF_NONE);
		GSOrder.AppendOrder(v, T(xE, y0 + 15), GSOrder.OF_NONE);
		GSVehicle.StartStopVehicle(v);
		GSController.Sleep(150);
	}
	GSLog.Info("SGFX NET " + label + " origin " + (BX + ox) + "," + (BY + oy) + " big station " + (BX + x0 + 8) + "," + (BY + y0) +
		" small " + (BX + xE) + "," + (BY + y0 + 15) + " bridge " + (BX + x0 + 12) + "," + (BY + yS) + " tunnel " + (BX + xW) + "," + (BY + y0 + 14) +
		" crossing " + (BX + xE) + "," + (BY + y0 + 5));
}

/* every flat track-bit combination (63) */
function Combos(ox, oy) { for (local b = 1; b < 64; b++) bits(ox + 2 * ((b - 1) % 8), oy + 2 * ((b - 1) / 8), b); }

/* real layouts: diagonal double track crossed by an X double track, a horizontal-diagonal double crossed by a Y double,
   X/Y diamond, crossovers + scissors on X and on Y, half-tile foundations and sloped pieces */
function Layouts(ox, oy) {
	for (local k = 0; k <= 8; k++) { bits(ox + 1 + k, oy + k, W); bits(ox + 2 + k, oy + k, E | W); bits(ox + 3 + k, oy + k, E); }
	for (local x = 0; x <= 13; x++) { bits(ox + x, oy + 4, X); bits(ox + x, oy + 5, X); }
	for (local k = 0; k <= 8; k++) { bits(ox + 26 - k, oy + k, N); bits(ox + 25 - k, oy + k, S | N); bits(ox + 24 - k, oy + k, S); }
	for (local y = 0; y <= 9; y++) { bits(ox + 20, oy + y, Y); bits(ox + 21, oy + y, Y); }
	// diamond
	for (local x = 0; x <= 10; x++) { bits(ox + x, oy + 14, X); bits(ox + x, oy + 15, X); }
	for (local y = 11; y <= 18; y++) { bits(ox + 4, oy + y, Y); bits(ox + 5, oy + y, Y); }
	// crossovers on X
	for (local x = 0; x <= 14; x++) { bits(ox + x, oy + 21, X); bits(ox + x, oy + 22, X); }
	bits(ox + 3, oy + 21, S); bits(ox + 3, oy + 22, N);
	bits(ox + 7, oy + 21, E); bits(ox + 7, oy + 22, W);
	bits(ox + 11, oy + 21, S | E); bits(ox + 11, oy + 22, N | W);
	// crossovers on Y
	for (local y = 11; y <= 24; y++) { bits(ox + 18, oy + y, Y); bits(ox + 19, oy + y, Y); }
	bits(ox + 18, oy + 13, S); bits(ox + 19, oy + 13, N);
	bits(ox + 18, oy + 17, W); bits(ox + 19, oy + 17, E);
	bits(ox + 18, oy + 21, S | W); bits(ox + 19, oy + 21, N | E);
	// slopes: half-tile foundations (both parallel pieces) and the plain inclined pieces
	local corners = [[GSTile.SLOPE_N, N | S], [GSTile.SLOPE_S, N | S], [GSTile.SLOPE_W, W | E], [GSTile.SLOPE_E, W | E]];
	foreach (i, c in corners) { GSTile.RaiseTile(T(ox + 23 + 3 * i, oy + 13), c[0]); bits(ox + 23 + 3 * i, oy + 13, c[1]); }
	local singles = [[GSTile.SLOPE_N, S], [GSTile.SLOPE_S, N], [GSTile.SLOPE_W, E], [GSTile.SLOPE_E, W]];
	foreach (i, c in singles) { GSTile.RaiseTile(T(ox + 23 + 3 * i, oy + 16), c[0]); bits(ox + 23 + 3 * i, oy + 16, c[1]); }
	// inclined straights: a 3-tile ramp up and down on X and on Y
	raiseRect(ox + 25, oy + 20, ox + 27, oy + 21);
	for (local x = 23; x <= 29; x++) bits(ox + x, oy + 20, X);
	raiseRect(ox + 35, oy + 12, ox + 36, oy + 15);
	for (local y = 10; y <= 17; y++) bits(ox + 35, oy + y, Y);
}

/* connection-clarity patch: each row, left = connected, right (from +9) = deliberately NOT connected */
function Patch(ox, oy, rt, other) {
	GSRail.SetCurrentRailType(rt);
	local y = oy;
	// 1 straight meets straight / straight meets a crossing-axis piece
	bits(ox, y, X); bits(ox + 1, y, X); bits(ox + 2, y, X); bits(ox + 3, y, X);
	bits(ox + 9, y, X); bits(ox + 10, y, X); bits(ox + 11, y, Y); bits(ox + 12, y, Y);
	y += 3;
	// 2 straight into a curve / straight next to a curve on the wrong side
	bits(ox, y, X); bits(ox + 1, y, X); bits(ox + 2, y, E); bits(ox + 2, y + 1, Y); bits(ox + 2, y + 2, Y);
	bits(ox + 9, y, X); bits(ox + 10, y, X); bits(ox + 11, y, W); bits(ox + 11, y + 1, Y); bits(ox + 11, y + 2, Y);
	y += 4;
	// 3 screen-vertical diagonal: chained / same pieces on the wrong halves
	bits(ox, y, W); bits(ox + 1, y, E); bits(ox + 1, y + 1, W); bits(ox + 2, y + 1, E); bits(ox + 2, y + 2, W); bits(ox + 3, y + 2, E);
	bits(ox + 9, y, W); bits(ox + 10, y, W); bits(ox + 10, y + 1, E); bits(ox + 11, y + 1, E); bits(ox + 11, y + 2, W); bits(ox + 12, y + 2, W);
	y += 4;
	// 4 screen-horizontal diagonal: chained / broken
	bits(ox + 4, y, N); bits(ox + 3, y, S); bits(ox + 3, y + 1, N); bits(ox + 2, y + 1, S); bits(ox + 2, y + 2, N); bits(ox + 1, y + 2, S);
	bits(ox + 13, y, N); bits(ox + 12, y, N); bits(ox + 12, y + 1, S); bits(ox + 11, y + 1, S); bits(ox + 11, y + 2, N); bits(ox + 10, y + 2, N);
	y += 4;
	// 5 T-junction / a Y stub ending against the side of an X line
	bits(ox, y, X); bits(ox + 1, y, X | S); bits(ox + 2, y, X); bits(ox + 3, y, X); bits(ox + 1, y + 1, Y); bits(ox + 1, y + 2, Y);
	bits(ox + 9, y, X); bits(ox + 10, y, X); bits(ox + 11, y, X); bits(ox + 12, y, X); bits(ox + 10, y + 1, Y); bits(ox + 10, y + 2, Y);
	y += 4;
	// 6 straight into a straight / one-tile gap
	bits(ox, y, X); bits(ox + 1, y, X); bits(ox + 2, y, X); bits(ox + 3, y, X); bits(ox + 4, y, X);
	bits(ox + 9, y, X); bits(ox + 10, y, X); bits(ox + 12, y, X); bits(ox + 13, y, X);
	y += 2;
	// 7 same railtype end to end / this railtype end to end with the other one (incompatible)
	bits(ox, y, X); bits(ox + 1, y, X); bits(ox + 2, y, X); bits(ox + 3, y, X);
	bits(ox + 9, y, X); bits(ox + 10, y, X);
	GSRail.SetCurrentRailType(other); bits(ox + 11, y, X); bits(ox + 12, y, X); GSRail.SetCurrentRailType(rt);
	y += 2;
	// 8 track into a station / track against the side of a station on the other axis
	bits(ox, y, X); bits(ox + 1, y, X); chk(GSRail.BuildRailStation(T(ox + 2, y), GSRail.RAILTRACK_NE_SW, 1, 2, GSStation.STATION_NEW), "patch station");
	bits(ox + 9, y, X); bits(ox + 10, y, X); chk(GSRail.BuildRailStation(T(ox + 11, y), GSRail.RAILTRACK_NW_SE, 1, 2, GSStation.STATION_NEW), "patch station 2");
	y += 3;
	// 9 depot facing the track end / depot with its back to the track end
	bits(ox, y, X); bits(ox + 1, y, X); chk(GSRail.BuildRailDepot(T(ox + 2, y), T(ox + 1, y)), "patch depot");
	bits(ox + 9, y, X); bits(ox + 10, y, X); chk(GSRail.BuildRailDepot(T(ox + 11, y), T(ox + 12, y)), "patch depot 2");
	y += 2;
	// 10 diagonal pieces side by side: a parallel pair (both halves of a tile) / a crossing pair (N + W on one tile)
	bits(ox, y, N | S); bits(ox + 1, y, W | E); bits(ox + 2, y, N | E);
	bits(ox + 9, y, N | W); bits(ox + 10, y, S | E);
	GSLog.Info("SGFX PATCH rows end at y " + (BY + y));
}

function LevelAt(x1, y1, x2, y2, h) {   // in 8x8 chunks: one big LevelTiles stops at the terraform burst limit
	for (local cy = y1; cy <= y2; cy += 8) for (local cx = x1; cx <= x2; cx += 8) {
		local t = T(cx, cy);
		for (local i = 0; i < 12 && GSTile.GetMinHeight(t) < h; i++) GSTile.RaiseTile(t, GSTile.SLOPE_ELEVATED);
		for (local i = 0; i < 12 && GSTile.GetMaxHeight(t) > h; i++) GSTile.LowerTile(t, GSTile.SLOPE_ELEVATED);
		local ex = cx + 8 < x2 + 1 ? cx + 8 : x2 + 1, ey = cy + 8 < y2 + 1 ? cy + 8 : y2 + 1;
		chk(GSTile.LevelTiles(t, T(ex, ey)), "level " + cx + "," + cy);
	}
}
function Blocked() {   // tiles a company cannot clear (transmitters, lighthouses, industries)
	local n = 0;
	for (local y = -2; y <= 92; y += 1) for (local x = -2; x <= 76; x += 1) {
		local t = T(x, y);
		if (GSTile.IsWaterTile(t) || GSTile.IsCoastTile(t) || GSIndustry.IsValidIndustry(GSIndustry.GetIndustryID(t))) n++;
		else if (!GSTile.IsBuildable(t) && !GSTile.HasTreeOnTile(t) && !GSTown.IsValidTown(GSTile.GetTownAuthority(t)) && !GSRoad.IsRoadTile(t)) n++;
	}
	return n;
}
function WaitCompany() {
	for (local w = 0; w < 500; w++) {
		for (local c = GSCompany.COMPANY_FIRST; c <= GSCompany.COMPANY_LAST; c++)
			if (GSCompany.ResolveCompanyID(c) != GSCompany.COMPANY_INVALID) { GSLog.Info("SGFX company id " + c + " after " + w); return c; }
		GSController.Sleep(5);
	}
	GSLog.Warning("FAIL no company"); return 0;
}
function CheckRail::Start() {
	local cm = GSCompanyMode(WaitCompany());
	GSCompany.SetName("SovietGFX Check Co");
	GSRoad.SetCurrentRoadType(GSRoad.ROADTYPE_ROAD);
	local cx = GSMap.GetMapSizeX() / 2, cy = GSMap.GetMapSizeY() / 2;
	local mono = -1, mag = -1;
	foreach (r, _ in GSRailTypeList()) { local n = GSRail.GetName(r); if (n.find("Monorail") != null) mono = r; if (n.find("Maglev") != null) mag = r; }
	GSLog.Info("SGFX mono " + mono + " maglev " + mag);
	GSRail.SetCurrentRailType(mono);
	foreach (d in [[0, 0], [-10, 0], [0, -10], [10, 0], [0, 10], [-10, -10], [10, 10], [-20, 0], [0, -20], [20, 0]]) {
		BX = cx - 36 + d[0]; BY = cy - 44 + d[1];
		local n = Blocked();
		GSLog.Info("SGFX candidate " + BX + "," + BY + " blocked " + n);
		if (n == 0) break;
	}
	for (local y = -2; y <= 92; y++) for (local x = -2; x <= 76; x++) if (!GSTile.IsBuildable(T(x, y)) || GSTile.HasTreeOnTile(T(x, y))) GSTile.DemolishTile(T(x, y));
	LevelAt(-2, -2, 76, 92, 2);
	GSLog.Info("SGFX BASE " + BX + " " + BY);
	Net(0, 0, mono, ["'X2001' (Electric)", "'Millennium Z1' (Electric)"], 5, "monorail");
	Net(38, 0, mag, ["Lev1 'Leviathan' (Electric)", "Lev2 'Cyclops' (Electric)"], 10, "maglev");
	GSRail.SetCurrentRailType(mono); Combos(0, 36);
	GSRail.SetCurrentRailType(mag); Combos(18, 36);
	GSRail.SetCurrentRailType(mono); Layouts(38, 36);
	GSRail.SetCurrentRailType(mag); Layouts(38, 64);
	Patch(0, 54, mono, mag);
	Patch(19, 54, mag, mono);
	GSLog.Info("SGFX DONE");
	while (true) {
		this.Sleep(1500);
		foreach (v, _ in GSVehicleList()) GSLog.Info("SGFX veh " + v + " " + GSVehicle.GetName(v) + " state " + GSVehicle.GetState(v) + " at " + GSMap.GetTileX(GSVehicle.GetLocation(v)) + "," + GSMap.GetTileY(GSVehicle.GetLocation(v)) + " speed " + GSVehicle.GetCurrentSpeed(v));
	}
}
