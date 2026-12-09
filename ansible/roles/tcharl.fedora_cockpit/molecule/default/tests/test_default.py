"""Cockpit behind the reverse proxy, with an IdM-issued certificate."""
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
    cmd = host.run(
        "curl -ks -o /dev/null -w '%{http_code}' https://localhost:9090/"
    )
    assert cmd.stdout == "200"


def test_cockpit_cert_issued_by_idm_ca_with_both_sans(host):
    _only(host, "cockpit")
    # The served certificate (what a client sees on 9090) must be issued by
    # the realm CA and carry both endpoint names.
    cmd = host.run(
        "openssl s_client -connect localhost:9090 </dev/null 2>/dev/null"
        " | openssl x509 -noout -issuer -ext subjectAltName"
    )
    assert "OSGILIATH.TEST" in cmd.stdout
    assert "DNS:fedora-cockpit.osgiliath.test" in cmd.stdout
    assert "DNS:cockpit.osgiliath.test" in cmd.stdout


def test_cockpit_served_chain_verifies_against_realm_root(host):
    _only(host, "cockpit")
    # The served leaf + intermediate must chain to the realm root PEM that
    # ipa-client installed at enrollment (the same file the proxy trusts).
    # -showcerts: OpenSSL 3.x s_client prints only the leaf PEM without it;
    # the TLS handshake itself carries the full chain. openssl verify reads
    # only the first cert of each file as a target, so verify the leaf with
    # the rest of the served chain passed as untrusted intermediates.
    cmd = host.run(
        "openssl s_client -connect localhost:9090 -showcerts </dev/null"
        " 2>/dev/null | awk '/BEGIN CERTIFICATE/,/END CERTIFICATE/'"
        " > /tmp/served-chain.pem;"
        " awk '/BEGIN CERTIFICATE/{f=1} f{print}"
        " /END CERTIFICATE/{exit}' /tmp/served-chain.pem"
        " > /tmp/served-leaf.pem;"
        " openssl verify -CAfile /etc/ipa/ca.crt"
        " -untrusted /tmp/served-chain.pem /tmp/served-leaf.pem 2>&1"
    )
    assert "OK" in cmd.stdout


def test_cockpit_combined_cert_layout(host):
    _only(host, "cockpit")
    cert = host.file("/etc/cockpit/ws-certs.d/50-ansible-idm.cert")
    assert cert.exists
    assert cert.user == "root"
    assert oct(cert.mode & 0o777) == "0o600"
    # Leaf + CA chain (2 certificates) and the private key, in that order.
    with host.sudo():
        content = cert.content.decode()
    assert content.count("BEGIN CERTIFICATE") == 2
    # One private key: its BEGIN and END lines each carry the type name.
    assert content.count("PRIVATE KEY-----") == 2
    first_cert_end = content.index("END CERTIFICATE")
    key_start = content.index("PRIVATE KEY")
    assert first_cert_end < key_start


def test_cockpit_service_keytab_installed(host):
    _only(host, "cockpit")
    kt = host.file("/etc/cockpit/https.keytab")
    assert kt.exists
    assert kt.user == "root"
    assert oct(kt.mode & 0o777) == "0o600"
    with host.sudo():
        stdout = host.run(
            "klist -kt /etc/cockpit/https.keytab"
        ).stdout
    assert "HTTPS/fedora-cockpit.osgiliath.test@OSGILIATH.TEST" in stdout


def test_cockpit_renewal_timer_active(host):
    _only(host, "cockpit")
    with host.sudo():
        state = host.run(
            "systemctl is-active cockpit-cert-renew.timer"
        ).stdout.strip()
    assert state == "active"


def test_cockpit_renewal_script_noop_when_healthy(host):
    _only(host, "cockpit")
    # A manual run against the freshly issued (healthy) certificate must
    # exit 0 without requesting anything.
    with host.sudo():
        cmd = host.run(
            "rm -f /var/log/cockpit-cert-renew.log;"
            " /usr/local/sbin/cockpit-cert-renew.sh; echo rc=$?"
        )
    assert "rc=0" in cmd.stdout
    log = host.file("/var/log/cockpit-cert-renew.log")
    assert "not eligible" in log.content.decode()


def test_cockpit_renewal_gate_threshold(host):
    _only(host, "cockpit")
    # The gate primitive (same command and threshold arithmetic as the
    # renewal script) must accept a healthy certificate and reject one
    # inside the 14d renewal horizon.
    with host.sudo():
        healthy = host.run(
            "openssl x509"
            " -in /etc/cockpit/ws-certs.d/50-ansible-idm.leaf"
            " -noout -checkend $((14*86400)); echo $?"
        )
        # OpenSSL 3.x prints a human-readable line ("Certificate will [not]
        # expire") before the echoed exit code, so compare the last line.
        assert healthy.stdout.strip().splitlines()[-1] == "0"
        short = host.run(
            "openssl req -x509 -newkey rsa:2048 -nodes"
            " -keyout /tmp/cockpit-gate-test.key"
            " -out /tmp/cockpit-gate-test.crt"
            " -days 1 -subj '/CN=gate-test' 2>/dev/null;"
            " openssl x509 -in /tmp/cockpit-gate-test.crt"
            " -noout -checkend $((14*86400)); echo $?"
        )
        assert short.stdout.strip().splitlines()[-1] == "1"


def test_nginx_proxy_running(host):
    _only(host, "reverse_proxy")
    with host.sudo():
        count = host.run(
            "docker ps --format '{{.Names}}'"
            " | grep -c '^nginx-proxy$'"
        ).stdout.strip()
    assert count == "1"


def test_proxy_forwards_to_cockpit(host):
    _only(host, "reverse_proxy")
    # 200 through the verifying vhost proves nginx's upstream TLS
    # verification accepted the IPA-issued certificate (Change A exercised
    # end-to-end).
    cmd = host.run(
        "for i in $(seq 1 20); do "
        "c=$(curl -s -L -o /tmp/body -w '%{http_code}' "
        "-H 'Host: cockpit.osgiliath.test' http://127.0.0.1/); "
        "[ \"$c\" = 200 ] && break; sleep 3; done; echo $c;"
        " grep -ci cockpit /tmp/body"
    )
    code, matches = cmd.stdout.split()[-2:]
    assert code == "200"
    assert int(matches) > 0


def test_proxy_unknown_host_is_not_cockpit(host):
    _only(host, "reverse_proxy")
    cmd = host.run(
        "curl -s -o /tmp/other -w '%{http_code}'"
        " -H 'Host: unknown.osgiliath.test' http://127.0.0.1/;"
        " echo; grep -ci cockpit /tmp/other"
    )
    assert cmd.stdout.split()[-1] == "0"
