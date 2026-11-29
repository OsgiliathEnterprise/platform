"""Role testing files using testinfra."""


def test_role_applied(host):
    """Placeholder: replace with real assertions for the role under test."""
    assert host.file("/etc/os-release").exists
