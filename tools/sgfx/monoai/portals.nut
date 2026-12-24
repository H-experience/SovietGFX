/* SovietGFX test AI for mono_portals.sh: finds natural tunnel sites (inclined tiles with a short tunnel
   behind them) along both axes, on plain ground and on snow / desert, and builds a monorail and a maglev
   tunnel with a few track tiles and a level crossing in front of both ends. Logs "PORTAL <rt> <snow|plain> <axis> x y ex ey". */
class SgfxMono extends AIController { function Start(); }

// by name: which rail types are on offer (and so their order) depends on the year
function PickRail(name) {
	for (local t = 0; t < 64; t++) {
		if (AIRail.IsRailTypeAvailable(t) && AIRail.GetName(t).tolower().find(name) != null) { AIRail.SetCurrentRailType(t); return true; }
	}
	AILog.Warning("no rail type " + name);
	return false;
}

function Covered(t) {
	local k = AITile.GetTerrainType(t);
	return k == AITile.TERRAIN_SNOW || k == AITile.TERRAIN_DESERT;
}

function Approach(t, d) {
	for (local i = 1; i <= 4; i++) {
		AIRail.BuildRailTrack(t + d * i, (d == 1 || d == -1) ? AIRail.RAILTRACK_NE_SW : AIRail.RAILTRACK_NW_SE);
	}
	// a road across the second track tile: a level crossing on this ground
	local c = t + d * 2, side = (d == 1 || d == -1) ? AIMap.GetMapSizeX() : 1;
	AIRoad.BuildRoad(c - side, c + side);
}

function SgfxMono::Start() {
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	AIRoad.SetCurrentRoadType(AIRoad.ROADTYPE_ROAD);
	local sx = AIMap.GetMapSizeX(), sy = AIMap.GetMapSizeY();
	foreach (rt in ["monorail", "maglev"]) {
		if (!PickRail(rt)) continue;
		foreach (snow in [true, false]) foreach (axis in ["x", "y"]) {
			local done = false;
			for (local y = 12; y < sy - 12 && !done; y++) for (local x = 12; x < sx - 12 && !done; x++) {
				local t = AIMap.GetTileIndex(x, y), s = AITile.GetSlope(t);
				if (axis == "x" ? (s != AITile.SLOPE_NE && s != AITile.SLOPE_SW) : (s != AITile.SLOPE_NW && s != AITile.SLOPE_SE)) continue;
				if (Covered(t) != snow || !AITile.IsBuildable(t)) continue;
				local e = AITunnel.GetOtherTunnelEnd(t);
				if (!AIMap.IsValidTile(e) || !AITile.IsBuildable(e) || Covered(e) != snow) continue;
				local n = AIMap.DistanceManhattan(t, e);
				if (n < 3 || n > 9) continue;
				if (!AITunnel.BuildTunnel(AIVehicle.VT_RAIL, t)) continue;
				local step = axis == "x" ? 1 : sx;
				local d = e > t ? -step : step;
				Approach(t, d);
				Approach(e, -d);
				AILog.Info("PORTAL " + rt + " " + (snow ? "snow" : "plain") + " " + axis + " " + x + " " + y + " " +
					AIMap.GetTileX(e) + " " + AIMap.GetTileY(e));
				done = true;
			}
			if (!done) AILog.Warning("no site: " + rt + " " + (snow ? "snow" : "plain") + " " + axis);
		}
	}
	AILog.Info("SGFX DONE");
	while (true) this.Sleep(1000);
}
