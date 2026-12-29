'use strict'

const INTENT_LABELS = {
  why: { label: 'WHY · VALUE', kind: 'intent-why' },
  what: { label: 'WHAT · ARCHITECTURE', kind: 'intent-what' },
  how: { label: 'HOW · OPERATIONS', kind: 'intent-how' },
}

const DIATAXIS_LABELS = {
  explanation: { label: 'EXPLANATION', kind: 'quad-explanation' },
  tutorial: { label: 'TUTORIAL', kind: 'quad-tutorial' },
  'how-to': { label: 'HOW-TO GUIDE', kind: 'quad-howto' },
  reference: { label: 'REFERENCE', kind: 'quad-reference' },
}

const PERSONA_LABELS = {
  user: { label: 'END USER', kind: 'persona-user' },
  admin: { label: 'OPERATOR / ADMIN', kind: 'persona-admin' },
  architect: { label: 'ARCHITECT', kind: 'persona-architect' },
  contributor: { label: 'CONTRIBUTOR', kind: 'persona-contributor' },
}

module.exports = (page) => {
  if (!page || page['404']) return []
  const badges = []
  const rel = (page.relativeSrcPath || '').replace(/^pages\//, '')
  const segments = rel.split('/')
  const attrs = page.attributes || {}

  if (rel === 'index.adoc') {
    badges.push({
      label: page.component?.name === 'platform' ? 'USER STORY AGGREGATE' : 'FRAGMENT OVERVIEW (WHY · WHAT · HOW)',
      kind: 'intent-overview',
    })
  } else if (rel === 'toc.adoc') {
    badges.push({ label: 'TABLE OF CONTENTS', kind: 'intent-overview' })
  } else if (segments.length >= 2) {
    const intent = INTENT_LABELS[segments[0]]
    const quad = DIATAXIS_LABELS[segments[1]]
    if (intent) badges.push(intent)
    if (quad) badges.push(quad)
  }

  let personaKey = attrs.persona
  if (!personaKey && segments.length > 0) {
    const stem = segments[segments.length - 1].replace(/\.adoc$/, '')
    for (const p of Object.keys(PERSONA_LABELS)) {
      if (stem.endsWith('-' + p)) {
        personaKey = p
        break
      }
    }
  }
  if (personaKey && PERSONA_LABELS[personaKey]) {
    badges.push(PERSONA_LABELS[personaKey])
  }

  return badges
}
