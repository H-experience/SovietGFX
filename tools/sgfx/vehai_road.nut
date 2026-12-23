/* Road plan for vehgame.sh: ["road", dx, dy, L, [vehicle names...]]: a square road loop of side L
 * with a depot and a short spur; the vehicles shuttle between two corners of the loop, so they
 * drive both ways round it (all 8 directions: straights and the diagonal turns). */
function RoadPlan(x0, y0, p) {
	local L = p[3];
	Clear(x0 - 2, y0 - 2, L + 5, L + 5);
	AIRoad.SetCurrentRoadType(AIRoadTypeList(AIRoad.ROADTRAMTYPES_ROAD).Begin());
	local c = [AIMap.GetTileIndex(x0, y0), AIMap.GetTileIndex(x0 + L, y0), AIMap.GetTileIndex(x0 + L, y0 + L),
	           AIMap.GetTileIndex(x0, y0 + L)];
	for (local i = 0; i < 4; i++)
		if (!AIRoad.BuildRoad(c[i], c[(i + 1) % 4])) AILog.Warning("road: " + AIError.GetLastErrorString());
	local front = AIMap.GetTileIndex(x0 + L / 2, y0), depot = AIMap.GetTileIndex(x0 + L / 2, y0 - 1);
	if (!AIRoad.BuildRoadDepot(depot, front)) AILog.Warning("road depot: " + AIError.GetLastErrorString());
	AIRoad.BuildRoad(depot, front);
	local i = 0;
	foreach (n in p[4]) {
		local e = FindVehicle(AIVehicle.VT_ROAD, n);
		if (e == null) continue;
		local v = AIVehicle.BuildVehicle(depot, e);
		if (!AIVehicle.IsValidVehicle(v)) { AILog.Warning("build " + n + ": " + AIError.GetLastErrorString()); continue; }
		AIOrder.AppendOrder(v, c[(i % 2) ? 0 : 2], AIOrder.OF_NONE);
		AIOrder.AppendOrder(v, c[(i % 2) ? 2 : 0], AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
		i++;
		AIController.Sleep(60);
	}
}
