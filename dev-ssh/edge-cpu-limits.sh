# shellcheck shell=sh
# Cap OpenMP/MKL/OpenBLAS thread pools to the container's cgroup CPU quota.
#
# Containers see the host's CPU count via nproc (e.g. 32-128 cores), while the
# edge-agent applies a much smaller --cpus limit. OpenMP defaults to nproc
# threads, which causes thread storms / EAGAIN under a small CPU quota.
# Original implementation for medjed `container_dev`; never overrides values
# the user has already set.
# Installed at /etc/profile.d/zz-edge-cpu-limits.sh.

_edge_quota_cores() {
    _f="${EDGE_CGROUP_CPU_MAX_FILE:-/sys/fs/cgroup/cpu.max}"
    [ -r "$_f" ] || return 1
    _line=$(cat "$_f" 2>/dev/null || true)
    _quota=${_line%% *}
    _period=${_line#* }
    case "$_quota" in
        ''|max|*[!0-9]*) return 1 ;;
    esac
    case "$_period" in
        ''|*[!0-9]*|0) return 1 ;;
    esac
    awk -v q="$_quota" -v p="$_period" 'BEGIN {
        c = int(q / p);
        if (c * p < q) c += 1;
        if (c < 1) c = 1;
        print c;
    }'
}

_cores=$(_edge_quota_cores 2>/dev/null || true)
if [ -n "$_cores" ]; then
    _visible=$(nproc 2>/dev/null || echo "$_cores")
    case "$_visible" in ''|*[!0-9]*) _visible=$_cores ;; esac
    if [ "$_cores" -gt "$_visible" ]; then
        _cores=$_visible
    fi
    if [ -z "${OMP_NUM_THREADS:-}" ]; then
        OMP_NUM_THREADS=$_cores
        export OMP_NUM_THREADS
    fi
    if [ -z "${MKL_NUM_THREADS:-}" ]; then
        MKL_NUM_THREADS=$_cores
        export MKL_NUM_THREADS
    fi
    if [ -z "${OPENBLAS_NUM_THREADS:-}" ]; then
        OPENBLAS_NUM_THREADS=$_cores
        export OPENBLAS_NUM_THREADS
    fi
    if [ -z "${NUMEXPR_NUM_THREADS:-}" ]; then
        NUMEXPR_NUM_THREADS=$_cores
        export NUMEXPR_NUM_THREADS
    fi
fi
unset _cores _visible _f _line _quota _period
