"""Cockpit behind the reverse proxy."""
import pytest


def _groups(host):
    return host.ansible.get_variables()["group_names"]


def _only(host, group):
    if group not in _groups(host):
        pytest.skip("not a %s node" % group)


def test_cockpit_socket_listening(host):
    _only(host, "cockpit")
    assert host.socket("tcp://0.0.0.0:9090").is_listening


def test_cockpit_direct_http_response(host):
    _only(host, "cockpit")
    cmd = host.run("curl -ks -o /dev/null -w '%{http_code}' https://localhost:9090/")
    assert cmd.stdout == "200"


def test_nginx_proxy_running(host):
    _only(host, "reverse_proxy")
    with host.sudo():
        assert host.run("docker ps --format '{{.Names}}' | grep -c '^nginx-proxy$'").stdout.strip() == "1"


def test_proxy_forwards_to_cockpit(host):
    _only(host, "reverse_proxy")
    cmd = host.run(
        "for i in $(seq 1 20); do "
        "c=$(curl -s -L -o /tmp/body -w '%{http_code}' "
        "-H 'Host: cockpit.osgiliath.test' http://127.0.0.1/); "
        "[ \"$c\" = 200 ] && break; sleep 3; done; echo $c; grep -ci cockpit /tmp/body")
    code, matches = cmd.stdout.split()[-2:]
    assert code == "200"
    assert int(matches) > 0


def test_proxy_unknown_host_is_not_cockpit(host):
    _only(host, "reverse_proxy")
    cmd = host.run("curl -s -o /tmp/other -w '%{http_code}' -H 'Host: unknown.osgiliath.test' http://127.0.0.1/; echo; grep -ci cockpit /tmp/other")
    assert cmd.stdout.split()[-1] == "0"
