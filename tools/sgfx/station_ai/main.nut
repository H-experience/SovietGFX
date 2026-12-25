// StationTest: railway stations for screenshots (tools/sgfx/yard.sh, station_ai). For both axes: 1, 2, 3, 4 and 8 platforms, 1 to 7 tiles
// long, built in one go, and 8 platforms built one at a time ("one": every platform gets the building). Every second track has a depot and a
// train that stands in the station waiting for a full load. Below that electrified rail, monorail and maglev, as far as the YEAR has them.
// Logs "YARD SPOT name x y": rx_P (axis x, P platforms, long ones), rxs_P (short ones), rx_one, e / m / g + axis for the other rail types.
class StationTest extends AIController { engines = null; function Start(); function Block(x, y, axis, n, len, one, trains); function Train(depot, st, len); }

BX <- 6; BY <- 6;
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }
XX <- AIRail.RAILTRACK_NE_SW; YY <- AIRail.RAILTRACK_NW_SE;
function at(x, y, axis, along, across) { return axis == 0 ? AIMap.GetTileIndex(BX + x + along, BY + y + across) : AIMap.GetTileIndex(BX + x + across, BY + y + along); }

function StationTest::Train(depot, st, len)
{
	local rt = AIRail.GetCurrentRailType();
	local es = AIEngineList(AIVehicle.VT_RAIL);
	es.Valuate(AIEngine.IsBuildable); es.KeepValue(1);
	local ws = AIList(); ws.AddList(es);
	es.Valuate(AIEngine.IsWagon); es.KeepValue(0);
	es.Valuate(AIEngine.HasPowerOnRail, rt); es.KeepValue(1);
	es.Valuate(AIEngine.GetRailType); es.KeepValue(rt);
	ws.Valuate(AIEngine.IsWagon); ws.KeepValue(1);
	ws.Valuate(AIEngine.CanRunOnRail, rt); ws.KeepValue(1);
	if (es.Count() == 0 || ws.Count() == 0) return false;
	es.Valuate(AIBase.RandItem); ws.Valuate(AIBase.RandItem);
	es.Sort(AIList.SORT_BY_VALUE, true); ws.Sort(AIList.SORT_BY_VALUE, true);
	local v = AIVehicle.BuildVehicle(depot, es.Begin());
	if (!chk(AIVehicle.IsValidVehicle(v), "engine")) return false;
	local e = ws.Begin();
	while (AIVehicle.GetLength(v) + 8 <= 16 * len) {
		local w = AIVehicle.BuildVehicle(depot, e);
		if (!AIVehicle.IsValidVehicle(w) || !AIVehicle.MoveWagon(w, 0, v, AIVehicle.GetNumWagons(v) - 1)) break;
	}
	while (AIVehicle.GetLength(v) > 16 * len && AIVehicle.GetNumWagons(v) > 1) AIVehicle.SellWagon(v, AIVehicle.GetNumWagons(v) - 1);
	chk(AIOrder.AppendOrder(v, st, AIOrder.OF_FULL_LOAD), "order");
	chk(AIVehicle.StartStopVehicle(v), "start");
	return true;
}

function StationTest::Block(x, y, axis, n, len, one, trains)
{
	for (local p = 0; p < n; p++) for (local u = 0; u < len + 2; u++) if (!AITile.IsBuildable(at(x, y, axis, u, p))) AITile.DemolishTile(at(x, y, axis, u, p));
	local dir = axis == 0 ? XX : YY, what = "axis " + axis + " " + n + "x" + len;
	if (one) for (local p = 0; p < n; p++) chk(AIRail.BuildRailStation(at(x, y, axis, 0, p), dir, 1, len, p == 0 ? AIStation.STATION_NEW : AIStation.STATION_JOIN_ADJACENT), what + " platform " + p);
	else chk(AIRail.BuildRailStation(at(x, y, axis, 0, 0), dir, n, len, AIStation.STATION_NEW), what);
	for (local p = 0; p < n; p++) {
		chk(AIRail.BuildRailTrack(at(x, y, axis, len, p), dir), what + " track");
		if (p % 2 != 0 || !trains) continue;
		local d = at(x, y, axis, len + 1, p);
		if (chk(AIRail.BuildRailDepot(d, at(x, y, axis, len, p)), what + " depot")) this.Train(d, at(x, y, axis, 0, p), len);
	}
}

function spot(name, x, y, axis, along, across) { local t = at(x, y, axis, along, across); AILog.Info("YARD SPOT " + name + " " + AIMap.GetTileX(t) + " " + AIMap.GetTileY(t)); }

function StationTest::Start()
{
	AICompany.SetName("Station Test");
	local rail = null, elec = null, mono = null, mag = null;
	foreach (rt, _ in AIRailTypeList()) {
		local n = AIRail.GetName(rt).tolower();
		if (n.find("mono") != null) mono = rt; else if (n.find("maglev") != null) mag = rt; else if (n.find("electri") != null) elec = rt; else rail = rt;
	}
	for (local axis = 0; axis < 2; axis++) {
		local a = axis == 0 ? "x" : "y", X = axis == 0 ? 0 : 133, Y = 0;
		AIRail.SetCurrentRailType(rail);
		local row = 0;                       // across
		foreach (n in [1, 2, 3, 4, 8]) {
			local u = 0;
			for (local len = 7; len > 0; len--) {
				this.Block(X + (axis == 0 ? u : row), Y + (axis == 0 ? row : u), axis, n, len, false, true);
				u += len + 3;
			}
			spot("r" + a + "_" + n, X + (axis == 0 ? 0 : row), Y + (axis == 0 ? row : 0), axis, 8, n / 2);
			spot("r" + a + "s_" + n, X + (axis == 0 ? 0 : row), Y + (axis == 0 ? row : 0), axis, 34, n / 2);
			row += n + 3;
		}
		local o = [X + (axis == 0 ? 0 : row), Y + (axis == 0 ? row : 0)];
		this.Block(o[0], o[1], axis, 8, 7, true, true);
		spot("r" + a + "_one", o[0], o[1], axis, 4, 4);
		row += 12;
		foreach (i, rt in [elec, mono, mag]) {
			if (rt == null) continue;
			AIRail.SetCurrentRailType(rt);
			local p = [X + (axis == 0 ? 0 : row), Y + (axis == 0 ? row : 0)], u = 0;
			foreach (b in [[4, 6, false], [3, 3, false], [5, 5, true], [1, 2, false]]) {
				this.Block(p[0] + (axis == 0 ? u : 0), p[1] + (axis == 0 ? 0 : u), axis, b[0], b[1], b[2], true);
				u += b[1] + 3;
			}
			spot(["e", "m", "g"][i] + a, p[0], p[1], axis, 10, 2);
			row += 8;
		}
	}
	this.Sleep(1500);                         // the trains drive in
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
