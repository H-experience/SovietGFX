/* Depots of every rail and road type in all four directions, with vehicles going in and out all the time (yard.sh, garage_ai).
 * One row per type, along x: gates to the NE, SE, SW, NW. Spots: rail0_ne ... rail3_nw, road0_ne ..., tram0_ne ... */
class GarageTest extends AIController { function Start(); function Rail(rt, row); function Road(name, rt, row); }

DIRS <- [["ne", -1, 0], ["se", 0, 1], ["sw", 1, 0], ["nw", 0, -1]];
function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }
function spot(name, x, y) { AILog.Info("YARD SPOT " + name + " " + x + " " + y); }
function cell(k, row) { return [22 + 18 * k, 14 + 17 * row]; }

function run(v, stop, depot) {
	AIOrder.AppendOrder(v, stop, AIOrder.OF_NONE);
	AIOrder.AppendOrder(v, depot, AIOrder.OF_NONE);
	chk(AIVehicle.StartStopVehicle(v), "start");
}

function GarageTest::Rail(rt, row)
{
	AIRail.SetCurrentRailType(rt);
	local es = AIEngineList(AIVehicle.VT_RAIL);
	es.Valuate(function(e, rt) { return AIEngine.IsBuildable(e) && !AIEngine.IsWagon(e) && AIEngine.CanRunOnRail(e, rt) && AIEngine.HasPowerOnRail(e, rt) ? 1 : 0; }, rt);
	es.KeepValue(1);
	es.Valuate(AIEngine.GetMaxSpeed); es.Sort(AIList.SORT_BY_VALUE, true);         // slow ones: more often caught in the gate
	local ws = AIEngineList(AIVehicle.VT_RAIL);
	ws.Valuate(function(e, rt) { return AIEngine.IsBuildable(e) && AIEngine.IsWagon(e) && AIEngine.CanRunOnRail(e, rt) ? 1 : 0; }, rt);
	ws.KeepValue(1);
	foreach (k, d in DIRS) {
		local c = cell(k, row), x = c[0], y = c[1], what = AIRail.GetName(rt) + " " + d[0];
		local at = function(i) : (x, y, d) { return T(x + d[1] * i, y + d[2] * i); };
		local track = d[1] != 0 ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE;
		chk(AIRail.BuildRailDepot(at(0), at(1)), what + " depot");
		for (local i = 1; i < 4; i++) chk(AIRail.BuildRailTrack(at(i), track), what + " track");
		local first = d[1] + d[2] > 0 ? at(4) : at(6);
		chk(AIRail.BuildRailStation(first, track, 1, 3, AIStation.STATION_NEW), what + " station");
		local v = AIVehicle.BuildVehicle(at(0), es.Begin());
		if (chk(AIVehicle.IsValidVehicle(v), what + " engine")) {
			for (local i = 0; i < 3 && !ws.IsEmpty(); i++) {
				local w = AIVehicle.BuildVehicle(at(0), ws.Begin());
				if (AIVehicle.IsValidVehicle(w)) AIVehicle.MoveWagon(w, 0, v, 0);
			}
			run(v, at(4), at(0));
		}
		spot("rail" + rt + "_" + d[0], x + d[1], y + d[2]);
	}
}

function GarageTest::Road(name, rt, row)
{
	AIRoad.SetCurrentRoadType(rt);
	local es = AIEngineList(AIVehicle.VT_ROAD), bus = null, lorry = null;
	es.Valuate(AIEngine.GetMaxSpeed); es.Sort(AIList.SORT_BY_VALUE, true);
	foreach (e, _ in es) {
		if (!AIEngine.IsBuildable(e) || !AIEngine.CanRunOnRoad(e, rt)) continue;
		if (AICargo.HasCargoClass(AIEngine.GetCargoType(e), AICargo.CC_PASSENGERS)) { if (bus == null) bus = e; } else if (lorry == null) lorry = e;
	}
	foreach (k, d in DIRS) {
		local c = cell(k, row), x = c[0], y = c[1], what = name + " " + d[0];
		local at = function(i) : (x, y, d) { return T(x + d[1] * i, y + d[2] * i); };
		chk(AIRoad.BuildRoad(at(1), at(6)), what + " road");
		chk(AIRoad.BuildRoadDepot(at(0), at(1)), what + " depot");
		chk(AIRoad.BuildRoad(at(0), at(1)), what + " drive");
		if (bus != null) chk(AIRoad.BuildDriveThroughRoadStation(at(5), at(6), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), what + " bus stop");
		if (lorry != null) chk(AIRoad.BuildDriveThroughRoadStation(at(4), at(5), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), what + " lorry stop");
		foreach (p in [[bus, at(5)], [lorry, at(4)], [bus, at(5)]]) {
			if (p[0] == null) continue;
			local v = AIVehicle.BuildVehicle(at(0), p[0]);
			if (chk(AIVehicle.IsValidVehicle(v), what + " vehicle")) run(v, p[1], at(0));
			this.Sleep(40);
		}
		spot(name + "_" + d[0], x + d[1], y + d[2]);
	}
}

function GarageTest::Start()
{
	AICompany.SetName("Garage Test");
	local rts = AIRailTypeList(); rts.Valuate(function(r) { return r; }); rts.Sort(AIList.SORT_BY_VALUE, true);
	local row = 0;
	foreach (rt, _ in rts) if (row < 4) this.Rail(rt, row++);
	foreach (g in [["road", AIRoad.ROADTRAMTYPES_ROAD], ["tram", AIRoad.ROADTRAMTYPES_TRAM]]) {
		local l = AIRoadTypeList(g[1]), n = 0;
		foreach (rt, _ in l) if (n < 2) this.Road(g[0] + (n++), rt, row++);
	}
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
