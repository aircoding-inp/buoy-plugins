# Every later version that was found: one after the other into main, or for somebody to look at.
set -eu
how=none
count=$(python3 -c 'import json; print(len(json.load(open("out/result.json", encoding="utf-8"))["all"]))')
for i in $(seq 0 $((count - 1))); do
  : > "$RUNNER_TEMP/one"
  GITHUB_OUTPUT="$RUNNER_TEMP/one" python3 tools/bot.py take out "$i" > /dev/null
  this=$(sed -n 's/^how=//p' "$RUNNER_TEMP/one"); BRANCH=$(sed -n 's/^branch=//p' "$RUNNER_TEMP/one"); TITLE=$(sed -n 's/^title=//p' "$RUNNER_TEMP/one")
  export BRANCH TITLE
  if [ "$this" = now ]; then
    bash tools/commit.sh "$TITLE" plugins packages
    how=now
  elif [ "$this" = ask ]; then
    # One that waits for an answer already is not asked for anew.
    if [ -z "$(gh pr list --head "$BRANCH" --state all --json number --jq '.[].number')" ]; then bash tools/propose.sh; git checkout -q main; else git checkout -q -- . && git clean -fdq plugins packages; fi
  fi
done
if [ "$how" = now ]; then git push -q origin HEAD:main; fi
echo "how=$how" >> "$GITHUB_OUTPUT"
