// WoodsTest: a dense wood with a double track, signals, a road and hills (tools/sgfx/yard.sh, woods_ai; run with TREES=2).
// Shows whether trees swallow track, signals and roads, and how they stand on slopes. Spots: wood, line, road, hill, wide (1x).
class WoodsTest extends AIController { function Start(); }

function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }
function spot(name, x, y, more) { AILog.Info("YARD SPOT " + name + " " + x + " " + y + more); }

function WoodsTest::Start()
{
	AICompany.SetName("Woods Test");
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	local rts = AIRailTypeList(); rts.Valuate(function(r) { return r; }); rts.Sort(AIList.SORT_BY_VALUE, true);
	AIRail.SetCurrentRailType(rts.Begin());
	// hills: a few raised corners, one or two levels
	foreach (p in [[60, 100], [64, 104], [64, 100], [70, 98], [60, 108], [70, 106]])
		foreach (r in [[0, 0], [1, 0], [0, 1], [1, 1]]) AITile.RaiseTile(T(p[0] + r[0], p[1] + r[1]), AITile.SLOPE_N);
	for (local i = 0; i < 2; i++) AITile.PlantTreeRectangle(T(40, 40), 20, 20);          // twenty tiles a side at most
	for (local i = 0; i < 2; i++) { AITile.PlantTreeRectangle(T(55, 92), 20, 20); AITile.PlantTreeRectangle(T(78, 40), 20, 20); }
	for (local y = 0; y < 2; y++) {
		chk(AIRail.BuildRail(T(29, 70 + y), T(30, 70 + y), T(101, 70 + y)), "track");
		for (local x = 32; x < 100; x += 4)
			chk(AIRail.BuildSignal(T(x, 70 + y), T(y == 0 ? x + 1 : x - 1, 70 + y), AIRail.SIGNALTYPE_NORMAL), "signal");
	}
	chk(AIRoad.BuildRoad(T(30, 80), T(100, 80)), "road");
	chk(AIRoad.BuildRoad(T(50, 80), T(50, 72)), "side road");
	for (local i = 0; i < 2; i++) AITile.PlantTreeRectangle(T(50, 64), 20, 20);          // both sides, up to the fence
	spot("wood", 50, 50, ""); spot("line", 60, 70, ""); spot("road", 60, 80, ""); spot("hill", 65, 103, "");
	spot("wide", 60, 74, " normal 1600x1000"); spot("wide2", 62, 98, " normal 1600x1000");
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
