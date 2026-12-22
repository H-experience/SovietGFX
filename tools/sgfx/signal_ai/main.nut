// SignalTest: every signal slot (rail_cmd.cpp DrawSignals: 12 track directions) for screenshots,
// one 16 x 12 tile area per signal type. tools/sgfx/signal_ingame.sh.
// In each area, cell k (0..11, at 4 * (k % 4), 4 * (k / 4)) holds one signal:
//   0 X, trains heading NE      1 X heading SW       2 Y heading NW        3 Y heading SE
//   4 left piece heading N      5 left heading S     6 right piece heading N   7 right heading S
//   8 upper piece heading W     9 upper heading E    10 lower piece heading W  11 lower heading E
// (heading = the way a train passing the signal travels; its lamps should face the other way)
class SignalTest extends AIController {
	function Start();
}

BX <- 36; BY <- 28;
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function chk(ok, what) { if (!ok) AILog.Warning(what + ": " + AIError.GetLastErrorString()); }
TR <- [AIRail.RAILTRACK_NE_SW, AIRail.RAILTRACK_NW_SE, AIRail.RAILTRACK_NW_NE, AIRail.RAILTRACK_SW_SE,
       AIRail.RAILTRACK_NW_SW, AIRail.RAILTRACK_NE_SE];
function tr(x, y, i) { chk(AIRail.BuildRailTrack(T(x, y), TR[i]), "track " + x + "," + y); }

function cell(ox, oy, k, type) {
	local x = ox + 4 * (k % 4), y = oy + 4 * (k / 4);
	local sx = 0, sy = 0, fx = 0, fy = 0;
	if (k < 2) {                       // X track x .. x+2 at y+1, signal at x+1
		for (local i = 0; i < 3; i++) tr(x + i, y + 1, 0);
		sx = x + 1; sy = y + 1; fx = (k == 0) ? x : x + 2; fy = y + 1;
	} else if (k < 4) {                // Y track
		for (local i = 0; i < 3; i++) tr(x + 1, y + i, 1);
		sx = x + 1; sy = y + 1; fx = x + 1; fy = (k == 2) ? y : y + 2;
	} else if (k < 8) {                // screen-vertical chain: left (a,b), right (a+1,b), left (a+1,b+1), right (a+2,b+1)
		tr(x, y, 4); tr(x + 1, y, 5); tr(x + 1, y + 1, 4); tr(x + 2, y + 1, 5);
		if (k < 6) { sx = x + 1; sy = y + 1; if (k == 4) { fx = x + 1; fy = y; } else { fx = x + 2; fy = y + 1; } }
		else       { sx = x + 1; sy = y;     if (k == 6) { fx = x;     fy = y; } else { fx = x + 1; fy = y + 1; } }
	} else {                           // screen-horizontal chain: upper (a,b), lower (a-1,b), upper (a-1,b+1), lower (a-2,b+1)
		local a = x + 3, b = y + 1;
		tr(a, b, 2); tr(a - 1, b, 3); tr(a - 1, b + 1, 2); tr(a - 2, b + 1, 3);
		if (k < 10) { sx = a - 1; sy = b + 1; if (k == 8) { fx = a - 2; fy = b + 1; } else { fx = a - 1; fy = b; } }
		else        { sx = a - 1; sy = b;     if (k == 10) { fx = a - 1; fy = b + 1; } else { fx = a; fy = b; } }
	}
	chk(AIRail.BuildSignal(T(sx, sy), T(fx, fy), type), "signal " + k + " type " + type);
}

function SignalTest::Start()
{
	AICompany.SetName("Signal Test");
	// base corner: no water in the yard, as far from the towns as possible
	local best = -1000000;
	foreach (c in [[4, 4], [36, 4], [68, 4], [4, 36], [36, 36], [68, 36], [4, 68], [36, 68], [68, 68]]) {
		if (c[0] + 38 > 124 || c[1] + 30 > 124) continue;
		local wet = 0;
		for (local x = 0; x <= 38; x += 2) for (local y = 0; y <= 30; y += 2)
			{ local t = AIMap.GetTileIndex(c[0] + x, c[1] + y); if (AITile.IsWaterTile(t) || AITile.IsCoastTile(t) || AITile.IsStationTile(t) || AIIndustry.GetIndustryID(t) != 0xFFFF || AITile.GetTownAuthority(t) != 0xFFFF && !AITile.IsBuildable(t)) wet++; }
		local d = 100000;
		foreach (t, _ in AITownList()) d = min(d, AIMap.DistanceManhattan(AIMap.GetTileIndex(c[0] + 19, c[1] + 15), AITown.GetLocation(t)));
		local score = d - 1000 * wet;
		if (score > best) { best = score; BX = c[0]; BY = c[1]; }
	}
	AILog.Info("SIGT BASE " + BX + " " + BY);
	local rts = AIRailTypeList(); rts.Valuate(function(r) { return r; }); rts.Sort(AIList.SORT_BY_VALUE, true);
	AIRail.SetCurrentRailType(rts.Begin());
	for (local x = -1; x <= 38; x++) for (local y = -1; y <= 30; y++) AITile.DemolishTile(T(x, y));
	chk(AITile.LevelTiles(T(0, 0), T(38, 30)), "level");
	local types = [AIRail.SIGNALTYPE_NORMAL, AIRail.SIGNALTYPE_PBS_ONEWAY, AIRail.SIGNALTYPE_ENTRY, AIRail.SIGNALTYPE_PBS];
	foreach (i, t in types) for (local k = 0; k < 12; k++) cell(20 * (i % 2), 15 * (i / 2), k, t);
	AILog.Info("SIGT done");
	while (true) this.Sleep(1000);
}
