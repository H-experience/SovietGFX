// VehYard: every road vehicle and every engine the climate has, moving (tools/sgfx/yard.sh, veh_ai).
// Road ring: bends, a crossing, a hump on both axes, a drive-through stop, a bay stop, a depot; lorries go round both ways.
// Rail loops (one each for steam and diesel, electric, monorail, maglev): octagons with all eight headings, a hump on both axes,
// block signals; every engine pulls three wagons. For another company colour copy the folder and change COLOUR.
// Logs "YARD SPOT name x y", "FAIL what: error", "YARD DONE". Photograph the loops whole: SIZE=7200x3700; the ring: SIZE=4600x2400.
class VehYard extends AIController { function Start(); function Road(x0, y0, n); function Loop(x0, y0, L, m, test); }

COLOUR <- AICompany.COLOUR_RED;
function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }
function spot(name, x, y) { AILog.Info("YARD SPOT " + name + " " + x + " " + y); }

// a hump one level high: slopes at 0 and len - 1 along the axis (0 = X), flat between
function Hump(x, y, axis, len)
{
	local at = function(a) : (x, y, axis) { return axis == 0 ? T(x + a, y) : T(x, y + a); };
	local h0 = AITile.GetMinHeight(at(0));
	for (local a = 1; a < len - 1; a++)
		foreach (c in [[AITile.SLOPE_N, AITile.CORNER_N], [AITile.SLOPE_E, AITile.CORNER_E], [AITile.SLOPE_S, AITile.CORNER_S], [AITile.SLOPE_W, AITile.CORNER_W]])
			if (AITile.GetCornerHeight(at(a), c[1]) <= h0) chk(AITile.RaiseTile(at(a), c[0]), "raise");
}

function VehYard::Road(x0, y0, n)
{
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	Hump(x0 + 3, y0, 0, 4);
	Hump(x0 + n, y0 + 3, 1, 4);
	local c = [T(x0, y0), T(x0 + n, y0), T(x0 + n, y0 + n), T(x0, y0 + n)];
	for (local i = 0; i < 4; i++) chk(AIRoad.BuildRoad(c[i], c[(i + 1) % 4]), "ring road");
	chk(AIRoad.BuildRoad(T(x0, y0 + 9), T(x0 + 9, y0 + 9)), "cross road");
	chk(AIRoad.BuildRoad(T(x0 + 9, y0 + 9), T(x0 + 9, y0 + n)), "cross road");
	local stop = T(x0 + 5, y0 + n), bay = T(x0 + 5, y0 + 8), depot = T(x0 + 12, y0 + n - 1), bus = T(x0 + 7, y0 + n);
	chk(AIRoad.BuildDriveThroughRoadStation(stop, T(x0 + 4, y0 + n), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "lorry stop");
	chk(AIRoad.BuildDriveThroughRoadStation(bus, T(x0 + 6, y0 + n), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "bus stop");
	chk(AIRoad.BuildRoadStation(bay, T(x0 + 5, y0 + 9), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "bay");
	chk(AIRoad.BuildRoad(bay, T(x0 + 5, y0 + 9)), "bay road");
	chk(AIRoad.BuildRoadDepot(depot, T(x0 + 12, y0 + n)), "depot");
	chk(AIRoad.BuildRoad(depot, T(x0 + 12, y0 + n)), "depot road");
	spot("road", x0 + n / 2, y0 + n / 2);
	local l = AIEngineList(AIVehicle.VT_ROAD);
	l.Valuate(function(e) { return e; });
	l.Sort(AIList.SORT_BY_VALUE, true);
	local i = 0;
	foreach (e, _ in l) {
		if (!AIEngine.IsBuildable(e) || AIEngine.GetRoadType(e) != AIRoad.ROADTYPE_ROAD) continue;
		local v = AIVehicle.BuildVehicle(depot, e);
		if (!chk(AIVehicle.IsValidVehicle(v), "build " + AIEngine.GetName(e))) continue;
		local lorry = !AICargo.HasCargoClass(AIEngine.GetCargoType(e), AICargo.CC_PASSENGERS);
		foreach (t in i % 3 == 0 ? [lorry ? stop : bus, depot] : i % 3 == 1 || !lorry ? [] : [bay, stop])      // a third roams freely
			chk(AIOrder.AppendOrder(v, t, AIOrder.OF_NONE), "order");
		AIVehicle.StartStopVehicle(v);
		i++;
		this.Sleep(35);
	}
	AILog.Info(i + " road vehicles");
}

// edges: 0 NE (-x), 1 SE (+y), 2 SW (+x), 3 NW (-y); headings 0 +X, 1 +Y, 2 -X, 3 -Y
DX <- [1, 0, -1, 0]; DY <- [0, 1, 0, -1]; OUT <- [2, 1, 0, 3]; IN <- [0, 3, 2, 1];
function Piece(a, b)
{
	local k = a < b ? a * 4 + b : b * 4 + a;
	return k == 2 ? AIRail.RAILTRACK_NE_SW : k == 7 ? AIRail.RAILTRACK_NW_SE : k == 3 ? AIRail.RAILTRACK_NW_NE :
		k == 6 ? AIRail.RAILTRACK_SW_SE : k == 11 ? AIRail.RAILTRACK_NW_SW : AIRail.RAILTRACK_NE_SE;
}

// straights of L tiles, diagonals of m (odd) pieces; engines: those for which test(e) is true
function VehYard::Loop(x0, y0, L, m, test)
{
	local x = x0, y = y0, h = 0, came = IN[0], signals = [], prev = T(x0 - 1, y0);
	Hump(x0 + L - 5, y0, 0, 4);
	Hump(x0 + L + (m - 1) / 2, y0 + (m + 1) / 2 + L - 6, 1, 4);
	for (local side = 0; side < 4; side++) {
		for (local i = 0; i < L + m; i++) {
			local h2 = (side + 1) % 4, mv = i < L ? h : (i - L) % 2 == 0 ? h2 : h;
			chk(AIRail.BuildRailTrack(T(x, y), Piece(came, OUT[mv])), "track");
			if ((i < L && i % 3 == 1 && !(side == 0 && i < 7) && AITile.GetSlope(T(x, y)) == AITile.SLOPE_FLAT) || i == L + 4) signals.append([T(x, y), prev]);
			prev = T(x, y);
			x += DX[mv]; y += DY[mv]; came = IN[mv];
		}
		h = (side + 1) % 4;
	}
	if (x != x0 || y != y0) AILog.Warning("FAIL loop did not close");
	foreach (s in signals) chk(AIRail.BuildSignal(s[0], s[1], AIRail.SIGNALTYPE_NORMAL), "signal");
	local front = T(x0 + 3, y0), depot = T(x0 + 3, y0 - 1);
	chk(AIRail.BuildRailDepot(depot, front), "depot");
	chk(AIRail.BuildRailTrack(front, AIRail.RAILTRACK_NW_SW), "depot track");
	local rt = AIRail.GetCurrentRailType(), wagons = [];
	local l = AIEngineList(AIVehicle.VT_RAIL);
	l.Valuate(function(e) { return e; });
	l.Sort(AIList.SORT_BY_VALUE, true);
	foreach (e, _ in l) if (AIEngine.IsBuildable(e) && AIEngine.IsWagon(e) && AIEngine.CanRunOnRail(e, rt)) wagons.append(e);
	local n = 0;
	foreach (e, _ in l) {
		if (!AIEngine.IsBuildable(e) || AIEngine.IsWagon(e) || !AIEngine.HasPowerOnRail(e, rt) || !test(e)) continue;
		local v = AIVehicle.BuildVehicle(depot, e);
		if (!chk(AIVehicle.IsValidVehicle(v), "build " + AIEngine.GetName(e))) continue;
		for (local k = 0; k < 3; k++) {
			local w = AIVehicle.BuildVehicle(depot, wagons[k == 0 ? 0 : (2 * n + k) % wagons.len()]);
			if (chk(AIVehicle.IsValidVehicle(w), "wagon")) AIVehicle.MoveWagon(w, 0, v, 0);
		}
		chk(AIVehicle.StartStopVehicle(v), "start " + AIEngine.GetName(e));
		AILog.Info("train " + AIEngine.GetName(e));
		n++;
		this.Sleep(110);
	}
}

function VehYard::Start()
{
	AICompany.SetName("Vehicle Yard");
	AICompany.SetPrimaryLiveryColour(AICompany.LS_DEFAULT, COLOUR);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	local rts = AIRailTypeList();
	rts.Valuate(function(r) { return r; });
	rts.Sort(AIList.SORT_BY_VALUE, true);
	local L = 14, m = 7, k = 0;
	local names = ["rail", "electric", "mono", "maglev"];
	foreach (rt, _ in rts) {
		AIRail.SetCurrentRailType(rt);
		local x0 = 12 + 40 * (k % 2), y0 = 12 + 40 * (k / 2);
		spot(names[k], x0 + L / 2, y0 + (L + m) / 2);
		this.Loop(x0, y0, L, m, k == 1 ? function(e) { return !AIEngine.HasPowerOnRail(e, 0); } : function(e) { return true; });
		k++;
	}
	this.Road(100, 12, 16);
	this.Sleep(400);
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
