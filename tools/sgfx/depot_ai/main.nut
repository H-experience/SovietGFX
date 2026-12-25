/* Ship depots in both directions with ships of every size going through them (yard.sh, LAND=generated for sea and river).
 * Spots: canal1x, canal1y (one tile wide), canal3x, canal3y (three wide, a depot in the middle), seax, seay, riverx, rivery (if the map has one). */
class DepotTest extends AIController {
	lanes = [];             // [name, depot, buoy, buoy, engines]
	function Launch();
	function Start();
	function At(x, y) { return AIMap.GetTileIndex(x, y); }
	function Fail(what) { AILog.Info("FAIL " + what + ": " + AIError.GetLastErrorString()); }
	function Ships();
	function Lane(name, x, y, dx, dy, len, ships);
	function Flat(x, y, w, h);
	function All(x, y, w, h, f);
}

function DepotTest::Ships() {
	local l = AIEngineList(AIVehicle.VT_WATER), r = [];
	l.Valuate(AIEngine.IsBuildable); l.KeepValue(1);
	l.Valuate(AIEngine.GetCapacity); l.Sort(AIList.SORT_BY_VALUE, false);
	for (local e = l.Begin(); !l.IsEnd(); e = l.Next()) { r.append(e); AILog.Info("ship: " + AIEngine.GetName(e)); }
	if (r.len() > 4) r = [r[0], r[2], r[r.len() - 3], r[r.len() - 2]];       // in 1990: tanker, cargo ship, ferry, hovercraft
	return r;
}

function DepotTest::Flat(x, y, w, h) {
	local z = AITile.GetMinHeight(At(x, y));
	if (z < 1) return false;
	for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) {
		local t = At(x + i, y + j);
		if (AITile.GetSlope(t) != AITile.SLOPE_FLAT || AITile.GetMinHeight(t) != z || !(AITile.IsBuildable(t) || AITile.HasTreeOnTile(t))) return false;
	}
	return true;
}

function DepotTest::All(x, y, w, h, f) {
	for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) if (!f(At(x + i, y + j))) return false;
	return true;
}

/* A depot in the middle of a straight stretch of len tiles from (x, y), a buoy at each end, ships going to and fro and into the depot. */
function DepotTest::Lane(name, x, y, dx, dy, len, ships) {
	local m = len / 2 - 1;
	local d = At(x + dx * m, y + dy * m);
	if (!AIMarine.BuildWaterDepot(d, d + At(dx, dy))) { this.Fail(name + " depot"); return; }
	local a = At(x, y), b = At(x + dx * (len - 1), y + dy * (len - 1));
	if (!AIMarine.BuildBuoy(a) || !AIMarine.BuildBuoy(b)) this.Fail(name + " buoy");
	AILog.Info("YARD SPOT " + name + " " + (x + dx * m + dx) + " " + (y + dy * m + dy));
	this.lanes.append([name, d, a, b, ships]);
}

/* One ship per lane and round, so that they do not leave a depot all at once. */
function DepotTest::Launch() {
	for (local k = 0; k < 4; k++) {
		foreach (l in this.lanes) {
			if (k >= l[4].len()) continue;
			local v = AIVehicle.BuildVehicle(l[1], l[4][k]);
			if (!AIVehicle.IsValidVehicle(v)) { this.Fail(l[0] + " ship"); continue; }
			AIOrder.AppendOrder(v, k % 2 ? l[2] : l[3], AIOrder.OF_NONE);
			if (k == 0) AIOrder.AppendOrder(v, l[1], AIOrder.OF_NONE);
			AIOrder.AppendOrder(v, k % 2 ? l[3] : l[2], AIOrder.OF_NONE);
			AIVehicle.StartStopVehicle(v);
		}
		this.Sleep(300);
	}
}

function DepotTest::Start() {
	AICompany.SetName("Sudoremont"); AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	AICompany.SetAutoRenewStatus(false);
	local ships = this.Ships(), X = AIMap.GetMapSizeX(), Y = AIMap.GetMapSizeY();
	local done = {}, used = AIList();
	local free = function(x, y, r) : (used) { foreach (t, _ in used) if (AIMap.DistanceMax(t, AIMap.GetTileIndex(x, y)) < r) return false; return true; }
	for (local x = 6; x < X - 24; x += 2) for (local y = 6; y < Y - 24; y += 2) {
		foreach (dir in [0, 1]) {
			local dx = 1 - dir, dy = dir, s = dir ? "y" : "x";
			foreach (w in [1, 3]) {
				local n = "canal" + w + s;
				if (n in done || !free(x, y, 18) || !this.Flat(x, y, dir ? w + 2 : 14, dir ? 14 : w + 2)) continue;
				done[n] <- 1; used.AddItem(At(x, y), 0);
				for (local i = 0; i < 12; i++) for (local j = 0; j < w; j++) {
					local t = dir ? At(x + 1 + j, y + 1 + i) : At(x + 1 + i, y + 1 + j);
					if (AITile.HasTreeOnTile(t)) AITile.DemolishTile(t);
					if (!AIMarine.BuildCanal(t)) this.Fail(n + " canal");
				}
				this.Lane(n, x + 1 + (dir ? w / 2 : 0), y + 1 + (dir ? 0 : w / 2), dx, dy, 12, w == 1 ? [ships[0]] : ships);
			}
			local n = "sea" + s;
			if (!(n in done) && free(x, y, 18) && this.All(x - 2, y - 2, dir ? 7 : 18, dir ? 18 : 7, AITile.IsSeaTile)) {
				done[n] <- 1; used.AddItem(At(x, y), 0);
				this.Lane(n, x, y, dx, dy, 14, ships);
			}
		}
	}
	local rivers = AITileList(); rivers.AddRectangle(At(6, 6), At(X - 12, Y - 12));
	rivers.Valuate(AITile.IsRiverTile); rivers.KeepValue(1);
	foreach (c, _ in rivers) foreach (dir in [0, 1]) {
		local x = AIMap.GetTileX(c), y = AIMap.GetTileY(c), n = "river" + (dir ? "y" : "x"), dx = 1 - dir, dy = dir;
		if (n in done || !free(x, y, 8)) continue;
		local ok = true;
		for (local i = 0; i < 4 && ok; i++) { local t = At(x + dx * i, y + dy * i); ok = AITile.IsRiverTile(t) && AITile.GetSlope(t) == AITile.SLOPE_FLAT; }
		if (ok) { done[n] <- 1; used.AddItem(At(x, y), 0); this.Lane(n, x, y, dx, dy, 4, [ships[ships.len() - 2]]); }
	}
	foreach (n in ["canal1x", "canal1y", "canal3x", "canal3y", "seax", "seay", "riverx", "rivery"]) if (!(n in done)) AILog.Info("no place for " + n);
	this.Launch();
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
