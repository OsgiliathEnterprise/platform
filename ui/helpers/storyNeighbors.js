'use strict'

const STORY_ORDER = [
  { name: 'platform', step: '0', label: 'Platform User Story' },
  { name: 'volumes', step: '1.1', label: 'Storage Pools (LVM)' },
  { name: 'localuser', step: '1.2', label: 'Bootstrap Local User' },
  { name: 'fail2ban', step: '1.3', label: 'Fail2ban SSH Shield' },
  { name: 'routing', step: '1.4', label: 'Firewall & Routing' },
  { name: 'virtualization', step: '1.5', label: 'Libvirt Hypervisor' },
  { name: 'virtualization-guest', step: '1.6', label: 'Guest VM Provisioning' },
  { name: 'containerization', step: '1.7', label: 'Container Runtime' },
  { name: 'hostname', step: '2.1', label: 'Fleet Hostnames' },
  { name: 'freeipa-server', step: '2.2', label: 'FreeIPA Identity Server' },
  { name: 'users', step: '2.3', label: 'Directory Users & Groups' },
  { name: 'securehost', step: '2.4', label: 'FreeIPA Host Enrollment' },
  { name: 'nameserver', step: '2.5', label: 'Internal DNS & PTR' },
  { name: 'nfs-server', step: '2.6', label: 'Kerberos NFS Server' },
  { name: 'nfs-client', step: '2.7', label: 'NFS & Autofs Mounts' },
  { name: 'orchestration', step: '2.8', label: 'Kubernetes Cluster' },
  { name: 'orchestration-cli', step: '2.9', label: 'Helm & Cluster CLI' },
  { name: 'kube-certmanager', step: '2.10', label: 'FreeIPA ACME cert-manager' },
  { name: 'servicemesh', step: '2.11', label: 'Istio Strict mTLS Mesh' },
  { name: 'reverse-proxy', step: '2.12', label: "Let's Encrypt Reverse Proxy" },
  { name: 'fedora-cockpit', step: '2.13', label: 'Cockpit Web Console' },
  { name: 'postgresql', step: '3.1', label: 'PostgreSQL Datasources' },
  { name: 'ceph', step: '3.2', label: 'Ceph Distributed Storage' },
  { name: 'etchost-append', step: '3.3', label: 'Static /etc/hosts Entries' },
]

module.exports = (componentsMap, activeComponentName) => {
  if (!componentsMap || !activeComponentName) return null
  const available = STORY_ORDER.filter((entry) => componentsMap[entry.name]).map((entry) => {
    const comp = componentsMap[entry.name]
    return {
      name: entry.name,
      step: entry.step,
      title: entry.label || comp.latest?.title || comp.title,
      url: comp.latest?.url || comp.url,
    }
  })
  const idx = available.findIndex((c) => c.name === activeComponentName)
  if (idx === -1) return null
  return {
    prev: idx > 0 ? available[idx - 1] : null,
    next: idx < available.length - 1 ? available[idx + 1] : null,
  }
}
