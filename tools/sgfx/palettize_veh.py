#!/usr/bin/env python3
"""palettize_veh.py RENDERDIR: palettize.py with the vehicle jobs added (testing helper)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jobs, jobs_vehicles, palettize
if not any(j["model"] == "veh" for j in jobs.JOBS):
    jobs_vehicles.add_vehicles(jobs.add)
palettize.main()
