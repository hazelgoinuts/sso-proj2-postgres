#!/usr/bin/env bash
# Build one PostgreSQL variant from the pinned source tarball.
# Usage: [PROF=<profile>] scripts/build.sh <variant>
#   pgo/ltopgo read build/profiles/<profile>.profdata (default profile: mix) and
#   install to build/inst/<variant>-<profile>.
#   o2        plain -O2 (baseline)
#   lto       -O2 + ThinLTO
#   pgogen    -O2 + clang instrumentation (writes .profraw at process exit)
#   pgo       -O2 + profile from build/profiles/pg.profdata
#   ltopgo    -O2 + ThinLTO + profile
# All variants use the same compiler (Apple clang from Xcode) and configure options.
set -euo pipefail
export LC_ALL=C LANG=C
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
V="${1:?variant}"
PGVER=18.7
SRC="$ROOT/build/src/postgresql-$PGVER"
PROF="${PROF:-mix}"
PROFDATA="$ROOT/build/profiles/$PROF.profdata"
CC=/usr/bin/clang   # xcrun shim: Xcode's Apple clang with the macOS SDK

case "$V" in
  o2)     CF="-O2";                                  LF="" ;;
  lto)    CF="-O2 -flto=thin";                       LF="-flto=thin" ;;
  pgogen) CF="-O2 -fprofile-instr-generate";         LF="-fprofile-instr-generate" ;;
  pgo)    CF="-O2 -fprofile-instr-use=$PROFDATA -Wno-profile-instr-out-of-date -Wno-profile-instr-unprofiled"; LF="" ;;
  ltopgo) CF="-O2 -flto=thin -fprofile-instr-use=$PROFDATA -Wno-profile-instr-out-of-date -Wno-profile-instr-unprofiled"; LF="-flto=thin" ;;
  *) echo "unknown variant $V" >&2; exit 2 ;;
esac
case "$V" in pgo|ltopgo) test -f "$PROFDATA" || { echo "missing $PROFDATA; run scripts/train_pgo.sh" >&2; exit 1; } ;; esac

if [ ! -d "$SRC" ]; then
  mkdir -p "$ROOT/build/src"
  echo "441dfae4280cae3e0425e5f876f80559fb0731c140f1aae22b3e5a54d0411bfd  $ROOT/third_party/postgresql-$PGVER.tar.bz2" | shasum -a 256 -c -
  tar -xjf "$ROOT/third_party/postgresql-$PGVER.tar.bz2" -C "$ROOT/build/src"
fi

NAME="$V"; case "$V" in pgo|ltopgo) NAME="$V-$PROF" ;; esac
OBJ="$ROOT/build/obj/$NAME"; INST="$ROOT/build/inst/$NAME"
rm -rf "$OBJ" "$INST"; mkdir -p "$OBJ"
cd "$OBJ"
"$SRC/configure" --prefix="$INST" --without-icu --without-readline \
  CC="$CC" CFLAGS="$CF" LDFLAGS="$LF" > configure.log 2>&1
# libpq refuses to link anything that references exit(); the clang profile
# runtime does. PostgreSQL skips that check for its own instrumented
# (coverage) builds via enable_coverage=yes, which changes no compiler flags.
MK=""; [ "$V" = pgogen ] && MK="enable_coverage=yes"
make -j"$(sysctl -n hw.ncpu)" -s $MK > make.log 2>&1
make -C contrib/pg_stat_statements -s $MK >> make.log 2>&1 || true
make -s $MK install > install.log 2>&1
make -C contrib/pg_stat_statements -s $MK install >> install.log 2>&1 || true
# record exactly how this variant was built
{ echo "variant=$NAME"; echo "profile=$PROF"; echo "cc=$CC"; "$CC" --version | head -1; echo "CFLAGS=$CF"; echo "LDFLAGS=$LF";
  "$INST/bin/pg_config" --configure; } > "$INST/BUILDINFO"
# drop the object tree to save disk; keep logs
mkdir -p "$ROOT/build/logs/$NAME"; cp configure.log make.log install.log "$ROOT/build/logs/$NAME/"
cd "$ROOT"; rm -rf "$OBJ"
du -sh "$INST"
