"""Molecule assertions for the containerized Ceph cluster."""

import json

import pytest


def _node_name(host):
    return host.check_output("hostname -s")


def _ceph_json(host, *command):
    with host.sudo():
        return json.loads(host.check_output(
            "podman exec ceph-mon-ceph-node-1 ceph "
            + " ".join(["%s"] * len(command))
            + " -f json",
            *command,
        ))


def test_cluster_health(host):
    if _node_name(host) != "ceph-node-1":
        pytest.skip("Cluster status is checked on the first monitor")

    status = _ceph_json(host, "status")
    assert len(status["quorum"]) == 2
    assert status["mgrmap"]["available"]
    osds = _ceph_json(host, "osd", "stat")
    assert osds["num_osds"] == 2
    assert osds["num_up_osds"] == 2
    assert osds["num_in_osds"] == 2
    filesystems = _ceph_json(host, "fs", "dump")["filesystems"]
    assert any(
        daemon["state"] == "up:active"
        for filesystem in filesystems
        for daemon in filesystem["mdsmap"]["info"].values()
    )


def test_ceph_daemon_images(host):
    node = _node_name(host)
    if node not in ("ceph-node-1", "ceph-node-2"):
        pytest.skip("Ceph daemons run on the storage nodes")
    with host.sudo():
        containers = host.check_output(
            "podman ps --format '{{.Names}} {{.Image}}'"
        ).splitlines()
    images = dict(line.split(maxsplit=1) for line in containers)
    expected_names = {f"ceph-mon-{node}"}
    if node == "ceph-node-1":
        expected_names.update({f"ceph-mgr-{node}", f"ceph-mds-{node}"})
    assert expected_names <= images.keys()
    assert any(name.startswith("ceph-osd-") for name in images)
    assert all(
        image == "quay.io/ceph/ceph:v19.2.0"
        for name, image in images.items() if name.startswith("ceph-")
    )


def test_rgw_https(host):
    if _node_name(host) != "ceph-node-2":
        pytest.skip("HTTPS is checked from the remote storage node")
    response = host.check_output(
        "curl --silent --show-error --max-time 30 --cacert /etc/ipa/ca.crt "
        "--output /dev/null --write-out '%{http_code}' "
        "https://ceph-node-1.osgiliath.test:8443/"
    )
    assert response in ("200", "403")
