'use strict'

const STORY_META = {
  platform: { phase: 'overview', order: 0, step: '0', label: 'Platform User Story' },
  volumes: { phase: 'provision', order: 10, step: '1.1', label: 'Storage Pools (LVM)' },
  localuser: { phase: 'provision', order: 11, step: '1.2', label: 'Bootstrap Local User' },
  fail2ban: { phase: 'provision', order: 12, step: '1.3', label: 'Fail2ban SSH Shield' },
  routing: { phase: 'provision', order: 13, step: '1.4', label: 'Firewall & Routing' },
  virtualization: { phase: 'provision', order: 14, step: '1.5', label: 'Libvirt Hypervisor' },
  'virtualization-guest': { phase: 'provision', order: 15, step: '1.6', label: 'Guest VM Provisioning' },
  containerization: { phase: 'provision', order: 16, step: '1.7', label: 'Container Runtime' },
  hostname: { phase: 'configure', order: 20, step: '2.1', label: 'Fleet Hostnames' },
  'freeipa-server': { phase: 'configure', order: 21, step: '2.2', label: 'FreeIPA Identity Server' },
  users: { phase: 'configure', order: 22, step: '2.3', label: 'Directory Users & Groups' },
  securehost: { phase: 'configure', order: 23, step: '2.4', label: 'FreeIPA Host Enrollment' },
  nameserver: { phase: 'configure', order: 24, step: '2.5', label: 'Internal DNS & PTR' },
  'nfs-server': { phase: 'configure', order: 25, step: '2.6', label: 'Kerberos NFS Server' },
  'nfs-client': { phase: 'configure', order: 26, step: '2.7', label: 'NFS & Autofs Mounts' },
  orchestration: { phase: 'configure', order: 27, step: '2.8', label: 'Kubernetes Cluster' },
  'orchestration-cli': { phase: 'configure', order: 28, step: '2.9', label: 'Helm & Cluster CLI' },
  'kube-certmanager': { phase: 'configure', order: 29, step: '2.10', label: 'FreeIPA ACME cert-manager' },
  servicemesh: { phase: 'configure', order: 30, step: '2.11', label: 'Istio Strict mTLS Mesh' },
  'reverse-proxy': { phase: 'configure', order: 31, step: '2.12', label: "Let's Encrypt Reverse Proxy" },
  'fedora-cockpit': { phase: 'configure', order: 32, step: '2.13', label: 'Cockpit Web Console' },
  postgresql: { phase: 'optional', order: 40, step: '3.1', label: 'PostgreSQL Datasources' },
  ceph: { phase: 'optional', order: 41, step: '3.2', label: 'Ceph Distributed Storage' },
  'etchost-append': { phase: 'optional', order: 42, step: '3.3', label: 'Static /etc/hosts Entries' },
}

const PHASES = [
  { id: 'overview', title: 'Platform Aggregate', badge: 'START' },
  { id: 'provision', title: '1. Provision Bare Metal', badge: 'PHASE 1' },
  { id: 'configure', title: '2. Configure Fleet', badge: 'PHASE 2' },
  { id: 'optional', title: '3. Optional & Workloads', badge: 'DAY 2' },
]

function resolveMeta (comp) {
  const attrs = comp?.latest?.asciidoc?.attributes || {}
  const preset = STORY_META[comp.name] || {}
  return {
    name: comp.name,
    title: preset.label || comp.latest?.title || comp.title || comp.name,
    url: comp.latest?.url || comp.url || '#',
    phase: attrs['page-story-phase'] || preset.phase || 'optional',
    order: Number(attrs['page-story-order'] ?? preset.order ?? 99),
    step: attrs['page-story-step'] || preset.step || '',
  }
}

module.exports = (componentsMap, activeComponentName) => {
  if (!componentsMap) return []
  const enriched = Object.values(componentsMap)
    .map((comp) => Object.assign(resolveMeta(comp), { active: comp.name === activeComponentName }))
    .sort((a, b) => a.order - b.order || a.title.localeCompare(b.title))

  return PHASES.map((phase) => {
    const items = enriched.filter((c) => c.phase === phase.id)
    const hasActive = items.some((c) => c.active)
    return {
      id: phase.id,
      title: phase.title,
      badge: phase.badge,
      items,
      expanded: phase.id === 'overview' || hasActive || (activeComponentName === 'platform' && phase.id === 'provision'),
    }
  }).filter((p) => p.items.length > 0)
}
