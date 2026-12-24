// EndsTest: diagonal track straight in front of everything that ends at a tile edge (tools/sgfx/yard.sh, ends_ai).
// Columns: bridge over flat ground, depots, station, level crossing, slope, tunnel. Rows per rail type: X axis with the
// one hand, X axis with the other, X axis straight (the reference), then the same three on the Y axis.
// Logs "YARD SPOT name x y" for yard.sh (one per rail type and axis: use SIZE=7400x3700), "FAIL what: error" for anything that could not be built, "YARD DONE" at the end.
class EndsTest extends AIController { h0 = 0; function Start(); function Ends(x, y, axis, hand, len, what); function Ridge(x, y, axis, len, w); }

BX <- 8; BY <- 8;
function T(x, y) { return AIMap.GetTileIndex(BX + x, BY + y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }
XX <- AIRail.RAILTRACK_NE_SW; YY <- AIRail.RAILTRACK_NW_SE; N <- AIRail.RAILTRACK_NW_NE; S <- AIRail.RAILTRACK_SW_SE;
W <- AIRail.RAILTRACK_NW_SW; E <- AIRail.RAILTRACK_NE_SE;
// pieces at the low end (their SW or SE edge touches the object) and at the high end (NE or NW edge), per hand
LOW <- [[W, S, XX], [E, S, YY]]; HIGH <- [[N, E, XX], [N, W, YY]];

function at(x, y, axis, along, across) { return axis == 0 ? T(x + along, y + across) : T(x + across, y + along); }

function EndsTest::Ends(x, y, axis, hand, len, what)
{
	chk(AIRail.BuildRailTrack(at(x, y, axis, -1, 0), LOW[axis][hand]), what + " low");
	chk(AIRail.BuildRailTrack(at(x, y, axis, len, 0), HIGH[axis][hand]), what + " high");
}

// a ridge one level high: slope tiles at 0 and len - 1, flat top between, three tiles wide
function EndsTest::Ridge(x, y, axis, len, w)
{
	for (local a = 1; a < len - 1; a++) for (local c = -w; c <= w; c++) {
		local t = at(x, y, axis, a, c);
		foreach (cor in [AITile.SLOPE_N, AITile.SLOPE_E, AITile.SLOPE_S, AITile.SLOPE_W])
			if (!(AITile.GetSlope(t) == AITile.SLOPE_FLAT && AITile.GetMinHeight(t) > this.h0)) {
				local k = cor == AITile.SLOPE_N ? AITile.CORNER_N : cor == AITile.SLOPE_E ? AITile.CORNER_E : cor == AITile.SLOPE_S ? AITile.CORNER_S : AITile.CORNER_W;
				if (AITile.GetCornerHeight(t, k) <= this.h0) chk(AITile.RaiseTile(t, cor), "raise");
			}
	}
}

function EndsTest::Start()
{
	AICompany.SetName("Ends Test");
	this.h0 = AITile.GetMinHeight(T(0, 0));
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	local rts = AIRailTypeList(); rts.Valuate(function(r) { return r; }); rts.Sort(AIList.SORT_BY_VALUE, true);
	local n = 0;
	foreach (rt, _ in rts) {
		AIRail.SetCurrentRailType(rt);
		for (local axis = 0; axis < 2; axis++) for (local hand = 0; hand < 3; hand++) {
			local what = AIRail.GetName(rt) + " axis " + axis + " hand " + hand + " ";
			// everything lies along one line per hand, 7 tiles apart, so a row is a strip along the axis
			local o = 3 + 26 * n + 4 * hand + (axis == 1 ? 13 : 0);      // across
			local p = function(i) : (o, axis) { return axis == 0 ? [3 + 8 * i, o] : [58 + o % 52, 3 + 8 * i + (o >= 52 ? 56 : 0)]; };
			local q = p(0);
			local list = AIBridgeList_Length(4);
			chk(AIBridge.BuildBridge(AIVehicle.VT_RAIL, hand == 1 && list.HasItem(0) ? 0 : 1, at(q[0], q[1], axis, 0, 0), at(q[0], q[1], axis, 3, 0)), what + "bridge");
			this.Ends(q[0], q[1], axis, hand, 4, what + "bridge");
			q = p(1);
			chk(AIRail.BuildRailDepot(at(q[0], q[1], axis, 0, 0), at(q[0], q[1], axis, -1, 0)), what + "depot low");
			chk(AIRail.BuildRailDepot(at(q[0], q[1], axis, 1, 0), at(q[0], q[1], axis, 2, 0)), what + "depot high");
			this.Ends(q[0], q[1], axis, hand, 2, what + "depot");
			q = p(2);
			chk(AIRail.BuildRailStation(at(q[0], q[1], axis, 0, 0), axis == 0 ? XX : YY, 1, 2, AIStation.STATION_NEW), what + "station");
			this.Ends(q[0], q[1], axis, hand, 2, what + "station");
			q = p(3);
			chk(AIRoad.BuildRoad(at(q[0], q[1], axis, 0, -1), at(q[0], q[1], axis, 0, 1)), what + "road");
			chk(AIRail.BuildRailTrack(at(q[0], q[1], axis, 0, 0), axis == 0 ? XX : YY), what + "crossing");
			this.Ends(q[0], q[1], axis, hand, 1, what + "crossing");
			q = p(4);
			this.Ridge(q[0], q[1], axis, 3, 0);
			for (local a = 0; a < 3; a++) chk(AIRail.BuildRailTrack(at(q[0], q[1], axis, a, 0), axis == 0 ? XX : YY), what + "slope " + a);
			this.Ends(q[0], q[1], axis, hand, 3, what + "slope");
			q = p(5);
			this.Ridge(q[0], q[1], axis, 4, 1);
			chk(AITunnel.BuildTunnel(AIVehicle.VT_RAIL, at(q[0], q[1], axis, 0, 0)), what + "tunnel");
			this.Ends(q[0], q[1], axis, hand, 4, what + "tunnel");
			if (hand == 1) {
				q = p(2);
				local t = at(q[0], q[1], axis, 6, 0);           // the middle of the strip
				AILog.Info("YARD SPOT " + rt + (axis == 0 ? "x" : "y") + " " + AIMap.GetTileX(t) + " " + AIMap.GetTileY(t));
			}
		}
		n++;
	}
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
