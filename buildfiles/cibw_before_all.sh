#!/bin/bash
# cibuildwheel before-all for the manylinux images: runs once per container,
# before any python version is built.  Leaves a static expat in /usr/local,
# das2C built in deps/das2C/build. where setup.py looks for it, and in
# $LIC_DIR the license text of the static expat (setup.py takes it from
# DAS_BUNDLED_LICENSES; das2C keeps OpenSSL's beside the library).
#
# das2C does not depend on the python version, so building it here, once,
# serves every wheel built in this container.
#
# Environment:
#
#   EXPAT_URL  where to get the expat tarball, default the upstream release.
#              The department mirror has the same file:
#              https://space.physics.uiowa.edu/spdr/packages/source/expat-2.11.0.tar.gz
#
#   JOBS       parallel make jobs, default half the processors (at least
#              one), so that a local build leaves the machine usable.  A CI
#              runner can set it to $(nproc).
#
#   LIC_DIR    where to put the license texts, default
#              /usr/local/share/das3py-licenses.  pyproject.toml and
#              build_cp27mu.sh give setup.py the same directory.
#
# The sha256 below is checked whichever URL is used.
set -e -x -o pipefail

EXPAT_VER=2.11.0
EXPAT_SHA256=b3e3fcbb629e4d357a9cc0af5b146b85959bcf1cefe87e529d2c0a9234be737f
EXPAT_DIST=expat-$EXPAT_VER
EXPAT_URL=${EXPAT_URL:-https://github.com/libexpat/libexpat/releases/download/R_${EXPAT_VER//./_}/$EXPAT_DIST.tar.gz}

LIC_DIR=${LIC_DIR:-/usr/local/share/das3py-licenses}
JOBS=${JOBS:-$(( $(nproc) / 2 > 0 ? $(nproc) / 2 : 1 ))}

TOP=$(cd "$(dirname "$0")/.." && pwd)

if [ ! -f "$TOP/deps/das2C/Makefile" ]; then
	echo "deps/das2C is empty, the checkout needs submodules" >&2
	exit 3
fi

cat /etc/redhat-release
gcc --version | head -1

# No expat-devel, on purpose.  Without it the only expat.h is the one in
# /usr/local/include and the only libexpat to link is the static one, so a
# build that strays to the system expat fails instead of quietly linking
# the shared library auditwheel won't bundle.
#
# No fftw-devel either: das2C is built with DFT=no below, so nothing under
# the GPL goes into the wheels.
#
# No openssl-devel for the same reason as expat: das2C builds OpenSSL from
# source (OPENSSL=source) and links it statically, and with no system
# headers present a compile that reaches for the system's OpenSSL fails.
# The Perl modules are for OpenSSL's Configure; the image's perl lacks
# them.  zlib is on the manylinux list of libraries every system has, so
# it is linked as a shared library and stays out of the wheel.
dnf install -y zlib-devel perl-IPC-Cmd perl-Time-Piece
mkdir -p "$LIC_DIR"

# Expat: static only, -fPIC because it ends up inside the extension module.
# xmlwf, docs, examples and tests are not needed and xmlwf's docs want
# docbook.
WORK=$(mktemp -d)
curl -f -L "$EXPAT_URL" > "$WORK/$EXPAT_DIST.tar.gz"
echo "$EXPAT_SHA256  $WORK/$EXPAT_DIST.tar.gz" | sha256sum -c -
tar -xzf "$WORK/$EXPAT_DIST.tar.gz" -C "$WORK"
(
	cd "$WORK/$EXPAT_DIST"
	./configure --prefix=/usr/local --enable-static --disable-shared \
		--with-pic --without-xmlwf --without-docbook --without-examples \
		--without-tests
	make -j"$JOBS"
	make install
)
# Linked statically into _das3, so its license goes in the wheel too
cp "$WORK/$EXPAT_DIST/COPYING" "$LIC_DIR/expat.txt"
rm -rf "$WORK"

# das2C, without its FFTW code (DFT=no) and with a static OpenSSL built from
# source in deps/das2C/deps./openssl; setup.py is given DAS_DFT=no and
# DAS_OPENSSL_DIR to match.
#
# distclean first: a local cibuildwheel run copies the working tree into
# the container, and objects or a CDF build left there by a host build are
# linked against the host's C library.  The CDF and OpenSSL sources are
# fetched again as a result.
#
# das2C's own programs say -lexpat; LIBRARY_PATH lets gcc find the static
# one in /usr/local/lib.  Not LDFLAGS=... on the make command line: command
# line variables are passed down to sub-makes and override what CDF's
# makefile sets, which loses the flags that make libcdf.so a shared library.
unset N_ARCH
export LIBRARY_PATH=/usr/local/lib
make -C "$TOP/deps/das2C" distclean
make -C "$TOP/deps/das2C" -j"$JOBS" SPICE=no CDF=yes DFT=no OPENSSL=source

# setuptools' build cache, for the same reason as the distclean
rm -rf "$TOP/build"
