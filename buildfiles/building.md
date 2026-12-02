# Building das3py

How to build das3py from source, and how the PyPI packages are built.
Installing with pip needs none of this.
The release checklist is `releasing.md`, beside this file.

## Linux

Compilation and installation of das3py is regularly tested on Linux under
both Python 2 (still) and Python 3. The following packages are required
to build das3py and all dependencies:

1. Get system software packages.
   
   Red Hat Enterprise Linux or compatible (Rocky, Alma)
   ```bash
   dnf install git gcc make curl expat-devel fftw-devel openssl-devel python3-devel
   ```
   Debian or compatible (Ubuntu)
   ```bash
   apt install gcc git make curl libexpat-dev libfftw3-dev libssl-dev python3-dev python3-venv
   ```

2. Get the source, along with the pegged das2C version.
   ```bash
   git clone --recursive https://github.com/das-developers/das3py.git
   ```
   das2C is a git submodule in `deps/das2C`, pegged to the das2C release
   this das3py was written and tested against.  If you cloned without
   `--recursive` that directory is empty, so fill it with
   `git submodule update --init`.

3. Build and test sources against a *specific* version of python. The
   makefile will automatically find python if `PY_BIN` is not defined,
   but providing an explicit path avoids confusion down the road.  For
   old Python2 builds, PY_BIN is required, as Python3 will be built by
   default.

   ```bash
   cd das3py
   make PY_BIN=/path/to/python           # See PY_BIN note above
   make PY_BIN=/path/to/python test      # optional, but recommended
   make PY_BIN=/path/to/python examples  # optional, needs network access
   ```

   The first `make` also builds the bundled das2C, which downloads the
   sources of NASA's CDF library.  To use a CDF you already have, set
   `CDF_INC` and `CDF_LIB` as das2C's build notes describe.

   To build against some other das2C, a development checkout for example,
   build that one yourself and reference it.  das3py does not alter an
   external das2C build, it just uses it.
   ```bash
   make DAS2C=/path/to/das2C PY_BIN=/path/to/python
   ```

4. Install into your desired python environment.
   ```bash
   /path/to/python -m pip install ./dist/das3py-*.whl

   # or
   
   make PY_BIN=/path/to/python install
   ```

The Linux PyPI packages are built in a manylinux container with
`make pypi`.  The Makefile explains what that needs.

## macOS

To build and install from source on a Mac, you need Xcode's command line
tools (`xcode-select --install`) and network access.  das2C is built
first, with OpenSSL compiled from source so that it can be linked in
statically, and NASA's CDF library; both are downloaded.  Expat and zlib
come from macOS.
```bash
git clone --recursive https://github.com/das-developers/das3py.git
cd das3py
MACOSX_DEPLOYMENT_TARGET=11.0 make -C deps/das2C SPICE=no CDF=yes DFT=no OPENSSL=source
ARCHFLAGS="-arch $(uname -m)" MACOSX_DEPLOYMENT_TARGET=11.0 /path/to/python -m pip install .
```
`ARCHFLAGS` matters with a python.org Python, which is built for both
Apple Silicon and Intel: without it the extension is compiled for both,
and das2C is only built for this Mac's processor.  This has been tried on
Apple Silicon only.

The macOS PyPI packages are built on an Apple Silicon Mac with
`cibuildwheel --platform macos`, using the `[tool.cibuildwheel.macos]`
settings in `pyproject.toml`.  It needs the python.org Python of each
version it builds for.

## Windows

The Windows PyPI packages are built with `buildfiles\win_wheels.bat`.  It
uses Visual Studio, vcpkg and das2C's nmake makefile, and the comments at
the top of the file list what it needs.  For installing Visual Studio's
C tools and vcpkg, see das2C's
[build_for_windows.md](https://github.com/das-developers/das2C/blob/master/notes/build_for_windows.md).

## Python 2.7

The Linux PyPI package for Python 2.7 is for UCS-4 builds of Python
(wheel tag `cp27mu`), as Linux distributions ship.  A Python 2.7 built
from source is UCS-2 unless configured with `--enable-unicode=ucs4`, and
pip won't install the package into it.  Either build that Python with the
option, or build das3py against it as under *Linux*.

For old programs that can't be ported, a Python 2.7 can be built from
source.  Don't install it under `/usr`, which belongs to the system
Python, or `/usr/local`, where Homebrew and locally built software go.
```bash
PY_PRE=/opt/python2.7      # choose your own
curl -O https://www.python.org/ftp/python/2.7.18/Python-2.7.18.tgz
tar -xzf Python-2.7.18.tgz
cd Python-2.7.18
./configure --prefix=$PY_PRE --enable-shared --enable-ipv6 --enable-unicode=ucs4 \
   --with-ensurepip=install LDFLAGS="-Wl,-rpath,$PY_PRE/lib"
make
make test                  # optional, takes a while
make install
$PY_PRE/bin/python -m pip install "numpy<1.17"
```
numpy 1.16 is the last series for Python 2.7.  Python 2.7.18 predates
Apple Silicon; on a Mac these steps are for Intel only.
