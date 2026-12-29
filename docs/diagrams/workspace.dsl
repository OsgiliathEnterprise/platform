workspace "platform" "Osgiliath platform workspace" {
    model {
        developer = person "Developer workstation" "Consumes the platform via ssh and kubectl"
        internet = softwareSystem "Internet" "Package and container image pulls"

        osgiliath = softwareSystem "Osgiliath Platform" "Single-host information system platform" {
            libvirtVms = container "libvirt VMs (master/worker)" "qemu/libvirt" "Virtual machines started from packer-built boxes, running the Kubernetes cluster"
            kubernetes = container "Kubernetes cluster" "kubeadm + calico" "Orchestrates workloads on the libvirt VMs; API exposed on port 6443"
            freeipa = container "FreeIPA server" "freeipa-server" "Centralized authentication, authorization and accounting: LDAP, Kerberos, PKI/KRA, DNS"
            nfsServer = container "NFS server" "nfs + kerberos" "Kerberos-protected network storage for the cluster nodes"
            nameserver = container "Nameserver" "Ansible role (tcharl.ansible_nameserver)" "Declares DNS and reverse-DNS records for platform hosts in FreeIPA"
            nginxProxy = container "nginx reverse proxy" "docker (ansible_routing)" "Routes host ports to services, including the Kubernetes API on 6443"
            registry = container "Container registry" "docker (tcharl.ansible_container_registry)" "Docker registry protected with TLS and basic auth"
            # Storage volumes are a datastore conceptually; modeled as a container because this CLI version has no datastore declaration.
            storageVolumes = container "Storage volumes" "LVM thinpools" "Datastore: LVM thinpools backing VM images and NFS exports"

            nginxProxy -> kubernetes "routes API traffic (6443)"
            kubernetes -> nfsServer "mounts kerberos-protected volumes"
            nameserver -> freeipa "declares DNS zones and records"
            libvirtVms -> storageVolumes "VM images"
            nfsServer -> storageVolumes "NFS exports"
        }

        developer -> osgiliath "ssh / kubectl"
        internet -> osgiliath "package and container image pulls"
    }

    views {
        systemContext osgiliath "SystemContext" "Developer workstation and platform context" {
            include *
            autoLayout
        }
        container osgiliath "Containers" "Platform building blocks on the host" {
            include *
            autoLayout
        }
    }
}
