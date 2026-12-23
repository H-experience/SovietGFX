/* ind_dockgame.sh: appended after railai/main.nut.in, replaces WaterPlan: the canal ring with ships,
   plus two docks (one per axis) on raised slopes at the ring's outer edges. */
function TryDock(t) {
	foreach (s in [AITile.SLOPE_NW, AITile.SLOPE_NE, AITile.SLOPE_SW, AITile.SLOPE_SE]) {
		if (!AITile.RaiseTile(t, s)) continue;
		if (AIMarine.BuildDock(t, AIStation.STATION_NEW)) { AILog.Info("SGFX DOCK " + AIMap.GetTileX(t) + " " + AIMap.GetTileY(t)); return true; }
		AITile.LowerTile(t, s);
	}
	AILog.Warning("dock failed at " + AIMap.GetTileX(t) + "," + AIMap.GetTileY(t) + ": " + AIError.GetLastErrorString());
	return false;
}

function WaterPlan(x0, y0, p) {
	local w = p[3], h = p[4];
	Clear(x0 - 3, y0 - 3, w + 6, h + 6);
	for (local y = y0; y < y0 + h; y++)
		for (local x = x0; x < x0 + w; x++)
			if (x < x0 + 3 || x >= x0 + w - 3 || y < y0 + 3 || y >= y0 + h - 3)
				if (!AIMarine.BuildCanal(AIMap.GetTileIndex(x, y))) AILog.Warning("canal " + x + "," + y + ": " + AIError.GetLastErrorString());
	TryDock(AIMap.GetTileIndex(x0 + w / 2 - 3, y0 - 1));
	TryDock(AIMap.GetTileIndex(x0 - 1, y0 + h / 2));
	TryDock(AIMap.GetTileIndex(x0 + w, y0 + h / 2 + 2));
	TryDock(AIMap.GetTileIndex(x0 + w / 2 + 2, y0 + h));
	local dt = AIMap.GetTileIndex(x0 + w / 2, y0 + 1);
	if (!AIMarine.BuildWaterDepot(dt, AIMap.GetTileIndex(x0 + w / 2 + 1, y0 + 1))) AILog.Warning("ship depot: " + AIError.GetLastErrorString());
	local buoys = [AIMap.GetTileIndex(x0 + w - 2, y0 + 1), AIMap.GetTileIndex(x0 + w - 2, y0 + h - 2),
	               AIMap.GetTileIndex(x0 + 1, y0 + h - 2), AIMap.GetTileIndex(x0 + 1, y0 + 1)];
	foreach (b in buoys) if (!AIMarine.BuildBuoy(b)) AILog.Warning("buoy: " + AIError.GetLastErrorString());
	foreach (n in p[5]) {
		local e = FindVehicle(AIVehicle.VT_WATER, n);
		if (e == null) continue;
		local v = AIVehicle.BuildVehicle(dt, e);
		if (!AIVehicle.IsValidVehicle(v)) { AILog.Warning("build " + n + ": " + AIError.GetLastErrorString()); continue; }
		foreach (b in buoys) AIOrder.AppendOrder(v, b, AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
		AIController.Sleep(150);
	}
}
