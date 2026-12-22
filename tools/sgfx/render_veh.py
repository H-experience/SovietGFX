"""blender -b -P tools/sgfx/render_veh.py -- OUTDIR [ID ...]: render.py with the vehicle jobs
added (for testing before jobs.py imports jobs_vehicles). Renders only model "veh" by default."""
import os, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jobs, jobs_vehicles
if not any(j["model"] == "veh" for j in jobs.JOBS):
    jobs_vehicles.add_vehicles(jobs.add)
if len(sys.argv) - sys.argv.index("--") == 2:
    sys.argv.append("veh")
runpy.run_path(os.path.join(HERE, "render.py"), run_name="__main__")
