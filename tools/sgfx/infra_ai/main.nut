// InfraTest: a test yard for SovietGFX infrastructure sprites. Base corner from the AI setting-less
// constant BX, BY; everything is laid out relative to it (see tools/sgfx/infra_ingame.sh).
class InfraTest extends AIController {
	function Start();
}

BX <- 40; BY <- 30;
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function log(s) { AILog.Info(s); }
function chk(ok, what) { if (!ok) AILog.Warning(what + ": " + AIError.GetLastErrorString()); }

function InfraTest::Start()
{
	AICompany.SetName("Infra Test");
	local rt = AIRailTypeList(); rt.Valuate(function(r) { return r; }); rt.Sort(AIList.SORT_BY_VALUE, true);
	AIRail.SetCurrentRailType(rt.Begin());
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	// clear and level the yard, leaving the east part natural (slopes)
	for (local x = -1; x <= 33; x++) for (local y = -1; y <= 46; y++) AITile.DemolishTile(T(x, y));
	chk(AITile.LevelTiles(T(0, 0), T(30, 46)), "level");
	// a hill for the tunnels: raise the corners of a 6 x 6 block by one level
	for (local x = 3; x <= 9; x++) for (local y = 27; y <= 33; y++) AITile.RaiseTile(T(x, y), AITile.SLOPE_N);
	for (local x = 3; x <= 9; x++) for (local y = 37; y <= 43; y++) AITile.RaiseTile(T(x, y), AITile.SLOPE_N);

	// --- rail: X line with signals, Y line, every single piece and pair
	chk(AIRail.BuildRail(T(0, 2), T(1, 2), T(13, 2)), "rail x");
	chk(AIRail.BuildRail(T(2, 4), T(2, 5), T(2, 20)), "rail y");
	chk(AIRail.BuildSignal(T(4, 2), T(5, 2), AIRail.SIGNALTYPE_NORMAL), "sig");
	chk(AIRail.BuildSignal(T(6, 2), T(5, 2), AIRail.SIGNALTYPE_NORMAL), "sig2");
	chk(AIRail.BuildSignal(T(8, 2), T(9, 2), AIRail.SIGNALTYPE_PBS), "pbs");
	chk(AIRail.BuildSignal(T(10, 2), T(11, 2), AIRail.SIGNALTYPE_ENTRY_TWOWAY), "entry");
	chk(AIRail.BuildSignal(T(2, 8), T(2, 9), AIRail.SIGNALTYPE_NORMAL), "sig y");
	chk(AIRail.BuildSignal(T(2, 10), T(2, 9), AIRail.SIGNALTYPE_PBS_ONEWAY), "sig y2");
	local tr = [AIRail.RAILTRACK_NE_SW, AIRail.RAILTRACK_NW_SE, AIRail.RAILTRACK_NW_NE, AIRail.RAILTRACK_SW_SE,
	            AIRail.RAILTRACK_NW_SW, AIRail.RAILTRACK_NE_SE];
	// singles on row y=5 (x = 5, 7, ..)
	foreach (i, t in tr) chk(AIRail.BuildRailTrack(T(5 + 2 * i, 5), t), "single " + i);
	// pairs and junctions on row y=7
	local combos = [[0, 1], [2, 3], [4, 5], [0, 2], [0, 3], [1, 4], [1, 5], [0, 2, 5], [1, 3, 4], [0, 1, 2, 3, 4, 5]];
	foreach (i, c in combos) foreach (t in c) chk(AIRail.BuildRailTrack(T(5 + 2 * i, 7 + 2 * (i / 6)), tr[t]), "combo " + i);
	// depots in four directions at the ends of short stubs
	chk(AIRail.BuildRail(T(5, 12), T(6, 12), T(8, 12)), "stub");
	chk(AIRail.BuildRailDepot(T(5, 12), T(6, 12)), "depot ne");
	chk(AIRail.BuildRailDepot(T(9, 12), T(8, 12)), "depot sw");
	chk(AIRail.BuildRail(T(11, 11), T(11, 12), T(11, 13)), "stub2");
	chk(AIRail.BuildRailDepot(T(11, 10), T(11, 11)), "depot nw");
	chk(AIRail.BuildRailDepot(T(11, 14), T(11, 13)), "depot se");
	// stations: 2 x 5 along X, 2 x 4 along Y
	chk(AIRail.BuildRailStation(T(15, 1), AIRail.RAILTRACK_NE_SW, 2, 5, AIStation.STATION_NEW), "station x");
	chk(AIRail.BuildRailStation(T(22, 1), AIRail.RAILTRACK_NW_SE, 3, 5, AIStation.STATION_NEW), "station y");
	chk(AIRail.BuildRail(T(14, 1), T(15, 1), T(19, 1)), "st line");

	// --- road: grid with every junction type, dead ends, crossing over the Y line
	chk(AIRoad.BuildRoad(T(0, 16), T(14, 16)), "road x");
	chk(AIRoad.BuildRoad(T(6, 14), T(6, 22)), "road y");
	chk(AIRoad.BuildRoad(T(10, 16), T(10, 22)), "road y2");
	chk(AIRoad.BuildRoad(T(6, 20), T(13, 20)), "road x2");
	chk(AIRoad.BuildRoad(T(13, 18), T(13, 20)), "dead end");
	chk(AIRoad.BuildRoad(T(0, 22), T(4, 22)), "dead end 2");
	// bus and lorry stops facing every way, road depots
	local fronts = [[16, 18, 16, 17], [18, 18, 18, 19], [20, 18, 21, 18], [23, 18, 22, 18]];
	chk(AIRoad.BuildRoad(T(15, 17), T(25, 17)), "stop road");
	chk(AIRoad.BuildRoad(T(15, 19), T(25, 19)), "stop road2");
	chk(AIRoad.BuildRoad(T(21, 17), T(21, 19)), "stop road3");
	chk(AIRoad.BuildRoad(T(22, 17), T(22, 19)), "stop road4");
	chk(AIRoad.BuildRoadStation(T(16, 18), T(16, 17), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "bus nw");
	chk(AIRoad.BuildRoadStation(T(17, 18), T(17, 19), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "bus se");
	chk(AIRoad.BuildRoadStation(T(18, 18), T(18, 17), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "lorry nw");
	chk(AIRoad.BuildRoadStation(T(19, 18), T(19, 19), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "lorry se");
	chk(AIRoad.BuildRoad(T(15, 21), T(25, 21)), "stop road5");
	chk(AIRoad.BuildRoadStation(T(16, 22), T(16, 21), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "bus2");
	chk(AIRoad.BuildRoadStation(T(23, 18), T(22, 18), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "bus ne");
	chk(AIRoad.BuildRoadStation(T(20, 18), T(21, 18), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "lorry sw");
	chk(AIRoad.BuildRoadStation(T(24, 18), T(25, 18), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "bus sw");
	chk(AIRoad.BuildRoad(T(25, 17), T(25, 19)), "stop road6");
	chk(AIRoad.BuildRoadDepot(T(17, 22), T(17, 21)), "rdepot nw");
	chk(AIRoad.BuildRoadDepot(T(18, 20), T(18, 21)), "rdepot se");
	chk(AIRoad.BuildRoadStation(T(19, 20), T(19, 21), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "lorry2");
	chk(AIRoad.BuildRoadDepot(T(26, 21), T(25, 21)), "rdepot ne?");
	chk(AIRoad.BuildRoadDepot(T(14, 21), T(15, 21)), "rdepot sw?");

	// --- out over natural ground to the east: slopes
	chk(AIRail.BuildRail(T(29, 2), T(30, 2), T(60, 2)), "rail east");
	chk(AIRoad.BuildRoad(T(26, 12), T(60, 12)), "road east");
	chk(AIRail.BuildRail(T(28, 6), T(28, 7), T(28, 40)), "rail south");
	chk(AIRoad.BuildRoad(T(30, 8), T(30, 40)), "road south");
	// tunnels through the hill: rail along X, road along Y
	chk(AITunnel.BuildTunnel(AIVehicle.VT_RAIL, T(2, 40)), "rail tunnel");
	chk(AIRail.BuildRail(T(0, 40), T(1, 40), T(2, 40)), "rail to tunnel");
	chk(AIRail.BuildRail(T(11, 40), T(10, 40), T(9, 40)), "rail from tunnel");
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	chk(AITunnel.BuildTunnel(AIVehicle.VT_ROAD, T(6, 26)), "road tunnel");
	chk(AIRoad.BuildRoad(T(6, 24), T(6, 26)), "road to tunnel");
	chk(AIRoad.BuildRoad(T(6, 33), T(6, 35)), "road from tunnel");
	// bridges over flat ground: concrete (1), steel arch (2), truss (9)
	local spans = [[1, AIVehicle.VT_RAIL, 13, 24, 16, 24], [9, AIVehicle.VT_ROAD, 13, 26, 16, 26],
	               [2, AIVehicle.VT_RAIL, 13, 28, 16, 28], [1, AIVehicle.VT_ROAD, 13, 30, 16, 30],
	               [9, AIVehicle.VT_RAIL, 21, 24, 21, 27], [2, AIVehicle.VT_ROAD, 23, 24, 23, 27],
	               [1, AIVehicle.VT_RAIL, 25, 24, 25, 27], [1, AIVehicle.VT_ROAD, 27, 24, 27, 27],
	               [3, AIVehicle.VT_ROAD, 13, 32, 19, 32], [6, AIVehicle.VT_RAIL, 13, 34, 18, 34],
	               [10, AIVehicle.VT_RAIL, 13, 36, 18, 36], [4, AIVehicle.VT_RAIL, 13, 38, 20, 38],
	               [7, AIVehicle.VT_ROAD, 13, 40, 18, 40], [0, AIVehicle.VT_RAIL, 13, 42, 15, 42],
	               [0, AIVehicle.VT_ROAD, 13, 44, 15, 44]];
	local bl = AIBridgeList(); foreach (b, _ in bl) log("bridge " + b + " " + AIBridge.GetName(b, AIVehicle.VT_RAIL) + " max " + AIBridge.GetMaxLength(b) + " min " + AIBridge.GetMinLength(b));
	foreach (b in spans) {
		chk(AIBridge.BuildBridge(b[1], b[0], T(b[2], b[3]), T(b[4], b[5])), "bridge " + b[0]);
		if (b[1] == AIVehicle.VT_ROAD) {
			if (b[3] == b[5]) { AIRoad.BuildRoad(T(b[2] - 2, b[3]), T(b[2], b[3])); AIRoad.BuildRoad(T(b[4], b[5]), T(b[4] + 2, b[5])); }
			else { AIRoad.BuildRoad(T(b[2], b[3] - 2), T(b[2], b[3])); AIRoad.BuildRoad(T(b[4], b[5]), T(b[4], b[5] + 2)); }
		} else {
			if (b[3] == b[5]) { AIRail.BuildRail(T(b[2] - 2, b[3]), T(b[2] - 1, b[3]), T(b[2], b[3])); AIRail.BuildRail(T(b[4] + 2, b[5]), T(b[4] + 1, b[5]), T(b[4], b[5])); }
			else { AIRail.BuildRail(T(b[2], b[3] - 2), T(b[2], b[3] - 1), T(b[2], b[3])); AIRail.BuildRail(T(b[4], b[5] + 2), T(b[4], b[5] + 1), T(b[4], b[5])); }
		}
	}
	// road works on the yard road for the excavation and bulldozer sprites
	local rw = AIRoad.ROADTYPE_ROAD;
	log("InfraTest done");
	while (true) this.Sleep(1000);
}
