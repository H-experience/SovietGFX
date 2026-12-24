// GlowTest (tools/sgfx/yard.sh, glow_ai): for every rail type one line along X and one along Y, station - level crossing - station, with
// a long train that goes to and fro, so that the crossing is closed most of the time and its lamps blink.
// Logs "YARD SPOT name x y" (the crossing), "FAIL what: error", "YARD DONE". Film it with glow_film.sh.
class GlowTest extends AIController { function Start(); }

function at(x, y, axis, along, across) { return axis == 0 ? AIMap.GetTileIndex(x + along, y + across) : AIMap.GetTileIndex(x + across, y + along); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }

function GlowTest::Start()
{
	while (AIVehicleList().Count() > 0) this.Sleep(1000);     // loaded from a savegame: all is there
	AICompany.SetName("Glow Test");
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	local rts = AIRailTypeList(); rts.Valuate(function(r) { return r; }); rts.Sort(AIList.SORT_BY_VALUE, true);
	local n = 0;
	foreach (rt, _ in rts) {
		AIRail.SetCurrentRailType(rt);
		for (local axis = 0; axis < 2; axis++) {
			local what = AIRail.GetName(rt) + " axis " + axis + " ", x = axis == 0 ? 20 : 80 + 12 * n, y = axis == 0 ? 20 + 12 * n : 20;
			local dir = axis == 0 ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE;
			for (local a = 4; a < 13; a++) chk(AIRail.BuildRailTrack(at(x, y, axis, a, 0), dir), what + "track");
			chk(AIRoad.BuildRoad(at(x, y, axis, 8, -3), at(x, y, axis, 8, 3)), what + "road");
			chk(AIRail.BuildRailStation(at(x, y, axis, 0, 0), dir, 1, 4, AIStation.STATION_NEW), what + "station 1");
			chk(AIRail.BuildRailStation(at(x, y, axis, 13, 0), dir, 1, 4, AIStation.STATION_NEW), what + "station 2");
			local depot = at(x, y, axis, 17, 0);
			chk(AIRail.BuildRailDepot(depot, at(x, y, axis, 16, 0)), what + "depot");
			local engine = null, wagon = null, l = AIEngineList(AIVehicle.VT_RAIL);
			foreach (e, _ in l) if (AIEngine.IsBuildable(e) && AIEngine.CanRunOnRail(e, rt)) {
				if (AIEngine.IsWagon(e)) wagon = e; else if (AIEngine.HasPowerOnRail(e, rt) && (engine == null || AIEngine.GetMaxSpeed(e) < AIEngine.GetMaxSpeed(engine))) engine = e;
			}
			if (engine == null) { AILog.Warning("FAIL " + what + "no engine"); continue; }
			local v = AIVehicle.BuildVehicle(depot, engine);
			chk(AIVehicle.IsValidVehicle(v), what + "train");
			for (local k = 0; k < 5 && wagon != null; k++) AIVehicle.MoveWagon(AIVehicle.BuildVehicle(depot, wagon), 0, v, 0);
			chk(AIOrder.AppendOrder(v, at(x, y, axis, 0, 0), AIOrder.OF_NONE) && AIOrder.AppendOrder(v, at(x, y, axis, 13, 0), AIOrder.OF_NONE), what + "orders");
			chk(AIVehicle.StartStopVehicle(v), what + "start");
			local t = at(x, y, axis, 8, 0);
			AILog.Info("YARD SPOT " + rt + (axis == 0 ? "x" : "y") + " " + AIMap.GetTileX(t) + " " + AIMap.GetTileY(t));
		}
		n++;
	}
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
