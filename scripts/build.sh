#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
source upstream.env
mkdir -p logs artifacts
run() {
    local name=$1; shift
    echo "Starting $name"
    if ! "$@" > "$ROOT/logs/$name.log" 2>&1; then
        grep -n -i -E -m 35 'error:|error |exception|failed|failure|caused by|not found|could not|^e:' "$ROOT/logs/$name.log" >&2 || true
        echo "Full output: logs/$name.log" >&2
        return 1
    fi
    echo "Completed $name"
}
case "${1:-}" in
  prepare)
    [[ "${GITHUB_ACTIONS:-}" == true ]] || { echo 'Runner cleanup is CI-only' >&2; exit 2; }
    # Only disposable runner tools unrelated to this build; bootstrap installs its own Android SDK.
    run disk-cleanup sudo rm -rf /usr/share/dotnet /opt/ghc /usr/local/.ghcup /usr/local/lib/android /usr/share/swift /opt/hostedtoolcache/CodeQL
    df -h .
    run checkout git clone --depth 1 --single-branch --branch "$UPSTREAM_REF" "$UPSTREAM_REPOSITORY" source
    [[ "$(git -C source rev-parse HEAD)" == "$UPSTREAM_REVISION" ]]
    run source-patch "$ROOT/scripts/apply-patches.sh" "$ROOT/source"
    run policy-tests python3 "$ROOT/tests/check_source.py" "$ROOT/source"
    ;;
  bootstrap)
    cd source
    run bootstrap ./mach --no-interactive bootstrap --application-choice=mobile_android_artifact_mode --no-system-changes
    cat > mozconfig <<'CONFIG'
ac_add_options --enable-project=mobile/android
ac_add_options --enable-artifact-builds
ac_add_options --target=aarch64
ac_add_options --with-android-sdk="$HOME/.mozbuild/android-sdk-linux"
ac_add_options --disable-tests
mk_add_options MOZ_OBJDIR=@TOPSRCDIR@/obj-claude
mk_add_options MOZ_MAKE_FLAGS=-j4
CONFIG
    # Use the JDK and SDK selected by this Firefox revision, not the host defaults.
    JDK_BIN=$(find "$HOME/.mozbuild/jdk" -type f -path '*/bin/javac' -print -quit)
    [[ -n "$JDK_BIN" ]]
    echo "JAVA_HOME=${JDK_BIN%/bin/javac}" >> "$GITHUB_ENV"
    echo "ANDROID_HOME=$HOME/.mozbuild/android-sdk-linux" >> "$GITHUB_ENV"
    echo "${JDK_BIN%/javac}" >> "$GITHUB_PATH"
    ;;
  compile)
    cd source
    export MOZ_ARTIFACT_REVISION="$UPSTREAM_REVISION"
    export MOZ_SOURCE_GIT_REPO="$UPSTREAM_REPOSITORY"
    # Only the native engine is reused. Gecko Java and JS source modifications are built locally.
    run gecko-artifact ./mach build
    run fenix ./mach gradle fenix:assembleDebug --no-daemon --max-workers=3 \
      '-Dorg.gradle.jvmargs=-Xmx6g -Xms512m -XX:MaxMetaspaceSize=2g -XX:ReservedCodeCacheSize=256m' \
      -Dorg.gradle.parallel=false
    ;;
  package)
    python3 "$ROOT/scripts/package.py"
    ;;
  *) echo 'Usage: build.sh prepare|bootstrap|compile|package' >&2; exit 2 ;;
esac
