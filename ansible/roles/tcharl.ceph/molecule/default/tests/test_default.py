"""Shared Ceph cluster checks for this Molecule scenario."""

from pathlib import Path
import runpy


checks = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "common" / "cluster_checks.py")
)
test_cluster_health = checks["test_cluster_health"]
test_ceph_daemon_images = checks["test_ceph_daemon_images"]
test_rgw_https = checks["test_rgw_https"]
