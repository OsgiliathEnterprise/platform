#!/usr/bin/env python3
"""Instantiate an Ansible role from a template variant (vm or podman).

Usage:
    uv run --with jinja2 create_role.py --template vm --name my_role [options]
    uv run --with jinja2 create_role.py --template podman --name my_role [options]

See README.md for the full variable reference. All inputs are validated before
any file is written; an existing target directory is refused without --force.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

try:
    import jinja2
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "jinja2 is required - run via: uv run --with jinja2 create_role.py ...\n"
    )
    sys.exit(2)

TEMPLATES_DIR = Path(__file__).resolve().parent
ROLES_DIR = TEMPLATES_DIR.parent / "roles"

AUTHOR_RE = re.compile(r"^(?P<name>.+?)\s*<(?P<email>[^>]+)>$")
ROLE_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
ROLE_SLUG_RE = re.compile(r"^[a-z][a-z0-9]*$")
PLATFORM_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.-]*$")

NOOP_PREPARE_PLAY = """\
---
# Prepare phase for {fqdn}: pre-converge host preparation (runs before converge).
# Add tasks here; molecule skips the prepare phase when this file is absent.
- name: Prepare
  hosts: all
  tasks: []
"""

COMMON_DEFAULTS = {
    "namespace": "tcharl",
    "description": "TODO: describe the role",
    "author": "Charlie Mordant <cmordant1@gmail.com>",
    "version": "0.1.0",
    "repository_org": "OsgiliathEnterprise",
}

VM_DEFAULTS = {
    "default_box": "fedora-cloud-44-virtualbox",
    "default_box_url": (
        "https://download.fedoraproject.org/pub/fedora/linux/releases/44/"
        "Cloud/x86_64/images/Fedora-Cloud-Base-Vagrant-VirtualBox-44-1.7."
        "x86_64.vagrant.virtualbox.box"
    ),
    "kvm_box": "fedora-cloud-44-libvirt",
    "kvm_box_url": (
        "https://download.fedoraproject.org/pub/fedora/linux/releases/44/"
        "Cloud/x86_64/images/Fedora-Cloud-Base-Vagrant-libvirt-44-1.7."
        "x86_64.vagrant.libvirt.box"
    ),
    "parallels_box": "bento/fedora-43",
    "cpus": 2,
    "memory": 2048,
}

PODMAN_DEFAULTS = {
    "image": "fedora:44",
    "command": "/sbin/init",
    "network": "",
    "volumes": ["/lib/modules:/lib/modules:ro"],
}


def fail(message: str) -> None:
    sys.stderr.write(f"error: {message}\n")
    sys.exit(2)


def split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Instantiate an Ansible role from a template variant.",
    )
    parser.add_argument("--template", required=True, choices=["vm", "podman"])
    parser.add_argument("--name", help="Role name (required), e.g. nfs_server")
    parser.add_argument("--namespace", default=COMMON_DEFAULTS["namespace"])
    parser.add_argument(
        "--description", default=COMMON_DEFAULTS["description"]
    )
    parser.add_argument(
        "--author",
        default=COMMON_DEFAULTS["author"],
        help='Author as "Name <email>"',
    )
    parser.add_argument("--version", default=COMMON_DEFAULTS["version"])
    parser.add_argument(
        "--repository-org", default=COMMON_DEFAULTS["repository_org"]
    )
    parser.add_argument(
        "--tags",
        default="linux",
        help="Comma-separated galaxy tags (default: linux)",
    )
    # vm-specific
    parser.add_argument(
        "--role-slug",
        default=None,
        help="Short lowercase DNS slug for MOLECULE_DOMAIN "
             "(default: derived from --name)",
    )
    parser.add_argument("--platform-name", default=None,
                        help="Default: <name>.${MOLECULE_DOMAIN:-<slug>.test}")
    parser.add_argument("--groups", default="",
                        help="Comma-separated ansible groups for the platform")
    parser.add_argument("--cpus", type=int, default=VM_DEFAULTS["cpus"])
    parser.add_argument("--memory", type=int, default=VM_DEFAULTS["memory"])
    parser.add_argument("--default-box", default=VM_DEFAULTS["default_box"])
    parser.add_argument(
        "--default-box-url", default=VM_DEFAULTS["default_box_url"]
    )
    parser.add_argument("--kvm-box", default=VM_DEFAULTS["kvm_box"])
    parser.add_argument("--kvm-box-url", default=VM_DEFAULTS["kvm_box_url"])
    parser.add_argument(
        "--parallels-box", default=VM_DEFAULTS["parallels_box"]
    )
    parser.add_argument(
        "--prepare", action="store_true",
        help="(vm) emit a valid no-op prepare.yml into each scenario as "
             "a starting point for pre-converge tasks",
    )
    # podman-specific
    parser.add_argument("--image", default=PODMAN_DEFAULTS["image"])
    parser.add_argument("--command", default=PODMAN_DEFAULTS["command"])
    parser.add_argument(
        "--network",
        default=PODMAN_DEFAULTS["network"],
        help="Podman network mode (e.g. host); empty = molecule default",
    )
    parser.add_argument(
        "--volumes",
        default=",".join(PODMAN_DEFAULTS["volumes"]),
        help='Comma-separated "src:dst[:mode]" volumes',
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Overwrite an existing target directory",
    )
    return parser.parse_args(argv)


def build_context(args: argparse.Namespace, template: str) -> dict:
    if not args.name:
        fail("--name is required")
    if not ROLE_NAME_RE.match(args.name):
        fail(
            f"--name {args.name!r} must match ^[a-z][a-z0-9_]*$ "
            "(galaxy role name)"
        )
    author_match = AUTHOR_RE.match(args.author.strip())
    if not author_match:
        fail(f'--author must be "Name <email>", got: {args.author!r}')

    ctx = {
        "namespace": args.namespace,
        "name": args.name,
        "component_name": args.name.replace("_", "-"),
        "description": args.description,
        "author_name": author_match.group("name"),
        "author_email": author_match.group("email"),
        "version": args.version,
        "repository": (
            f"https://github.com/{args.repository_org}/{args.name}"
        ),
        "tags": split_csv(args.tags),
    }
    if template == "vm":
        role_slug = (
            args.role_slug
            or re.sub(r"[^a-z0-9]", "", args.name.lower())[:12]
        )
        if not ROLE_SLUG_RE.match(role_slug):
            fail(
                f"--role-slug {role_slug!r} must match ^[a-z][a-z0-9]*$"
            )
        ctx["role_slug"] = role_slug
        # Vagrant rejects hostnames containing underscores; role names may
        # contain them, so the derived default sanitizes them to hyphens.
        if args.platform_name:
            if not PLATFORM_NAME_RE.match(args.platform_name):
                fail(
                    f"--platform-name {args.platform_name!r} is not a valid "
                    "vagrant hostname: letters, numbers, hyphens or dots "
                    "only, and it must not start with a hyphen or dot"
                )
            ctx["platform_name"] = args.platform_name
        else:
            host_label = args.name.replace("_", "-")
            ctx["platform_name"] = (
                f"{host_label}.${{MOLECULE_DOMAIN:-{role_slug}.test}}"
            )
    else:
        # Podman container names tolerate underscores; no sanitization.
        ctx["platform_name"] = (
            args.platform_name or f"{args.name}.osgiliath.test"
        )
    if template == "vm":
        ctx.update(
            groups=split_csv(args.groups),
            cpus=args.cpus,
            memory=args.memory,
            default_box=args.default_box,
            default_box_url=args.default_box_url,
            kvm_box=args.kvm_box,
            kvm_box_url=args.kvm_box_url,
            parallels_box=args.parallels_box,
        )
    else:
        ctx.update(
            image=args.image,
            command=args.command,
            network=args.network,
            volumes=split_csv(args.volumes),
        )
    if args.prepare and template != "vm":
        fail("--prepare is only supported by the vm template")
    ctx["has_prepare"] = bool(args.prepare)
    return ctx


GH_ACTIONS_RE = re.compile(r"\$\{\{.*?\}\}")


def _protect(text: str) -> tuple[str, list[str]]:
    """Replace GitHub Actions ${{ ... }} spans with opaque tokens so that
    Jinja2 does not interpret them as template expressions."""
    tokens: list[str] = []

    def _sub(match: re.Match) -> str:
        tokens.append(match.group(0))
        return f"\x00gha{len(tokens) - 1}\x00"

    return GH_ACTIONS_RE.sub(_sub, text), tokens


def _restore(text: str, tokens: list[str]) -> str:
    def _sub(match: re.Match) -> str:
        return tokens[int(match.group(1))]

    return re.sub(r"\x00gha(\d+)\x00", _sub, text)


def render(template_dir: Path, out_dir: Path, ctx: dict) -> list[Path]:
    """Render every template file into memory first (StrictUndefined), then write.

    Files ending in .j2 under molecule/ are molecule-consumed Jinja templates,
    and files under tasks/ contain Ansible's own Jinja2 (e.g. {{ item }}):
    both are copied verbatim instead of rendered (design D2). GitHub Actions
    ${{ ... }} expressions are protected from rendering and restored verbatim.
    """
    env = jinja2.Environment(
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    contents: dict[Path, str] = {}
    for src in sorted(template_dir.rglob("*")):
        if not src.is_file():
            continue
        rel = src.relative_to(template_dir)
        text = src.read_text(encoding="utf-8")
        if src.suffix == ".j2" or rel.parts and rel.parts[0] == "tasks":
            contents[rel] = text  # verbatim copy (molecule j2 / Ansible jinja)
            continue
        protected, tokens = _protect(text)
        try:
            rendered = env.from_string(protected).render(**ctx)
        except jinja2.UndefinedError as exc:
            fail(f"undefined template variable in {rel}: {exc}")
        restored = _restore(rendered, tokens)
        stripped = GH_ACTIONS_RE.sub("", restored)
        if "{{" in stripped or "{%" in stripped:
            fail(f"unresolved template placeholder left in {rel}")
        contents[rel] = restored

    written: list[Path] = []
    for rel, content in contents.items():
        rendered_parts = [
            env.from_string(part).render(**ctx) if "{{" in part else part
            for part in rel.parts
        ]
        dst = out_dir / Path(*rendered_parts)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(content, encoding="utf-8")
        written.append(dst)
    return written


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    template_dir = TEMPLATES_DIR / args.template
    if not template_dir.is_dir():
        fail(f"unknown template {args.template!r} (expected vm or podman)")

    # All validation happens before any file is written.
    ctx = build_context(args, args.template)
    out_dir = ROLES_DIR / f"{ctx['namespace']}.{ctx['name']}"
    if out_dir.exists() and not args.force:
        fail(
            f"target directory already exists: {out_dir} "
            "(use --force to overwrite)"
        )

    written = render(template_dir, out_dir, ctx)
    if args.template == "vm" and args.prepare:
        molecule_dir = out_dir / "molecule"
        for scenario in sorted(molecule_dir.iterdir()):
            if not (scenario.is_dir()
                    and (scenario / "molecule.yml").exists()):
                continue
            prepare_file = scenario / "prepare.yml"
            prepare_file.write_text(
                NOOP_PREPARE_PLAY.format(
                    fqdn=f"{ctx['namespace']}.{ctx['name']}"
                ),
                encoding="utf-8",
            )
            written.append(prepare_file)
    print(f"Created {out_dir} from template '{args.template}' "
          f"({len(written)} files).")
    if args.template == "vm":
        print("Next steps: pick the scenario matching your host OS "
              "(macOS=parallels, Linux=kvm, Windows/portable=default) and run:")
        print(f"  cd {out_dir}")
        print("  uv tool run --python 3.13 --with tox tox -e converge-monorepo "
              "-- --scenario-name=<tech>")
    else:
        print("Next steps:")
        print(f"  cd {out_dir}")
        print("  uv tool run --python 3.13 --with tox tox -e converge")


if __name__ == "__main__":
    main()
