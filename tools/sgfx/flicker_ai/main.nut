// FlickerTest: two double-track loop pairs (A and C) crossing each other twice (8 X-crossing tiles,
// with two-way signals round them), a 4 x 6 station with roofs on A's north side, a crossover,
// farms with fields next to the line, and one train running on each of the four loops.
// Logs "FLKT BASE bx by"; all coordinates below are relative to that corner.
class FlickerTest extends AIController {
	function Start();
}

BX <- 0; BY <- 0;
MODE <- 1;     // 1: station + X crossings + fields; 2: monorail / maglev loops with bridges, buses under them
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function chk(ok, what) { if (!ok) AILog.Warning(what + ": " + AIError.GetLastErrorString()); return ok; }

function Line(x0, y0, x1, y1) {
	// straight line of track from (x0,y0) to (x1,y1) inclusive (same x or same y)
	local p = (y0 == y1) ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE;
	local dx = x1 > x0 ? 1 : (x1 < x0 ? -1 : 0), dy = y1 > y0 ? 1 : (y1 < y0 ? -1 : 0);
	local x = x0, y = y0;
	while (true) {
		if (!AIRail.BuildRailTrack(T(x, y), p)) {
			local e = AIError.GetLastErrorString();
			if (e != "ERR_ALREADY_BUILT") AILog.Warning("track " + x + "," + y + ": " + e);
		}
		if (x == x1 && y == y1) break;
		x += dx; y += dy;
	}
}

// rectangle loop with single-tile 90 degree corners; skip = [y, xa, xb]: no track on row y for xa..xb
function Rect(x0, y0, x1, y1, skip, skip2 = null) {
	if (skip != null && skip[0] == y0) { Line(x0 + 1, y0, skip[1] - 1, y0); Line(skip[2] + 1, y0, x1 - 1, y0); }
	else Line(x0 + 1, y0, x1 - 1, y0);
	if (skip2 != null && skip2[0] == y1) { Line(x0 + 1, y1, skip2[1] - 1, y1); Line(skip2[2] + 1, y1, x1 - 1, y1); }
	else Line(x0 + 1, y1, x1 - 1, y1);
	Line(x0, y0 + 1, x0, y1 - 1);
	Line(x1, y0 + 1, x1, y1 - 1);
	chk(AIRail.BuildRailTrack(T(x0, y0), AIRail.RAILTRACK_SW_SE), "corner nw");
	chk(AIRail.BuildRailTrack(T(x1, y0), AIRail.RAILTRACK_NE_SE), "corner ne");
	chk(AIRail.BuildRailTrack(T(x0, y1), AIRail.RAILTRACK_NW_SW), "corner sw");
	chk(AIRail.BuildRailTrack(T(x1, y1), AIRail.RAILTRACK_NW_NE), "corner se");
}

// depot at (dx,dy) whose entrance faces the track tile (fx,fy) on an X line; joined with a curve
function Depot(dx, dy, fx, fy) {
	chk(AIRail.BuildRailDepot(T(dx, dy), T(fx, fy)), "depot " + dx + "," + dy);
	chk(AIRail.BuildRailTrack(T(fx, fy), dy < fy ? AIRail.RAILTRACK_NW_SW : AIRail.RAILTRACK_SW_SE), "depot link");
	return T(dx, dy);
}

function Train(depot, nwag) {
	local loco = null, wagon = null;
	local l = AIEngineList(AIVehicle.VT_RAIL);
	l.Valuate(AIEngine.GetMaxSpeed); l.Sort(AIList.SORT_BY_VALUE, false);
	foreach (e, _ in l) {
		if (!AIEngine.IsBuildable(e)) continue;
		if (AIEngine.IsWagon(e)) { if (wagon == null && AIEngine.CanRunOnRail(e, AIRail.GetCurrentRailType())) wagon = e; }
		else if (loco == null && AIEngine.HasPowerOnRail(e, AIRail.GetCurrentRailType())) loco = e;
	}
	local v = AIVehicle.BuildVehicle(depot, loco);
	if (!AIVehicle.IsValidVehicle(v)) { AILog.Warning("loco: " + AIError.GetLastErrorString()); return; }
	for (local i = 0; i < nwag; i++) {
		local w = AIVehicle.BuildVehicle(depot, wagon);
		if (AIVehicle.IsValidVehicle(w)) AIVehicle.MoveWagon(w, 0, v, AIVehicle.GetNumWagons(v) - 1);
	}
	AIVehicle.StartStopVehicle(v);
}

function Sig(x, y, fx, fy) {
	chk(AIRail.BuildSignal(T(x, y), T(fx, fy), AIRail.SIGNALTYPE_NORMAL_TWOWAY), "signal " + x + "," + y);
}

function Bridge(vt, x0, y0, x1, y1) {
	foreach (b in [1, 2, 9, 3, 6, 4, 7, 10, 5, 8, 0, 11, 12]) {
		if (!AIBridge.IsValidBridge(b)) continue;
		if (AIBridge.BuildBridge(vt, b, T(x0, y0), T(x1, y1))) { AILog.Info("bridge " + b + " " + AIBridge.GetName(b, vt) + " at " + x0 + "," + y0); return; }
	}
	AILog.Warning("bridge " + x0 + "," + y0 + ": " + AIError.GetLastErrorString());
}

function SetRail(name) {
	local l = AIRailTypeList();
	foreach (r, _ in l) if (AIRail.GetName(r).tolower().find(name) != null) { AIRail.SetCurrentRailType(r); return true; }
	AILog.Warning("no rail type " + name); return false;
}

function Mode2() {
	// monorail loop M (0,0)-(22,14), maglev loop G (26,0)-(48,14); each with a bridge in its north and
	// south side; a road loop (9,-3)-(35,17) passes under all four bridges; buses on it
	foreach (lp in [["mono", 0], ["mag", 26]]) {
		if (!SetRail(lp[0])) continue;
		local o = lp[1];
		Rect(o, 0, o + 22, 14, [0, o + 6, o + 12], [14, o + 6, o + 12]);
		Bridge(AIVehicle.VT_RAIL, o + 6, 0, o + 12, 0);
		Bridge(AIVehicle.VT_RAIL, o + 6, 14, o + 12, 14);
		local d = Depot(o + 3, -1, o + 3, 0);
		Train(d, 4);
	}
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	chk(AIRoad.BuildRoad(T(9, -3), T(35, -3)), "road n");
	chk(AIRoad.BuildRoad(T(9, 17), T(35, 17)), "road s");
	chk(AIRoad.BuildRoad(T(9, -3), T(9, 17)), "road w");
	chk(AIRoad.BuildRoad(T(35, -3), T(35, 17)), "road e");
	chk(AIRoad.BuildRoadDepot(T(20, -4), T(20, -3)), "road depot");
	local bus = null;
	local el = AIEngineList(AIVehicle.VT_ROAD);
	foreach (e, _ in el) if (AIEngine.IsBuildable(e) && AIEngine.GetRoadType(e) == AIRoad.ROADTYPE_ROAD && AIEngine.GetCargoType(e) == AICargoList().Begin()) { bus = e; break; }
	if (bus == null) foreach (e, _ in el) if (AIEngine.IsBuildable(e) && AIEngine.GetRoadType(e) == AIRoad.ROADTYPE_ROAD) { bus = e; break; }
	for (local i = 0; i < 4; i++) {
		local v = AIVehicle.BuildVehicle(T(20, -4), bus);
		if (AIVehicle.IsValidVehicle(v)) { AIVehicle.StartStopVehicle(v); AIController.Sleep(60); }
		else AILog.Warning("bus: " + AIError.GetLastErrorString());
	}
}

function FlickerTest::Start()
{
	AICompany.SetName("Flicker Test");
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	local rt = AIRailTypeList(); rt.Valuate(function(r) { return r; }); rt.Sort(AIList.SORT_BY_VALUE, true);
	AIRail.SetCurrentRailType(rt.Begin());
	local town = AITownList().Begin();
	local tl = AITown.GetLocation(town);
	BX = AIMap.GetTileX(tl) < 64 ? 70 : 10; BY = AIMap.GetTileY(tl) < 64 ? 70 : 10;
	AILog.Info("FLKT BASE " + BX + " " + BY);
	for (local x = -4; x <= 50; x++) for (local y = -4; y <= 34; y++) AITile.DemolishTile(T(x, y));
	local t0 = T(-4, -4);
	for (local i = 0; i < 4 && AITile.GetMinHeight(t0) < 2; i++) AITile.RaiseTile(t0, AITile.SLOPE_ELEVATED);
	chk(AITile.LevelTiles(t0, T(50, 34)), "level");
	if (MODE == 2) { Mode2(); AILog.Info("FLKT DONE"); while (true) this.Sleep(1000); }
	// farms (their fields reach the lines once the track is laid over them)
	local it = AIIndustryTypeList();
	foreach (ty, _ in it) {
		if (AIIndustryType.GetName(ty) != "Farm") continue;
		foreach (p in [[28, 2], [12, 21], [30, 14], [2, 22]]) {
			for (local k = 0; k < 6; k++) {
				if (AIIndustryType.BuildIndustry(ty, T(p[0] + k, p[1]))) { AILog.Info("farm at " + (p[0] + k) + "," + p[1]); break; }
			}
		}
	}
	// station 4 platforms x 6 along X on A's north side (platform tracks y = 0..3, A uses y = 0 and 1)
	chk(AIRail.BuildRailStation(T(8, 0), AIRail.RAILTRACK_NE_SW, 4, 6, AIStation.STATION_NEW), "station");
	// A: outer (0,0)-(24,16), inner (1,1)-(23,15); C: outer (18,8)-(42,28), inner (19,9)-(41,27)
	Rect(0, 0, 24, 16, [0, 8, 13]);
	Rect(1, 1, 23, 15, [1, 8, 13]);
	Rect(18, 8, 42, 28, null);
	Rect(19, 9, 41, 27, null);
	// a crossover pair between A's two south tracks, and between C's two east tracks
	chk(AIRail.BuildRailTrack(T(8, 15), AIRail.RAILTRACK_SW_SE), "xo1");
	chk(AIRail.BuildRailTrack(T(9, 16), AIRail.RAILTRACK_NW_NE), "xo2");
	chk(AIRail.BuildRailTrack(T(8, 16), AIRail.RAILTRACK_NW_SW), "xo3");
	chk(AIRail.BuildRailTrack(T(9, 15), AIRail.RAILTRACK_NE_SE), "xo4");
	// two-way block signals round both crossing groups
	Sig(24, 5, 24, 4); Sig(23, 5, 23, 4); Sig(24, 12, 24, 13); Sig(23, 12, 23, 13);
	Sig(21, 8, 20, 8); Sig(21, 9, 20, 9); Sig(27, 8, 28, 8); Sig(27, 9, 28, 9);
	Sig(15, 16, 14, 16); Sig(15, 15, 14, 15); Sig(22, 16, 23, 16); Sig(22, 15, 23, 15);
	Sig(18, 12, 18, 11); Sig(19, 12, 19, 11); Sig(18, 19, 18, 20); Sig(19, 19, 19, 20);
	Sig(4, 0, 3, 0); Sig(4, 1, 3, 1); Sig(17, 0, 18, 0); Sig(17, 1, 18, 1);
	// depots and trains
	local da = Depot(4, -1, 4, 0);
	local db = Depot(18, 2, 18, 1);
	local dc = Depot(30, 29, 30, 28);
	local dd = Depot(30, 26, 30, 27);
	foreach (d in [da, db, dc, dd]) Train(d, 5);
	// two small airports; aircraft shuttle between them over the lines and the crossings
	local ap = [T(16, -4), T(44, 30)];
	foreach (t in ap) chk(AIAirport.BuildAirport(t, AIAirport.AT_SMALL, AIStation.STATION_NEW), "airport");
	local pl = null;
	local al = AIEngineList(AIVehicle.VT_AIR);
	foreach (e, _ in al) if (AIEngine.IsBuildable(e) && AIEngine.GetPlaneType(e) != AIAirport.PT_BIG_PLANE) { pl = e; break; }
	for (local i = 0; i < 3 && pl != null; i++) {
		local v = AIVehicle.BuildVehicle(AIAirport.GetHangarOfAirport(ap[i % 2]), pl);
		if (!AIVehicle.IsValidVehicle(v)) { AILog.Warning("plane: " + AIError.GetLastErrorString()); continue; }
		AIOrder.AppendOrder(v, ap[(i + 1) % 2], AIOrder.OF_NONE);
		AIOrder.AppendOrder(v, ap[i % 2], AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
	}
	AILog.Info("FLKT DONE");
	while (true) this.Sleep(1000);
}
