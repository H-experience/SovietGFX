// PlaneYard: every aircraft of the year flying between two big airports (tools/sgfx/yard.sh, plane_ai). YEAR=2030 has them all but the oldest.
// Spots: both airports (a1, b1 at 1x, a4, b4 at 4x) and the approach between them. For flicker give the yard.sav to saveflicker.sh.
class PlaneYard extends AIController { function Start(); }

COLOUR <- AICompany.COLOUR_BLUE;
function T(x, y) { return AIMap.GetTileIndex(x, y); }
function chk(ok, what) { if (!ok) AILog.Warning("FAIL " + what + ": " + AIError.GetLastErrorString()); return ok; }

function PlaneYard::Start()
{
	AICompany.SetName("Plane Yard");
	AICompany.SetPrimaryLiveryColour(AICompany.LS_DEFAULT, COLOUR);
	AICompany.SetLoanAmount(AICompany.GetMaxLoanAmount());
	local type = null, ports = [];
	foreach (t in [AIAirport.AT_INTERCON, AIAirport.AT_INTERNATIONAL, AIAirport.AT_METROPOLITAN, AIAirport.AT_LARGE, AIAirport.AT_SMALL])
		if (AIAirport.IsValidAirportType(t)) { type = t; break; }
	foreach (area in [[20, 20], [130, 130]]) {                    // the first free place in each corner of the map
		local done = false;
		for (local y = area[1]; y < area[1] + 90 && !done; y += 6) for (local x = area[0]; x < area[0] + 90 && !done; x += 6)
			if (AITile.IsBuildableRectangle(T(x, y), 12, 12) && AIAirport.BuildAirport(T(x + 1, y + 1), type, AIStation.STATION_NEW)) {
				done = true;
				ports.append(T(x + 1, y + 1));
				local n = area[0] == 20 ? "a" : "b";
				AILog.Info("YARD SPOT " + n + "1 " + (x + 5) + " " + (y + 5) + " normal 1280x720");
				AILog.Info("YARD SPOT " + n + "4 " + (x + 5) + " " + (y + 5) + " big 5120x2880");
			}
		chk(done, "airport");
	}
	if (ports.len() < 2) return;
	local l = AIEngineList(AIVehicle.VT_AIR), k = 0;
	l.Valuate(function(e) { return e; });
	l.Sort(AIList.SORT_BY_VALUE, true);
	foreach (e, _ in l) {
		if (!AIEngine.IsBuildable(e)) continue;
		local v = AIVehicle.BuildVehicle(AIAirport.GetHangarOfAirport(ports[k % 2]), e);
		if (!chk(AIVehicle.IsValidVehicle(v), "build " + AIEngine.GetName(e))) continue;
		chk(AIOrder.AppendOrder(v, ports[(k + 1) % 2], AIOrder.OF_NONE), "order");
		chk(AIOrder.AppendOrder(v, ports[k % 2], AIOrder.OF_NONE), "order");
		AIVehicle.StartStopVehicle(v);
		k++;
		this.Sleep(40);
	}
	AILog.Info(k + " aircraft");
	AILog.Info("YARD DONE");
	while (true) this.Sleep(1000);
}
