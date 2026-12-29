# Puts what `bot.py take` has laid down on a branch, and asks for somebody to look at it. BRANCH, TITLE: from there.
set -eu
git checkout -q -B "$BRANCH"
bash tools/commit.sh "$TITLE" plugins packages
# The same again changes nothing: another version has another branch.
git push -q --force origin "$BRANCH"
if [ -z "$(gh pr list --head "$BRANCH" --state open --json number --jq '.[].number')" ]; then
  gh pr create --base main --head "$BRANCH" --title "$TITLE" --body-file out/say.md
else
  gh pr edit "$BRANCH" --title "$TITLE" --body-file out/say.md
fi
