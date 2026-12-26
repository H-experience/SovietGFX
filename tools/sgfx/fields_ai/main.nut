// FieldsTest: twenty farms, half of them on flat land, half among rolling hills; three years later their fields lie side by side in every
// state, with all kinds of fences in the temperate climate (tools/sgfx/yard.sh, fields_ai). A road with bends runs through both halves.
// In the sub-arctic run it with SNOWCOV=0: nothing is planted near the snow line. In the tropics with DESERT=0.
// Spots: flat, hill (4x), flat1, hill1, wide (1x).
class FieldsTest extends AIController { function Start(); }

function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }
function spot(name, x, y, more) { AILog.Info("YARD SPOT " + name + " " + x + " " + y + more); }
const PI2 = 6.2831853;

function FieldsTest::Start()
{
	AICompany.SetName("Fields Test");
	local base = AITile.GetMinHeight(T(40, 40));
	// hills up to three levels high, x 100..159
	for (local level = 1; level <= 3; level++)
		for (local x = 100; x < 160; x++)
			for (local y = 40; y < 110; y++) {
				local h = 1.5 + 1.3 * sin(PI2 * x / 19.0) + 1.3 * sin(PI2 * (y + 0.4 * x) / 17.0);
				if (h >= level && AITile.GetCornerHeight(T(x, y), AITile.CORNER_N) < base + level) AITile.RaiseTile(T(x, y), AITile.SLOPE_N);
			}
	local farm = -1;
	foreach (t, _ in AIIndustryTypeList()) if (AIIndustryType.GetName(t) == "Farm") farm = t;
	if (!chk(farm >= 0, "no farm in this climate")) return;
	local n = 0;
	foreach (x0 in [36, 52, 68, 104, 120, 136])
		foreach (y0 in [44, 60, 76, 92]) {
			local done = false;
			for (local d = 0; d < 40 && !done; d++) done = AIIndustryType.BuildIndustry(farm, T(x0 + d % 7, y0 + d / 7));
			if (done) n++; else AILog.Info("no farm at " + x0 + " " + y0 + ": " + AIError.GetLastErrorString());
		}
	AILog.Info("farms " + n);
	chk(n >= 12, "only " + n + " farms");
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	for (local x = 34; x < 150; x += 6) {                               // a road in steps: bends on flat and hilly land
		AIRoad.BuildRoad(T(x, 72 + (x / 6) % 3), T(x + 6, 72 + (x / 6) % 3));
		AIRoad.BuildRoad(T(x + 6, 72 + (x / 6) % 3), T(x + 6, 72 + (x / 6 + 1) % 3));
	}
	this.Sleep(74 * 365 * 3);
	spot("flat", 60, 64, ""); spot("flatb", 48, 82, ""); spot("hill", 124, 64, ""); spot("hillb", 136, 84, "");
	spot("flat1", 58, 68, " normal 1600x1000"); spot("hill1", 126, 70, " normal 1600x1000");
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
