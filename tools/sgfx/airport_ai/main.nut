// AptTest (tools/sgfx/yard.sh, airport_ai): all nine airport types with aircraft shuttling between them, and road depots facing four
// ways (they stand on the same concrete, sprite 2634). CLIMATE=arctic SNOWCOV=100 shows airports in the snow.
// Logs "YARD SPOT name x y" (the middle), "FAIL what: error", "YARD DONE". saveflicker.sh with AI=tools/sgfx/airport_ai tests the yard.sav.
class AptTest extends AIController { function Start(); }

function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }

function AptTest::Start()
{
	while (AIVehicleList().Count() > 0) this.Sleep(1000);     // loaded from a savegame: all is there
	AICompany.SetName("Airport Test");
	local types = [[AIAirport.AT_INTERCON, "intercon"], [AIAirport.AT_INTERNATIONAL, "intl"], [AIAirport.AT_METROPOLITAN, "metro"], [AIAirport.AT_LARGE, "city"],
		[AIAirport.AT_COMMUTER, "commuter"], [AIAirport.AT_SMALL, "country"], [AIAirport.AT_HELISTATION, "helistation"], [AIAirport.AT_HELIDEPOT, "helidepot"],
		[AIAirport.AT_HELIPORT, "heliport"]];
	local built = [], heli = [];
	foreach (i, t in types) {
		if (!AIAirport.IsValidAirportType(t[0])) { AILog.Warning("FAIL " + t[1] + ": not in this year"); continue; }
		local w = AIAirport.GetAirportWidth(t[0]), h = AIAirport.GetAirportHeight(t[0]);
		local x = 30 + 28 * (i % 3), y = 30 + 28 * (i / 3);       // a town for each: one town takes two airports
		AITown.FoundTown(AIMap.GetTileIndex(x - 9, y + 3), AITown.TOWN_SIZE_SMALL, false, AITown.ROAD_LAYOUT_ORIGINAL, "");       // if it fails, the airport says so
		local tile = AIMap.GetTileIndex(x, y);
		if (chk(AIAirport.BuildAirport(tile, t[0], AIStation.STATION_NEW), t[1])) {
			AILog.Info("YARD SPOT " + t[1] + " " + (x + w / 2) + " " + (y + h / 2));
			(i < 6 ? built : heli).append([tile, t[0]]);
			if (i >= 6 || i < 5) heli.append([tile, t[0]]);
		}
	}
	local planes = [], copters = [], l = AIEngineList(AIVehicle.VT_AIR);
	foreach (e, _ in l) if (AIEngine.IsBuildable(e)) {
		if (AIEngine.GetPlaneType(e) == AIAirport.PT_HELICOPTER) copters.append(e); else planes.append(e);
	}
	local k = 0;
	foreach (n, set in [built, heli]) {
		local engines = n == 0 ? planes : copters;
		if (engines.len() == 0 || set.len() < 2) continue;
		for (local round = 0; round < (n == 0 ? 3 : 1); round++) foreach (i, a in set) {
			local b = set[(i + 1 + round) % set.len()];
			if (AIAirport.GetNumHangars(a[0]) == 0 || a[0] == b[0]) continue;
			local v = AIVehicle.BuildVehicle(AIAirport.GetHangarOfAirport(a[0]), engines[k++ % engines.len()]);
			if (!chk(AIVehicle.IsValidVehicle(v), "aircraft")) continue;
			AIOrder.AppendOrder(v, b[0], AIOrder.OF_NONE); AIOrder.AppendOrder(v, a[0], AIOrder.OF_NONE);
			chk(AIVehicle.StartStopVehicle(v), "start");
			this.Sleep(20);
		}
	}
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	foreach (i, d in [[1, 0], [0, 1], [-1, 0], [0, -1]]) {
		local a = AIMap.GetTileIndex(30 + 3 * i, 120), f = AIMap.GetTileIndex(30 + 3 * i + d[0], 120 + d[1]);
		chk(AIRoad.BuildRoad(f, AIMap.GetTileIndex(30 + 3 * i + 2 * d[0], 120 + 2 * d[1])), "road");
		chk(AIRoad.BuildRoadDepot(a, f), "road depot"); AIRoad.BuildRoad(a, f);
	}
	AILog.Info("YARD SPOT depots 35 120");
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
