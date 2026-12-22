// ExtraTest: a test yard for SovietGFX extra-grf sprites (catenary, signal types, drive-through stops,
// one-way roads, trams). Laid out relative to BX, BY (see tools/sgfx/extra_ingame.sh).
class ExtraTest extends AIController {
	function Start();
}

BX <- 40; BY <- 30;
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function log(s) { AILog.Info(s); }
function chk(ok, what) { if (!ok) AILog.Warning(what + ": " + AIError.GetLastErrorString()); }

function ExtraTest::Start()
{
	AICompany.SetName("Extra Test");
	local el = -1;
	foreach (r, _ in AIRailTypeList()) { log("railtype " + r + " " + AIRail.GetName(r)); if (el < 0 && r == 1) el = r; }
	if (el < 0) el = AIRailTypeList().Begin();
	AIRail.SetCurrentRailType(el);
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	for (local x = -1; x <= 26; x++) for (local y = -1; y <= 26; y++) AITile.DemolishTile(T(x, y));
	chk(AITile.LevelTiles(T(0, 0), T(26, 26)), "level");
	// hills: one level for the sloped track, two for the tunnel
	for (local x = 6; x <= 9; x++) for (local y = 9; y <= 15; y++) AITile.RaiseTile(T(x, y), AITile.SLOPE_N);
	for (local x = 16; x <= 22; x++) for (local y = 2; y <= 7; y++) AITile.RaiseTile(T(x, y), AITile.SLOPE_N);
	for (local x = 17; x <= 21; x++) for (local y = 3; y <= 6; y++) AITile.RaiseTile(T(x, y), AITile.SLOPE_N);

	// X line with every signal type, both directions
	chk(AIRail.BuildRail(T(0, 2), T(1, 2), T(15, 2)), "rail x");
	local st = [AIRail.SIGNALTYPE_NORMAL, AIRail.SIGNALTYPE_ENTRY, AIRail.SIGNALTYPE_EXIT, AIRail.SIGNALTYPE_COMBO,
	            AIRail.SIGNALTYPE_PBS, AIRail.SIGNALTYPE_PBS_ONEWAY];
	foreach (i, s in st) chk(AIRail.BuildSignal(T(2 + 2 * i, 2), T(3 + 2 * i, 2), s), "sig x " + i);
	chk(AIRail.BuildRail(T(0, 4), T(1, 4), T(15, 4)), "rail x2");
	foreach (i, s in st) chk(AIRail.BuildSignal(T(3 + 2 * i, 4), T(2 + 2 * i, 4), s), "sig x2 " + i);
	// Y lines
	chk(AIRail.BuildRail(T(1, 6), T(1, 7), T(1, 22)), "rail y");
	foreach (i, s in st) chk(AIRail.BuildSignal(T(1, 8 + 2 * i), T(1, 9 + 2 * i), s), "sig y " + i);
	chk(AIRail.BuildRail(T(3, 6), T(3, 7), T(3, 22)), "rail y2");
	foreach (i, s in st) chk(AIRail.BuildSignal(T(3, 9 + 2 * i), T(3, 8 + 2 * i), s), "sig y2 " + i);
	// diagonal pieces and pairs
	local tr = [AIRail.RAILTRACK_NE_SW, AIRail.RAILTRACK_NW_SE, AIRail.RAILTRACK_NW_NE, AIRail.RAILTRACK_SW_SE,
	            AIRail.RAILTRACK_NW_SW, AIRail.RAILTRACK_NE_SE];
	for (local i = 0; i < 6; i++) chk(AIRail.BuildRailTrack(T(6 + i, 6), tr[i]), "single " + i);
	chk(AIRail.BuildRailTrack(T(12, 6), tr[2]), "pair"); chk(AIRail.BuildRailTrack(T(12, 6), tr[3]), "pair2");
	chk(AIRail.BuildRailTrack(T(13, 6), tr[4]), "pair3"); chk(AIRail.BuildRailTrack(T(13, 6), tr[5]), "pair4");
	// a diagonal run (upper/lower alternating) with signals
	for (local i = 0; i < 6; i++) { chk(AIRail.BuildRailTrack(T(6 + i, 8 + i), tr[3]), "diag a"); chk(AIRail.BuildRailTrack(T(7 + i, 8 + i), tr[2]), "diag b"); }
	// over the one-level hill: X and Y, up and down
	chk(AIRail.BuildRail(T(4, 12), T(5, 12), T(12, 12)), "rail hill x");
	chk(AIRail.BuildRail(T(8, 7), T(8, 8), T(8, 18)), "rail hill y");
	// depots
	chk(AIRail.BuildRail(T(5, 20), T(6, 20), T(9, 20)), "stub");
	chk(AIRail.BuildRailDepot(T(5, 20), T(6, 20)), "depot ne");
	chk(AIRail.BuildRailDepot(T(10, 20), T(9, 20)), "depot sw");
	chk(AIRail.BuildRail(T(12, 18), T(12, 19), T(12, 22)), "stub2");
	chk(AIRail.BuildRailDepot(T(12, 17), T(12, 18)), "depot nw");
	chk(AIRail.BuildRailDepot(T(12, 23), T(12, 22)), "depot se");
	// tunnel through the two-level hill along X
	chk(AITunnel.BuildTunnel(AIVehicle.VT_RAIL, T(16, 4)), "rail tunnel");
	chk(AIRail.BuildRail(T(14, 6), T(15, 6), T(16, 6)), "x");
	chk(AIRail.BuildRail(T(13, 4), T(14, 4), T(16, 4)), "to tunnel");
	local o = AITunnel.GetOtherTunnelEnd(T(16, 4));
	chk(AIRail.BuildRail(AIMap.GetTileIndex(AIMap.GetTileX(o) + 2, AIMap.GetTileY(o)), AIMap.GetTileIndex(AIMap.GetTileX(o) + 1, AIMap.GetTileY(o)), o), "from tunnel");
	// station
	chk(AIRail.BuildRailStation(T(15, 9), AIRail.RAILTRACK_NE_SW, 2, 4, AIStation.STATION_NEW), "station");
	chk(AIRail.BuildRail(T(13, 9), T(14, 9), T(19, 9)), "st line");

	// roads: drive-through stops both axes, one-way road, trams
	chk(AIRoad.BuildRoad(T(14, 14), T(24, 14)), "road x");
	chk(AIRoad.BuildRoad(T(20, 12), T(20, 24)), "road y");
	chk(AIRoad.BuildDriveThroughRoadStation(T(15, 14), T(16, 14), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "dt bus x");
	chk(AIRoad.BuildDriveThroughRoadStation(T(17, 14), T(18, 14), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "dt lorry x");
	chk(AIRoad.BuildDriveThroughRoadStation(T(20, 16), T(20, 17), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "dt bus y");
	chk(AIRoad.BuildDriveThroughRoadStation(T(20, 18), T(20, 19), AIRoad.ROADVEHTYPE_TRUCK, AIStation.STATION_NEW), "dt lorry y");
	chk(AIRoad.BuildOneWayRoad(T(14, 22), T(19, 22)), "oneway x");
	chk(AIRoad.BuildOneWayRoad(T(23, 24), T(23, 16)), "oneway y");
	local tram = -1;
	foreach (r, _ in AIRoadTypeList(AIRoad.ROADTRAMTYPES_TRAM)) { if (tram < 0) tram = r; }
	if (tram >= 0) {
		AIRoad.SetCurrentRoadType(tram);
		chk(AIRoad.BuildRoad(T(14, 14), T(24, 14)), "tram on road");
		chk(AIRoad.BuildRoad(T(14, 24), T(19, 24)), "tram alone x");
		chk(AIRoad.BuildRoad(T(16, 18), T(16, 25)), "tram alone y");
		chk(AIRoad.BuildRoad(T(14, 18), T(18, 18)), "tram junction");
		chk(AIRoad.BuildRoad(T(14, 18), T(14, 20)), "tram curve");
		chk(AIRoad.BuildDriveThroughRoadStation(T(22, 14), T(23, 14), AIRoad.ROADVEHTYPE_BUS, AIStation.STATION_NEW), "tram stop");
		chk(AIRoad.BuildRoad(T(24, 9), T(24, 14)), "tram y");
	}
	log("ExtraTest done");
	while (true) this.Sleep(1000);
}
