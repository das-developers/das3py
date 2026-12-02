# Releasing das3py

What to do and check for each release.  Copy the list into the release's
notes and tick it off; don't work from memory.  `make release_check` does
the parts a script can do, the rest is under *By hand*.

A release can go out one platform at a time, all from the same tag.
The documents describe the whole release, though, so they are done once,
before the tag.


## 1. das2C first

- [ ] das2C changes released and tagged in das2C (its own
      `notes/releasing.md`), CHANGELOG heading dated.
- [ ] `deps/das2C` checked out at that tag and staged.

## 2. The documents, by hand

Read each one against what this release builds and ships.

- [ ] **README.md**: the platform list under *Installing from PyPI* names
      every platform and Python range this release has wheels for, and
      nothing in it says a released platform is untested or missing.
- [ ] **buildfiles/building.md**: matches how the wheels are made now.
- [ ] **CHANGELOG.md**: a section for the version, dated, and the
      previous release's heading dated too.  Entries describe the code as
      it now is.
- [ ] **THIRD-PARTY.txt**: a section for each platform, naming every
      library compiled into its wheels; the license texts it names are in
      the wheels.
- [ ] **pyproject.toml**: the cibuildwheel `build` list and the comments
      above it match the platforms and Pythons in the README.
- [ ] Version in the four places: `pyproject.toml`, `Makefile`
      (`DAS_PY_VER`), `setup.py`, `das3/__init__.py`.

Then:

- [ ] `RELEASE_DIRTY=yes make release_check` passes.
- [ ] Release commit, message `release vX.Y.Z: ...`.
- [ ] `make release_check` passes on the committed tree.

## 3. Wheels, per platform

From the release commit, `build/` removed first (setuptools doesn't
notice a changed header and would reuse old objects).

- Linux: `make pypi` (manylinux container, see the Makefile).
- Windows: `buildfiles\win_wheels.bat`.
- macOS: `cibuildwheel --platform macos`, a python.org Python
  installed for each version built.

For each platform's wheels:

- [ ] Every wheel's test step passed (`test/wheel_tests.sh`).
- [ ] No sources in any wheel: `unzip -Z1 X.whl` shows only `das3/`, the
      `_das3` module and `dist-info/`.
- [ ] Linked libraries are the expected system ones (`auditwheel show`,
      `otool -L` with `minos`, or `dumpbin /dependents`).
- [ ] The license texts THIRD-PARTY.txt names are in `dist-info/licenses`.
- [ ] `twine check` passes.

## 4. Look at the output

- [ ] The README *First program* runs.
- [ ] `make examples` (or its steps by hand against an installed wheel)
      passes with the oldest and newest Python built, and every PNG has
      been looked at.

## 5. Tag, push, upload

- [ ] `git tag -a vX.Y.Z -m "das3py X.Y.Z: ..."` on the release commit,
      then `git push origin vX.Y.Z`.
- [ ] `twine upload` the wheels.  An uploaded file can't be replaced and
      PyPI's project page keeps the README of the first file uploaded for
      a version.
- [ ] PyPI lists every file, and each sha256 matches the local wheel.
- [ ] `pip install das3py==X.Y.Z` in a fresh venv, then import it and
      read a catalog node.
