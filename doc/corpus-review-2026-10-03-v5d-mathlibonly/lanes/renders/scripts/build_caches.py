import sys, time
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import Names, constproj, rss_mb
t=time.time(); N=Names(); print("names", len(N.parent), round(time.time()-t), "s, rss", rss_mb())
t=time.time(); C=constproj(); print("consts", len(C["name"]), round(time.time()-t), "s, rss", rss_mb())
