#!/bin/bash
# post.sh : verify frame counts, encode ProRes 422 HQ, build contact sheets (every 4th frame, 12 columns)
cd "$(dirname "$0")"
for S in cg1 cg2 cg3; do
  n=$(ls out/$S/${S}_*.png 2>/dev/null | wc -l)
  first=$(ls out/$S/${S}_*.png | head -1 | xargs basename)
  last=$(ls out/$S/${S}_*.png | tail -1 | xargs basename)
  echo "== $S: $n png frames ($first .. $last)"
  bash encode.sh $S
  python -I sheet.py out/$S out/${S}_sheet.jpg 12 216 4
done
