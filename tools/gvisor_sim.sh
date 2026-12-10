#!/bin/sh
# Run a command inside gVisor on the grader's Python image, with this repository mounted at /repo,
# so CPU time and page faults are paid the way the grader's sandbox pays them.
#
#   colima ssh -- sh tools/gvisor_sim.sh python3 tools/simscore.py --kit .work/kit DIR [DIR ...]
#
# Run from the repository root on a Linux host (or VM) that has:
#   - runsc on PATH (gVisor); the grader runs the KVM platform, this uses systrap unless
#     GVISOR_PLATFORM says otherwise (KVM needs /dev/kvm)
#   - the grader image's root filesystem unpacked at $GVISOR_ROOTFS (default /opt/gvisor-sim/rootfs),
#     e.g. docker export of python:3.13-slim@sha256:d98cc29d3266e535dd9da1099688d9cb3ca4753813571e071763d17725460962
#   - sudo (runsc needs root to set up the sandbox)
# No network inside; the root filesystem is overlaid in memory, so the sandbox changes nothing there.
set -eu
ROOTFS=${GVISOR_ROOTFS:-/opt/gvisor-sim/rootfs}
PLATFORM=${GVISOR_PLATFORM:-systrap}
REPO=$(pwd)
BUNDLE=$(mktemp -d /tmp/gvisor-sim.XXXXXX)
ID=sim-$$
python3 - "$BUNDLE" "$ROOTFS" "$REPO" "$@" <<'EOF'
import json, sys
bundle, rootfs, repo, args = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
config = {
    "ociVersion": "1.0.0",
    "process": {
        "terminal": False,
        "user": {"uid": 0, "gid": 0},
        "args": args,
        "env": ["PATH=/usr/local/bin:/usr/bin:/bin", "PYTHONHASHSEED=0", "LANG=C.UTF-8"],
        "cwd": "/repo",
    },
    "root": {"path": rootfs, "readonly": False},
    "hostname": "sim",
    "mounts": [
        {"destination": "/proc", "type": "proc", "source": "proc"},
        {"destination": "/dev", "type": "tmpfs", "source": "tmpfs"},
        {"destination": "/tmp", "type": "tmpfs", "source": "tmpfs"},
        {"destination": "/repo", "type": "bind", "source": repo, "options": ["rbind", "rw"]},
    ],
    "linux": {"namespaces": [{"type": t} for t in ("pid", "network", "ipc", "uts", "mount")]},
}
json.dump(config, open(bundle + "/config.json", "w"))
EOF
sudo runsc --platform="$PLATFORM" --network=none run --bundle "$BUNDLE" "$ID"
STATUS=$?
sudo runsc delete --force "$ID" >/dev/null 2>&1 || true
rm -rf "$BUNDLE"
exit $STATUS
