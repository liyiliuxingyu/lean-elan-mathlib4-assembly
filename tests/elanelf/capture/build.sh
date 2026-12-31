set -eu
cd /source
export HOME=/root PATH=/usr/bin:/bin:/usr/sbin:/sbin TERM=dumb LANG=C LC_ALL=C TZ=UTC
export CARGO_HOME=/store CARGO_NET_OFFLINE=true CARGO_TARGET_DIR=/target CARGO_INCREMENTAL=0
export OPENSSL_NO_VENDOR=1 ZSTD_SYS_USE_PKG_CONFIG=1 SOURCE_DATE_EPOCH=1767000000
export CARGO_PROFILE_RELEASE_LTO=false CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_OPT_LEVEL=2
export RUSTFLAGS="-Clinker=/tools/gcc -Clinker-flavor=gcc -Ctarget-feature=-crt-static -Clink-arg=-Wl,--build-id=none -Cstrip=none -Cembed-bitcode=no"
echo IN-CHROOT
export ELAN_HOME=/tmp/elan
export CARGO_BUILD_JOBS=4 RUST_BACKTRACE=0
export RUSTFLAGS="$RUSTFLAGS -Clink-arg=-fno-use-linker-plugin"
rustc -vV > /out/rust.txt
cargo -V >> /out/rust.txt
cc --version >> /out/rust.txt
ld --version >> /out/rust.txt
cat /out/rust.txt
sha256sum Cargo.toml Cargo.lock >/out/sources.txt
cargo metadata --format-version 1 --locked --offline >/out/Metadata.json
echo BUILD-START
cat /proc/uptime
cargo build --release --bin elan-init --locked --offline
cat /proc/uptime
sha256sum -c /out/sources.txt
mkdir /out/bin
cp /target/release/elan-init /out/bin/elan
test -s /out/capture/Trace
test -s /out/capture/Map
sha256sum /out/bin/elan
readelf -lW -dW /out/bin/elan > /out/ELF.txt
/lib/ld-musl-x86_64.so.1 --list /out/bin/elan >/out/Loaded.txt
cat /out/Loaded.txt
/out/bin/elan --version | tee /out/Version.txt
grep -q 'elan 4\.2\.4' /out/Version.txt
/out/bin/elan dump-state --no-net >/out/State.json
/out/bin/elan toolchain list >/out/Tools.txt
cat /out/Tools.txt
du -sh /target /out/capture
echo ELAN-4.2.4-OFFLINE-PASS
cd /
tar cf /captured.tar out
