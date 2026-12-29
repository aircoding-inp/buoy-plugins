# commit.sh <message> <path>...
set -eu
message=$1; shift
git config user.name github-actions
git config user.email 41898282+github-actions[bot]@users.noreply.github.com
git add -A -- "$@"
git commit -q -m "$message"
