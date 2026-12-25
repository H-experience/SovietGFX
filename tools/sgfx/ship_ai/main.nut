/* Every ship in every heading and at everything ships touch (yard.sh, LAND=generated).
 * Spots: course (a ring at sea that needs all eight headings), dock0..dock3 (a ship of each kind in turn waiting at a dock on each side),
 * lockx, locky (canal, lock, canal, aqueduct, canal), if the map has the place. */
class ShipTest extends AIController {
	ships = [];
	used = null;
	function Start();
	function At(x, y) { return AIMap.GetTileIndex(x, y); }
	function Fail(what) { AILog.Info("FAIL " + what + ": " + AIError.GetLastErrorString()); }
	function Spot(name, x, y) { AILog.Info("YARD SPOT " + name + " " + x + " " + y); this.used.AddItem(At(x, y), 0); }
	function Free(x, y, r) { foreach (t, _ in this.used) if (AIMap.DistanceMax(t, At(x, y)) < r) return false; return true; }
	function All(x, y, w, h, f) { for (local i = 0; i < w; i++) for (local j = 0; j < h; j++) if (!f(At(x + i, y + j))) return false; return true; }
	function Launch(depot, engine, orders, flags);
	function Course(x, y, l);
	function Docks();
	function Canal(dir);
}

function ShipTest::Launch(depot, engine, orders, flags) {
	local v = AIVehicle.BuildVehicle(depot, engine);
	if (!AIVehicle.IsValidVehicle(v)) { this.Fail("ship " + AIEngine.GetName(engine)); return -1; }
	foreach (i, o in orders) if (!AIOrder.AppendOrder(v, o, i == 0 ? flags : AIOrder.OF_NONE)) this.Fail("order");
	AIVehicle.StartStopVehicle(v);
	return v;
}

/* The ring: legs of l tiles along both axes and both diagonals. The depot is on its first leg. */
function ShipTest::Course(x, y, l) {
	local legs = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]], buoys = [];
	foreach (d in legs) {
		if (!AIMarine.BuildBuoy(At(x, y))) this.Fail("buoy");
		buoys.append(At(x, y));
		x += d[0] * l; y += d[1] * l;
	}
	if (!AIMarine.BuildWaterDepot(At(x + 2, y), At(x + 3, y))) { this.Fail("course depot"); return; }
	this.Spot("course", x + l / 2, y + 3 * l / 2);
	for (local k = 0; k < 12; k++) {
		local o = []; for (local i = 1; i <= 8; i++) o.append(buoys[i % 8]);
		this.Launch(At(x + 2, y), this.ships[k % 4], o, AIOrder.OF_NONE);
		this.Sleep(170);
	}
}

/* One dock on each kind of coast slope, a depot and a buoy off it; the ship waits at the dock for a cargo that never comes. */
function ShipTest::Docks() {
	local X = AIMap.GetMapSizeX(), Y = AIMap.GetMapSizeY();
	local out = {}; out[AITile.SLOPE_SW] <- [-1, 0]; out[AITile.SLOPE_NW] <- [0, 1]; out[AITile.SLOPE_NE] <- [1, 0]; out[AITile.SLOPE_SE] <- [0, -1];
	local n = 0, wide = AIStation.STATION_NEW;
	for (local round = 0; round < 2; round++) foreach (slope, d in out) {
		local done = false;
		for (local x = 14; x < X - 14 && !done; x++) for (local y = 14; y < Y - 14 && !done; y++) {
			local t = At(x, y);
			if (AITile.GetSlope(t) != slope || !AITile.IsCoastTile(t) || !this.Free(x, y, 16)) continue;
			local ok = true;       // open water in front: 3 wide, 9 long
			for (local i = 1; i <= 9 && ok; i++) for (local j = -1; j <= 1 && ok; j++) ok = AITile.IsSeaTile(At(x + d[0] * i + d[1] * j, y + d[1] * i + d[0] * j));
			if (!ok) continue;
			if (AITile.HasTreeOnTile(t)) AITile.DemolishTile(t);
			if (!AIMarine.BuildDock(t, wide)) continue;
			done = true;
			local a = At(x + d[0] * 6, y + d[1] * 6), b = At(x + d[0] * 7, y + d[1] * 7);
			if (!AIMarine.BuildWaterDepot(a, b)) { this.Fail("dock depot"); continue; }
			this.Spot("dock" + n, x + d[0] * 2, y + d[1] * 2);
			this.Launch(a, this.ships[(n * 5 + 1) % 4], [t], AIOrder.OF_FULL_LOAD);
			if (round == 0) this.Launch(a, this.ships[(n + 3) % 4], [t], AIOrder.OF_FULL_LOAD);
			n++;
		}
		if (!done) AILog.Info("no place for a dock, slope " + slope);
	}
}

/* 17 x 5 tiles of flat land: three of canal with the depot, a lock up, canal, an aqueduct over the low ground, canal. */
function ShipTest::Canal(dir) {
	local X = AIMap.GetMapSizeX(), Y = AIMap.GetMapSizeY(), name = dir ? "locky" : "lockx";
	for (local x = 6; x < X - 28; x++) for (local y = 6; y < Y - 28; y++) {
		if (!this.Free(x, y, 24)) continue;
		local z = AITile.GetMinHeight(At(x, y)), self = this;
		if (z < 1 || !this.All(x, y, dir ? 5 : 21, dir ? 21 : 5, function(t) : (z) {
			return AITile.GetSlope(t) == AITile.SLOPE_FLAT && AITile.GetMinHeight(t) == z && (AITile.IsBuildable(t) || AITile.HasTreeOnTile(t)); })) continue;
		local T = function(a, b) : (x, y, dir) { return dir ? AIMap.GetTileIndex(x + b, y + a) : AIMap.GetTileIndex(x + a, y + b); };
		for (local a = 0; a < 21; a++) for (local b = 0; b < 5; b++) if (AITile.HasTreeOnTile(T(a, b))) AITile.DemolishTile(T(a, b));
		foreach (r in [[7, 11], [16, 20]]) for (local a = r[0]; a <= r[1]; a++) for (local b = 1; b <= 4; b++)       // two plateaus one level up
			if (AITile.GetMinHeight(T(a, b)) == z) AITile.RaiseTile(T(a, b), AITile.SLOPE_N);
		foreach (a in [1, 2, 3, 4]) if (!AIMarine.BuildCanal(T(a, 2))) this.Fail(name + " canal " + a);
		foreach (a in [8, 9, 17, 18]) if (!AIMarine.BuildCanal(T(a, 2))) this.Fail(name + " high canal " + a);
		if (!AIMarine.BuildLock(T(6, 2))) this.Fail(name + " lock");
		if (!AIBridge.BuildBridge(AIVehicle.VT_WATER, 0, T(11, 2), T(15, 2)) && !AIBridge.BuildBridge(AIVehicle.VT_WATER, 0, T(10, 2), T(16, 2))) this.Fail(name + " aqueduct");
		if (AITile.GetSlope(T(10, 2)) == AITile.SLOPE_FLAT) AIMarine.BuildCanal(T(10, 2));
		if (AITile.GetSlope(T(16, 2)) == AITile.SLOPE_FLAT) AIMarine.BuildCanal(T(16, 2));
		if (!AIMarine.BuildWaterDepot(T(2, 2), T(3, 2))) { this.Fail(name + " depot"); return; }
		AIMarine.BuildBuoy(T(1, 2)); AIMarine.BuildBuoy(T(18, 2));
		this.Spot(name, x + (dir ? 2 : 6), y + (dir ? 6 : 2));
		this.Spot(name + "_aq", x + (dir ? 2 : 13), y + (dir ? 13 : 2));
		for (local k = 0; k < 4; k++) { this.Launch(T(2, 2), this.ships[k], [T(18, 2), T(1, 2)], AIOrder.OF_NONE); this.Sleep(250); }
		return;
	}
	AILog.Info("no place for " + name);
}

function ShipTest::Start() {
	AICompany.SetName("Sudokhodstvo"); AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	AICompany.SetAutoRenewStatus(false);
	this.used = AIList();
	local l = AIEngineList(AIVehicle.VT_WATER), r = [];
	l.Valuate(AIEngine.IsBuildable); l.KeepValue(1);
	l.Valuate(AIEngine.GetCapacity); l.Sort(AIList.SORT_BY_VALUE, false);
	for (local e = l.Begin(); !l.IsEnd(); e = l.Next()) { r.append(e); AILog.Info("ship: " + AIEngine.GetName(e)); }
	this.ships = r.len() > 4 ? [r[0], r[2], r[r.len() - 3], r[r.len() - 2]] : r;         // in 1990: tanker, cargo ship, ferry, hovercraft
	while (this.ships.len() < 4) this.ships.append(this.ships[0]);
	this.Canal(0); this.Canal(1);
	this.Docks();
	local L = 5, X = AIMap.GetMapSizeX(), Y = AIMap.GetMapSizeY(), found = false;
	for (local x = 14; x < X - 24 && !found; x += 2) for (local y = 8; y < Y - 24 && !found; y += 2)
		if (this.Free(x, y + 7, 20) && this.All(x - 5, y, 16, 16, AITile.IsSeaTile)) { found = true; this.Course(x, y, L); }
	if (!found) AILog.Info("no place for course");
	this.Sleep(600);
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
