// BridgeYard: every bridge type (tools/sgfx/yard.sh, bridge_ai), one row each, with a vehicle running over it.
// Eight blocks: rail, road, monorail, maglev on the X axis (rx ox mx gx) and on the Y axis (ry oy my gy). In a row, as far as the type allows:
// bridges of 3, 4, 5, 6 and 8 tiles on flat land, one over a dip one level deep (sloped heads), one of 9 tiles over a valley three deep.
// Logs "YARD SPOT name x y" per block (SIZE=11600x6000), "FAIL what: error", "YARD DONE".
class BridgeYard extends AIController { h0 = 0; function Start(); function Row(at, type, road, engine, wagon); }

L <- 50; W <- 39;                                    // a block: tiles along and across
function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }

function Down(t, h)                                  // all four corners of a tile down to height h
{
	foreach (c in [[AITile.SLOPE_N, AITile.CORNER_N], [AITile.SLOPE_E, AITile.CORNER_E], [AITile.SLOPE_S, AITile.CORNER_S], [AITile.SLOPE_W, AITile.CORNER_W]])
		while (AITile.GetCornerHeight(t, c[1]) > h) if (!chk(AITile.LowerTile(t, c[0]), "lower")) return;
}

function BridgeYard::Row(at, type, road, engine, wagon)
{
	local vt = road ? AIVehicle.VT_ROAD : AIVehicle.VT_RAIL, what = "type " + type + " ";
	local lo = AIBridge.GetMinLength(type), hi = AIBridge.GetMaxLength(type), x = 2, spans = [];
	foreach (n in [3, 4, 5, 6, 8]) {
		if (n >= lo && n <= hi) spans.append([x, x + n - 1]);
		if (n <= hi) x += n + 1;
	}
	local n = lo > 4 ? lo : 4;
	for (local a = 1; a < n - 1; a++) Down(at(x + a), this.h0 - 1);
	spans.append([x, x + n - 1]);
	x += n;
	if (hi >= 9) { spans.append([39, 47]); x = 48; }
	local free = array(x + 2, true);
	foreach (s in spans) {
		chk(AIBridge.BuildBridge(vt, type, at(s[0]), at(s[1])), what + (s[1] - s[0] + 1));
		for (local a = s[0]; a <= s[1]; a++) free[a] = false;
	}
	if (road) {
		for (local a = 0; a <= x; a++) if (free[a] || free[a + 1]) AIRoad.BuildRoad(at(a), at(a + 1));
		chk(AIRoad.BuildRoadDepot(at(0), at(1)), what + "depot");
		chk(AIRoad.BuildRoadDepot(at(x + 1), at(x)), what + "depot");
		AIRoad.BuildRoad(at(0), at(1)); AIRoad.BuildRoad(at(x), at(x + 1));
	} else {
		local track = AIMap.GetTileY(at(0)) == AIMap.GetTileY(at(1)) ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE;
		for (local a = 1; a <= x; a++) if (free[a]) chk(AIRail.BuildRailTrack(at(a), track), what + "track");
		chk(AIRail.BuildRailDepot(at(0), at(1)), what + "depot");
		chk(AIRail.BuildRailDepot(at(x + 1), at(x)), what + "depot");
	}
	local v = AIVehicle.BuildVehicle(at(0), engine);
	if (!chk(AIVehicle.IsValidVehicle(v), what + "vehicle")) return;
	if (!road) for (local k = 0; k < 3; k++) {
		local w = AIVehicle.BuildVehicle(at(0), wagon);
		if (chk(AIVehicle.IsValidVehicle(w), what + "wagon")) AIVehicle.MoveWagon(w, 0, v, 0);
	}
	chk(AIOrder.AppendOrder(v, at(x + 1), AIOrder.OF_NONE), what + "order");
	chk(AIOrder.AppendOrder(v, at(0), AIOrder.OF_NONE), what + "order");
	chk(AIVehicle.StartStopVehicle(v), what + "start");
}

function BridgeYard::Start()
{
	AICompany.SetName("Bridge Yard");
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	this.h0 = AITile.GetMinHeight(T(5, 5));
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	local rts = AIRailTypeList(), rail = [];
	rts.Valuate(function(r) { return r; });
	rts.Sort(AIList.SORT_BY_VALUE, true);
	foreach (rt, _ in rts) rail.append(rt);
	local kinds = [["r", rail[0]], ["o", -1], ["m", rail[rail.len() - 2]], ["g", rail[rail.len() - 1]]];
	for (local axis = 0; axis < 2; axis++) foreach (k, kind in kinds) {
		local road = kind[1] < 0, x0 = axis == 0 ? 6 : 60 + k * (W + 8), y0 = axis == 0 ? 6 + k * (W + 8) : 6;
		local tile = function(a, c) : (axis, x0, y0) { return axis == 0 ? T(x0 + a, y0 + c) : T(x0 + c, y0 + a); };
		if (!road) AIRail.SetCurrentRailType(kind[1]);
		for (local d = 1; d <= 3; d++)               // the valley: slopes at 39..41 and 45..47
			for (local c = d - 2; c < W - d; c++) for (local a = 39 + d; a <= 47 - d; a++) Down(tile(a, c), this.h0 - d);
		local l = AIEngineList(road ? AIVehicle.VT_ROAD : AIVehicle.VT_RAIL), engines = [], wagon = null;
		l.Valuate(function(e) { return e; });
		l.Sort(AIList.SORT_BY_VALUE, true);
		foreach (e, _ in l) {
			if (!AIEngine.IsBuildable(e)) continue;
			if (road) { if (AIEngine.GetRoadType(e) == AIRoad.ROADTYPE_ROAD) engines.append(e); }
			else if (AIEngine.IsWagon(e)) { if (wagon == null && AIEngine.CanRunOnRail(e, kind[1])) wagon = e; }
			else if (AIEngine.HasPowerOnRail(e, kind[1])) engines.append(e);
		}
		for (local type = 0; type < 13; type++) {
			local c = 1 + 3 * type;
			this.Row(function(a) : (tile, c) { return tile(a, c); }, type, road, engines[type % engines.len()], wagon);
		}
		local t = tile(L / 2, W / 2);
		AILog.Info("YARD SPOT " + kind[0] + (axis == 0 ? "x" : "y") + " " + AIMap.GetTileX(t) + " " + AIMap.GetTileY(t));
	}
	this.Sleep(300);
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
