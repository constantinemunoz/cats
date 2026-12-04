import json, os, sys, time
S=sys.argv[1]; k=int(sys.argv[2])
b=json.load(open(os.path.join(S,"batches.json")))[k-1]
while True:
    missing=[n for n in b if not os.path.exists(os.path.join(S,"metrics",n+".json"))]
    if not missing: break
    time.sleep(10)
time.sleep(15)
bad=[n for n in b if json.load(open(os.path.join(S,"metrics",n+".json")))["frames30"]<10]
print(f"batch {k} ready; bad={bad}")
