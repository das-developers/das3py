#!/bin/bash
# The mechanical part of buildfiles/releasing.md: the things a script can
# tell about a release.  Normally run as 'make release_check'.  Exits
# non-zero if anything is wrong, after reporting everything it finds.
#
#   RELEASE_DIRTY  'yes' to pass a tree with uncommitted changes, for a
#                  look before the release commit
#
# It can't tell whether the README describes the release;
# buildfiles/releasing.md lists what to read for that.
set -o pipefail

TOP=$(cd "$(dirname "$0")/.." && pwd)
cd "$TOP"

nFail=0
fail(){ echo "  FAIL  $*"; nFail=$((nFail + 1)); }
okay(){ echo "  ok    $*"; }
note(){ echo "  note  $*"; }

echo "Release check for das3py in $TOP"

# The version, in the four places it's written
sPyProj=$(sed -n 's/^version = "\(.*\)"$/\1/p' pyproject.toml)
sMake=$(sed -n 's/^DAS_PY_VER:=\(.*\)$/\1/p' Makefile)
sSetup=$(sed -n 's/^[[:space:]]*version="\(.*\)",$/\1/p' setup.py)
sInit=$(sed -n "s/^__version__ = '\(.*\)'$/\1/p" das3/__init__.py)
VER=$sPyProj
if [ -n "$VER" ] && [ "$sMake" = "$VER" ] && [ "$sSetup" = "$VER" ] && [ "$sInit" = "$VER" ]; then
	okay "version $VER in pyproject.toml, Makefile, setup.py and das3/__init__.py"
else
	fail "versions disagree: pyproject.toml '$sPyProj', Makefile '$sMake', setup.py '$sSetup', das3/__init__.py '$sInit'"
fi

# The newest CHANGELOG heading is this version, with a date
sHead=$(grep -m1 '^## \[' CHANGELOG.md)
sLogVer=$(echo "$sHead" | sed -n 's/^## \[\(.*\)\] - .*$/\1/p')
sLogDate=$(echo "$sHead" | sed -n 's/^## \[.*\] - \([0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\)$/\1/p')
if [ "$sLogVer" != "$VER" ]; then
	fail "CHANGELOG.md's newest heading is for '$sLogVer', not $VER: $sHead"
elif [ -z "$sLogDate" ]; then
	fail "CHANGELOG.md's $VER heading has no YYYY-MM-DD date: $sHead"
elif [ "$sLogDate" != "$(date +%Y-%m-%d)" ]; then
	note "CHANGELOG.md dates $VER $sLogDate, today is $(date +%Y-%m-%d)"
else
	okay "CHANGELOG.md heading: $sHead"
fi

# das2C pinned to a release, and the pin committed
sSub=$(git submodule status deps/das2C 2>/dev/null)
sTag=$(git -C deps/das2C describe --exact-match --tags HEAD 2>/dev/null)
case "$sSub" in
	" "*) ;;
	"+"*) fail "deps/das2C is checked out at a commit other than the one committed" ;;
	*)    fail "deps/das2C isn't checked out (git submodule update --init)" ;;
esac
if [ -n "$sTag" ]; then
	okay "deps/das2C is at das2C tag $sTag"
else
	fail "deps/das2C is not at a das2C tag: $(git -C deps/das2C describe --tags --always 2>/dev/null)"
fi

# Everything committed.  Untracked files count, the wheels could take them.
sDirty=$(git status --porcelain)
if [ -z "$sDirty" ]; then
	okay "nothing uncommitted"
elif [ "$RELEASE_DIRTY" = "yes" ]; then
	note "uncommitted changes, passed because RELEASE_DIRTY=yes:"
	echo "$sDirty" | sed 's/^/          /'
else
	fail "uncommitted changes (RELEASE_DIRTY=yes to look before committing):"
	echo "$sDirty" | sed 's/^/          /'
fi

# Information only: the tag and PyPI
if git rev-parse -q --verify "refs/tags/v$VER" > /dev/null; then
	if [ "$(git rev-parse "v$VER^{commit}")" = "$(git rev-parse HEAD)" ]; then
		note "tag v$VER exists and is HEAD"
	else
		fail "tag v$VER exists but is not HEAD"
	fi
else
	note "tag v$VER not made yet"
fi

lFiles=$(curl -s --max-time 10 "https://pypi.org/pypi/das3py/$VER/json" 2>/dev/null \
         | grep -o '"filename": *"[^"]*"' | sed 's/.*: *"\(.*\)"/\1/')
if [ -n "$lFiles" ]; then
	note "PyPI already has das3py $VER files:"
	echo "$lFiles" | sed 's/^/          /'
else
	note "PyPI has no das3py $VER files (or couldn't be reached)"
fi

if [ $nFail -ne 0 ]; then
	echo "$nFail problem(s).  Then read the 'by hand' part of buildfiles/releasing.md."
	exit 1
fi
echo "No problems found.  Now the 'by hand' part of buildfiles/releasing.md."
