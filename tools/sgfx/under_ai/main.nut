// UnderTest: what stands under a bridge (tools/sgfx/under_yard.sh, under_ai): every bridge type over tracks, roads and canals.
// Eight blocks: rail, road, monorail, people mover on the X axis (rx ox mx gx) and on the Y axis (ry oy my gy). A block has 13 rows, one per bridge type.
// In a row: bridges of 3, 4, 5, 6 and 8 tiles on flat land over a track, a road, a canal and a track, a diagonal track, two tracks + road + canal; then one of
// 9 tiles over a valley four levels deep and one of 7 over two levels, ways at the bottom and across the slopes, and one of 4 with sloped heads over a dip.
// Between the last two rows an aqueduct crosses the deep valley and the dip. Lengths a type can't have are built as the wooden type. A vehicle runs over every row, trains under them.
// Logs "YARD SPOT name x y" (<block>1 and <block>2: the two halves), "FAIL what: error", "YARD DONE".
class UnderTest extends AIController { h0 = 0; function Start(); function Row(at, type, kind, engine, wagon); }

W <- 38; END <- 60;
SPANS <- [[2, 4], [6, 9], [11, 15], [17, 22], [24, 31], [35, 43], [47, 53], [56, 59]];
RAILS <- [3, 14, 25, 26, 39, 41, 51, 57]; ROADS <- [7, 28, 37, 50, 58]; CANALS <- [12, 30];
function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }

function Down(t, h)                                  // all four corners of a tile down to height h
{
	foreach (c in [[AITile.SLOPE_N, AITile.CORNER_N], [AITile.SLOPE_E, AITile.CORNER_E], [AITile.SLOPE_S, AITile.CORNER_S], [AITile.SLOPE_W, AITile.CORNER_W]])
		while (AITile.GetCornerHeight(t, c[1]) > h) if (!chk(AITile.LowerTile(t, c[0]), "lower")) return;
}

function UnderTest::Row(at, type, kind, engine, wagon)
{
	local road = kind < 0, vt = road ? AIVehicle.VT_ROAD : AIVehicle.VT_RAIL, what = "type " + type + " ", free = array(END + 2, true);
	foreach (s in SPANS) {
		local n = s[1] - s[0] + 1, t = n >= AIBridge.GetMinLength(type) && n <= AIBridge.GetMaxLength(type) ? type : 0;
		chk(AIBridge.BuildBridge(vt, t, at(s[0]), at(s[1])), what + n);
		for (local a = s[0]; a <= s[1]; a++) free[a] = false;
	}
	if (road) {
		for (local a = 0; a <= END; a++) if (free[a] || free[a + 1]) AIRoad.BuildRoad(at(a), at(a + 1));
		chk(AIRoad.BuildRoadDepot(at(0), at(1)), what + "depot");
		AIRoad.BuildRoad(at(0), at(1));
	} else {
		local track = AIMap.GetTileY(at(0)) == AIMap.GetTileY(at(1)) ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE;
		for (local a = 1; a <= END; a++) if (free[a]) chk(AIRail.BuildRailTrack(at(a), track), what + "track");
		chk(AIRail.BuildRailDepot(at(0), at(1)), what + "depot");
	}
	local v = AIVehicle.BuildVehicle(at(0), engine);
	if (!chk(AIVehicle.IsValidVehicle(v), what + "vehicle")) return;
	if (!road && wagon != null) for (local k = 0; k < 3; k++) {
		local w = AIVehicle.BuildVehicle(at(0), wagon);
		if (chk(AIVehicle.IsValidVehicle(w), what + "wagon")) AIVehicle.MoveWagon(w, 0, v, 0);
	}
	AIVehicle.StartStopVehicle(v);
}

function UnderTest::Start()
{
	AICompany.SetName("Under Test");
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	this.h0 = AITile.GetMinHeight(T(5, 5));
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	local rts = AIRailTypeList(), rail = [];
	rts.Valuate(function(r) { return r; });
	rts.Sort(AIList.SORT_BY_VALUE, true);
	foreach (rt, _ in rts) rail.append(rt);
	local kinds = [["r", rail[0]], ["o", -1], ["m", rail[rail.len() - 2]], ["g", rail[rail.len() - 1]]];
	for (local axis = 0; axis < 2; axis++) foreach (k, kind in kinds) {
		local x0 = axis == 0 ? 6 : 72 + k * 46, y0 = axis == 0 ? 8 + k * 46 : 6;
		local tile = function(a, c) : (axis, x0, y0) { return axis == 0 ? T(x0 + a, y0 + c) : T(x0 + c, y0 + a); };
		foreach (v in [[35, 43, 4], [47, 53, 2], [56, 59, 1]]) for (local d = 1; d <= v[2]; d++) {
			local q = v[2] == 2 ? 1 : 0;             // two levels: the heads stand on flat land
			for (local c = 0; c < W; c++) for (local a = v[0] + d + q; a <= v[1] - d - q; a++) Down(tile(a, c), this.h0 - d);
		}
		local l = AIEngineList(kind[1] < 0 ? AIVehicle.VT_ROAD : AIVehicle.VT_RAIL), engines = [], wagon = null, below = null;
		l.Valuate(function(e) { return e; });
		l.Sort(AIList.SORT_BY_VALUE, true);
		foreach (e, _ in l) {
			if (!AIEngine.IsBuildable(e)) continue;
			if (kind[1] < 0) { if (AIEngine.GetRoadType(e) == AIRoad.ROADTYPE_ROAD) engines.append(e); }
			else if (AIEngine.IsWagon(e)) { if (wagon == null && AIEngine.CanRunOnRail(e, kind[1])) wagon = e; }
			else if (AIEngine.HasPowerOnRail(e, kind[1])) engines.append(e);
		}
		foreach (e, _ in AIEngineList(AIVehicle.VT_RAIL)) if (AIEngine.IsBuildable(e) && !AIEngine.IsWagon(e) && AIEngine.HasPowerOnRail(e, rail[0])) below = e;
		if (kind[1] >= 0) AIRail.SetCurrentRailType(kind[1]);
		for (local type = 0; type < 13; type++) {
			local c = 1 + 3 * type;
			this.Row(function(a) : (tile, c) { return tile(a, c); }, type, kind[1], engines[type % engines.len()], wagon);
		}
		foreach (s in [[35, 43], [56, 59]]) chk(AIBridge.BuildBridge(AIVehicle.VT_WATER, 0, tile(s[0], 35), tile(s[1], 35)), "aqueduct");
		AIRail.SetCurrentRailType(rail[0]);
		local across = axis == 0 ? AIRail.RAILTRACK_NW_SE : AIRail.RAILTRACK_NE_SW;
		foreach (a in RAILS) for (local c = a == 3 || a == 39 ? 1 : 0; c < W; c++) chk(AIRail.BuildRailTrack(tile(a, c), across), "under " + a);
		foreach (a in ROADS) chk(AIRoad.BuildRoad(tile(a, 0), tile(a, W - 1)), "road under " + a);
		foreach (a in CANALS) for (local c = 0; c < W; c++) chk(AIMarine.BuildCanal(tile(a, c)), "canal " + a);
		local path = [], a = 18, s = 1;              // the diagonal: to and fro between the piers
		for (local c = 0; c < W; c++) { path.append([a, c]); if (c % 4 != 3) { a += s; path.append([a, c]); } else s = -s; }
		for (local i = 1; i < path.len() - 1; i++) chk(AIRail.BuildRail(tile(path[i - 1][0], path[i - 1][1]), tile(path[i][0], path[i][1]), tile(path[i + 1][0], path[i + 1][1])), "diagonal");
		foreach (a in [3, 39]) {
			if (!chk(AIRail.BuildRailDepot(tile(a, 0), tile(a, 1)), "depot below")) continue;
			for (local i = 0; i < 4; i++) { local v = AIVehicle.BuildVehicle(tile(a, 0), below); if (chk(AIVehicle.IsValidVehicle(v), "train below")) AIVehicle.StartStopVehicle(v); if (i < 3) this.Sleep(60); }
		}
		foreach (i, a in [16, 46]) { local t = tile(a, W / 2); AILog.Info("YARD SPOT " + kind[0] + (axis == 0 ? "x" : "y") + (i + 1) + " " + AIMap.GetTileX(t) + " " + AIMap.GetTileY(t) + " big 9000x4700"); }
	}
	this.Sleep(400);
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
