/* ind_aptgame.sh: all nine airport types, aircraft shuttling between them */
function AirPlan(xb, yb, p) {
	local x0 = 88, y0 = 4;
	AILog.Info("SGFX AREA " + x0 + " " + y0);
	Clear(x0 - 1, y0 - 1, 36, 22);
	for (local y = y0 + 22; y < y0 + 34; y++) for (local x = x0 - 6; x < x0 + 40; x++) AITile.PlantTree(AIMap.GetTileIndex(x, y));
	for (local y = y0 - 8; y < y0 - 2; y++) for (local x = x0 - 6; x < x0 + 40; x++) AITile.PlantTree(AIMap.GetTileIndex(x, y));
	local types = [[AIAirport.AT_INTERCON, 0, 0], [AIAirport.AT_INTERNATIONAL, 11, 0], [AIAirport.AT_COMMUTER, 20, 0],
	               [AIAirport.AT_HELISTATION, 20, 6], [AIAirport.AT_HELIDEPOT, 26, 0], [AIAirport.AT_METROPOLITAN, 26, 4],
	               [AIAirport.AT_SMALL, 0, 13], [AIAirport.AT_LARGE, 6, 13], [AIAirport.AT_HELIPORT, 14, 13]];
	local built = [];
	foreach (a in types) {
		local t = AIMap.GetTileIndex(x0 + a[1], y0 + a[2]);
		if (AIAirport.BuildAirport(t, a[0], AIStation.STATION_NEW)) { if (AIAirport.GetNumHangars(t) > 0) built.append(t); AILog.Info("SGFX APT " + a[0] + " " + (x0 + a[1]) + " " + (y0 + a[2])); }
		else AILog.Warning("airport " + a[0] + ": " + AIError.GetLastErrorString());
	}
	if (built.len() < 2) return;
	local i = 0;
	foreach (n in p[3]) {
		local e = FindVehicle(AIVehicle.VT_AIR, n);
		if (e == null) continue;
		local hangar = AIAirport.GetHangarOfAirport(built[i % built.len()]);
		local v = AIVehicle.BuildVehicle(hangar, e);
		if (!AIVehicle.IsValidVehicle(v)) { AILog.Warning("build " + n + ": " + AIError.GetLastErrorString()); i++; continue; }
		AIOrder.AppendOrder(v, built[i % built.len()], AIOrder.OF_NONE);
		AIOrder.AppendOrder(v, built[(i + 1) % built.len()], AIOrder.OF_NONE);
		AIVehicle.StartStopVehicle(v);
		i++;
		AIController.Sleep(50);
	}
}
