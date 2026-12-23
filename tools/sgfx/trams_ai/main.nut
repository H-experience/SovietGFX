// TramTest: a test yard for SovietGFX tram tracks, catenary, locks and aqueducts
// (tools/sgfx/trams_ingame.sh). Laid out relative to BX, BY.
class TramTest extends AIController {
	function Start();
}

BX <- 40; BY <- 30;
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function log(s) { AILog.Info(s); }
function chk(ok, what) { if (!ok) AILog.Warning(what + ": " + AIError.GetLastErrorString()); }
function raise(x0, y0, x1, y1) { for (local x = x0; x <= x1; x++) for (local y = y0; y <= y1; y++) AITile.RaiseTile(T(x, y), AITile.SLOPE_N); }
function road(a, b) { chk(AIRoad.BuildRoad(a, b), "road " + AIMap.GetTileX(a) + "," + AIMap.GetTileY(a)); }

function TramTest::Start()
{
	AICompany.SetName("Tram Test");
	for (local x = -1; x <= 28; x++) for (local y = -1; y <= 28; y++) AITile.DemolishTile(T(x, y));
	chk(AITile.LevelTiles(T(-1, -1), T(28, 28)), "level");
	raise(16, 2, 22, 7); raise(17, 3, 21, 6);          // two-level hill for the tunnel
	raise(10, 22, 13, 26);                             // hill on the tram line
	raise(23, 9, 27, 12);                              // hill for the Y tram line
	raise(0, 13, 4, 17); raise(9, 13, 13, 17); raise(0, 8, 4, 9);
	raise(10, 27, 13, 28);                             // hill on the rail line (sloped reservations)         // plateaus: aqueduct between, locks off P2

	local tram = -1;
	foreach (r, _ in AIRoadTypeList(AIRoad.ROADTRAMTYPES_TRAM)) { log("tramtype " + r + " " + AIRoad.GetName(r)); if (tram < 0) tram = r; }
	local roadt = AIRoad.ROADTYPE_ROAD;
	// roads with trams on them: X, Y, two T junctions, crossroads, two curves, dead end
	local R = [[T(0, 2), T(14, 2)], [T(8, 0), T(8, 10)], [T(3, 2), T(3, 6)], [T(8, 8), T(14, 8)], [T(14, 2), T(14, 8)]];
	AIRoad.SetCurrentRoadType(roadt);
	foreach (s in R) road(s[0], s[1]);
	AIRoad.SetCurrentRoadType(tram);
	foreach (s in R) road(s[0], s[1]);
	// tram alone: X line with a crossroads, a T, dead ends
	road(T(15, 11), T(22, 11)); road(T(19, 10), T(19, 12)); road(T(17, 11), T(17, 9));
	// tram line with stops, over a hill, over a bridge, depots
	road(T(1, 24), T(15, 24)); road(T(22, 24), T(26, 24));
	local bl = AIBridgeList_Length(6); bl.Valuate(AIBridge.GetMaxSpeed); bl.Sort(AIList.SORT_BY_VALUE, false);
	chk(AIBridge.BuildBridge(AIVehicle.VT_ROAD, bl.Begin(), T(16, 24), T(21, 24)), "tram bridge");
	chk(AIRoad.BuildDriveThroughRoadStation(T(3, 24), T(4, 24), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "stop a");
	chk(AIRoad.BuildDriveThroughRoadStation(T(24, 24), T(25, 24), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "stop b");
	chk(AIRoad.BuildRoadDepot(T(6, 25), T(6, 24)), "depot"); road(T(6, 24), T(6, 25));
	chk(AIRoad.BuildRoadDepot(T(7, 23), T(7, 24)), "depot2"); road(T(7, 24), T(7, 23));
	// Y line over the other hill, tunnel
	road(T(24, 7), T(24, 14));
	chk(AITunnel.BuildTunnel(AIVehicle.VT_ROAD, T(16, 4)), "tram tunnel");
	local o = AITunnel.GetOtherTunnelEnd(T(16, 4));
	road(T(12, 4), T(16, 4));
	road(o, AIMap.GetTileIndex(AIMap.GetTileX(o) + 3, AIMap.GetTileY(o)));

	// trams through the town (town roads with pavements)
	local town = AITownList().Begin();
	local tl = AITown.GetLocation(town);
	local tx = AIMap.GetTileX(tl), ty = AIMap.GetTileY(tl);
	log("town " + AITown.GetName(town) + " at " + tx + "," + ty + " tile " + tl);
	for (local d = -6; d <= 6; d += 3) {
		AIRoad.BuildRoad(AIMap.GetTileIndex(tx - 7, ty + d), AIMap.GetTileIndex(tx + 7, ty + d));
		AIRoad.BuildRoad(AIMap.GetTileIndex(tx + d, ty - 7), AIMap.GetTileIndex(tx + d, ty + 7));
	}
	// trams, if the game has any
	local depot = T(6, 25);
	local el = AIEngineList(AIVehicle.VT_ROAD);
	local tr = -1;
	foreach (e, _ in el) { if (AIEngine.GetRoadType(e) == tram && AIEngine.IsBuildable(e)) { log("tram engine " + AIEngine.GetName(e)); if (tr < 0) tr = e; } }
	if (tr >= 0) {
		for (local i = 0; i < 4; i++) {
			local v = AIVehicle.BuildVehicle(depot, tr);
			chk(AIVehicle.IsValidVehicle(v), "buy tram");
			AIOrder.AppendOrder(v, T(3, 24), AIOrder.OF_NONE);
			AIOrder.AppendOrder(v, T(24, 24), AIOrder.OF_NONE);
			AIVehicle.StartStopVehicle(v);
			this.Sleep(150);
		}
	} else log("no tram engines");

	// canals, locks and an aqueduct
	foreach (x in [2, 3]) chk(AIMarine.BuildCanal(T(x, 15)), "canal p1");
	chk(AIBridge.BuildBridge(AIVehicle.VT_WATER, 0, T(4, 15), T(8, 15)), "aqueduct x");
	foreach (x in [9, 10, 11]) chk(AIMarine.BuildCanal(T(x, 15)), "canal p2");
	chk(AIMarine.BuildLock(T(13, 15)), "lock x");
	foreach (x in [15, 16, 17]) chk(AIMarine.BuildCanal(T(x, 15)), "canal low");
	chk(AIMarine.BuildLock(T(11, 17)), "lock y");
	foreach (y in [19, 20]) chk(AIMarine.BuildCanal(T(11, y)), "canal low y");
	chk(AIMarine.BuildBuoy(T(16, 15)), "buoy");
	// locks in the other two directions: SW (rising to +x) and SE (rising to +y)
	chk(AIMarine.BuildLock(T(8, 13)), "lock sw");
	chk(AIMarine.BuildCanal(T(6, 13)), "canal sw");
	chk(AIMarine.BuildLock(T(12, 12)), "lock se");
	chk(AIMarine.BuildCanal(T(12, 10)), "canal se");
	// aqueduct along Y between plateau P0 and P1
	foreach (y in [13, 14]) chk(AIMarine.BuildCanal(T(2, y)), "canal y p1");
	chk(AIBridge.BuildBridge(AIVehicle.VT_WATER, 0, T(2, 12), T(2, 9)), "aqueduct y");
	foreach (x in [1, 2, 3]) chk(AIMarine.BuildCanal(T(x, 8)), "canal p0");
	// rail line over a hill with path signals and a train: path reservations on slopes
	// the second rail type the game lists (electrified in some sets: catenary over the crossings below)
	local rts = []; foreach (r, _ in AIRailTypeList()) rts.append(r);
	local rt = rts.len() > 1 ? rts[1] : rts[0];
	log("railtype " + AIRail.GetName(rt));
	AIRail.SetCurrentRailType(rt);
	chk(AIRail.BuildRailStation(T(1, 27), AIRail.RAILTRACK_NE_SW, 1, 2, AIStation.STATION_NEW), "rail st a");
	chk(AIRail.BuildRailStation(T(24, 27), AIRail.RAILTRACK_NE_SW, 1, 2, AIStation.STATION_NEW), "rail st b");
	chk(AIRail.BuildRail(T(2, 27), T(3, 27), T(24, 27)), "rail line");
	chk(AIRail.BuildRailDepot(T(5, 26), T(5, 27)), "rail depot");
	chk(AIRail.BuildRail(T(5, 26), T(5, 27), T(6, 27)), "depot link");
	chk(AIRail.BuildRail(T(5, 26), T(5, 27), T(4, 27)), "depot link2");
	foreach (x in [7, 16, 21]) chk(AIRail.BuildSignal(T(x, 27), T(x + 1, 27), AIRail.SIGNALTYPE_PBS), "pbs");
	foreach (x in [19, 14, 4]) chk(AIRail.BuildSignal(T(x, 27), T(x - 1, 27), AIRail.SIGNALTYPE_PBS), "pbs back");
	// level crossings: road with tram, and tram alone, over the electrified line
	AIRoad.SetCurrentRoadType(roadt); road(T(9, 25), T(9, 29));
	AIRoad.SetCurrentRoadType(tram); road(T(9, 25), T(9, 29)); road(T(22, 25), T(22, 29));
	local re = -1;
	foreach (e, _ in AIEngineList(AIVehicle.VT_RAIL)) {
		if (re < 0 && AIEngine.IsBuildable(e) && !AIEngine.IsWagon(e) && AIEngine.CanRunOnRail(e, rt)) re = e;
	}
	if (re >= 0) {
		local v = AIVehicle.BuildVehicle(T(5, 26), re);
		chk(AIVehicle.IsValidVehicle(v), "buy train");
		AIOrder.AppendOrder(v, T(1, 27), AIOrder.OF_NONE);
		AIOrder.AppendOrder(v, T(24, 27), AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
	}
	log("TramTest done");
	while (true) this.Sleep(1000);
}
