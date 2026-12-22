// JunctionTest: rail junction yard for SovietGFX track sprites (tools/sgfx/junction_ingame.sh).
// Area A (0..15, 0..15): every one of the 63 flat track-bit combinations, electrified, one tile each,
//   bits = 1 + col + 8 * row at (2 * col, 2 * row) (X 1, Y 2, upper 4, lower 8, left 16, right 32).
// Area B (18.., 0..): the same in plain rail.
// Area C (0.., 18..): real layouts, electrified: a screen-vertical double track (left/right pieces)
//   crossed by an X double track, a screen-horizontal double track crossed by a Y double track, X and
//   Y double tracks crossing, crossovers both ways and a scissors crossover on X and Y lines.
// Area D: half-tile foundations (one corner raised, both parallel pieces) and plain slopes.
class JunctionTest extends AIController {
	function Start();
}

BX <- 36; BY <- 28;          // replaced in Start(): the candidate corner farthest from the towns
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function chk(ok, what) { if (!ok) AILog.Warning(what + ": " + AIError.GetLastErrorString()); }
TR <- [AIRail.RAILTRACK_NE_SW, AIRail.RAILTRACK_NW_SE, AIRail.RAILTRACK_NW_NE, AIRail.RAILTRACK_SW_SE,
       AIRail.RAILTRACK_NW_SW, AIRail.RAILTRACK_NE_SE];
function bits(x, y, b) {
	for (local i = 0; i < 6; i++) if (b & (1 << i)) chk(AIRail.BuildRailTrack(T(x, y), TR[i]), "bits " + b + " " + i);
}
X <- 1; Y <- 2; N <- 4; S <- 8; W <- 16; E <- 32;

function JunctionTest::Start()
{
	AICompany.SetName("Junction Test");
	// base corner: no water in the yard, as far from the towns as possible
	local best = -1000000;
	foreach (c in [[4, 4], [36, 4], [68, 4], [4, 36], [36, 36], [68, 36], [4, 68], [36, 68], [68, 68]]) {
		if (c[0] + 52 > 124 || c[1] + 56 > 124) continue;
		local wet = 0;
		for (local x = 0; x <= 52; x += 2) for (local y = 0; y <= 56; y += 2)
			{ local t = AIMap.GetTileIndex(c[0] + x, c[1] + y); if (AITile.IsWaterTile(t) || AITile.IsCoastTile(t) || AITile.IsStationTile(t) || AIIndustry.GetIndustryID(t) != 0xFFFF || AITile.GetTownAuthority(t) != 0xFFFF && !AITile.IsBuildable(t)) wet++; }
		local d = 100000;
		foreach (t, _ in AITownList()) d = min(d, AIMap.DistanceManhattan(AIMap.GetTileIndex(c[0] + 26, c[1] + 28), AITown.GetLocation(t)));
		local score = d - 1000 * wet;
		if (score > best) { best = score; BX = c[0]; BY = c[1]; }
	}
	AILog.Info("JNCT BASE " + BX + " " + BY);
	local rts = AIRailTypeList(); rts.Valuate(function(r) { return r; }); rts.Sort(AIList.SORT_BY_VALUE, true);
	local rail = rts.Begin(), elec = rts.Next();
	AILog.Info("JNCT rail " + rail + " " + AIRail.GetName(rail) + " elec " + elec + " " + AIRail.GetName(elec));
	for (local x = -1; x <= 52; x++) for (local y = -1; y <= 56; y++) AITile.DemolishTile(T(x, y));
	chk(AITile.LevelTiles(T(0, 0), T(52, 56)), "level");

	AIRail.SetCurrentRailType(elec);
	for (local b = 1; b < 64; b++) bits(2 * ((b - 1) % 8), 2 * ((b - 1) / 8), b);
	AIRail.SetCurrentRailType(rail);
	for (local b = 1; b < 64; b++) bits(18 + 2 * ((b - 1) % 8), 2 * ((b - 1) / 8), b);

	AIRail.SetCurrentRailType(elec);
	// C1: screen-vertical double track (lines of left/right pieces), crossed by an X double track
	for (local k = 0; k <= 12; k++) { bits(2 + k, 18 + k, W); bits(3 + k, 18 + k, E | W); bits(4 + k, 18 + k, E); }
	for (local x = 0; x <= 20; x++) { bits(x, 24, X); bits(x, 25, X); }
	// C2: screen-horizontal double track (upper/lower pieces), crossed by a Y double track
	for (local k = 0; k <= 12; k++) { bits(48 - k, 18 + k, N); bits(47 - k, 18 + k, S | N); bits(46 - k, 18 + k, S); }
	for (local y = 16; y <= 34; y++) { bits(40, y, Y); bits(41, y, Y); }
	// C3: X and Y double tracks crossing (diamond crossings)
	for (local x = 18; x <= 34; x++) { bits(x, 38, X); bits(x, 39, X); }
	for (local y = 32; y <= 46; y++) { bits(24, y, Y); bits(25, y, Y); }
	// C4: crossovers on the X double track (both hands) and a scissors crossover
	for (local x = 0; x <= 16; x++) { bits(x, 42, X); bits(x, 43, X); }
	bits(3, 42, S); bits(3, 43, N);           // from the NE: line 42 to line 43
	bits(7, 42, E); bits(7, 43, W);           // the other hand
	bits(11, 42, S | E); bits(11, 43, N | W); // scissors
	// C5: the same on a Y double track
	for (local y = 30; y <= 46; y++) { bits(30, y, Y); bits(31, y, Y); }
	bits(30, 33, S); bits(31, 33, N);
	bits(30, 37, W); bits(31, 37, E);
	bits(30, 41, S | W); bits(31, 41, N | E);
	// D: half-tile foundations: one corner raised, both parallel pieces; and the plain sloped pieces
	local corners = [[AITile.SLOPE_N, N | S], [AITile.SLOPE_S, N | S], [AITile.SLOPE_W, W | E], [AITile.SLOPE_E, W | E]];
	foreach (i, c in corners) { chk(AITile.RaiseTile(T(2 + 3 * i, 50), c[0]), "raise " + i); bits(2 + 3 * i, 50, c[1]); }
	local singles = [[AITile.SLOPE_N, S], [AITile.SLOPE_S, N], [AITile.SLOPE_W, E], [AITile.SLOPE_E, W]];
	foreach (i, c in singles) { chk(AITile.RaiseTile(T(2 + 3 * i, 54), c[0]), "raise s" + i); bits(2 + 3 * i, 54, c[1]); }
	AILog.Info("JNCT done");
	while (true) this.Sleep(1000);
}
