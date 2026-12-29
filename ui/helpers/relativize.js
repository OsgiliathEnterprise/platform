'use strict'

const { posix: path } = require('node:path')

module.exports = (to, from, ctx) => {
  if (!to || typeof to !== 'string') return '#'
  if (to.charAt(0) !== '/') return to
  if (ctx === undefined) {
    ctx = from
    from = ctx?.data?.root?.page?.url
  }
  if (!from) return (ctx?.data?.root?.siteRootPath || '') + to
  let hash = ''
  const hashIdx = to.indexOf('#')
  if (~hashIdx) {
    hash = to.substring(hashIdx)
    to = to.substring(0, hashIdx)
  }
  if (to === from) return hash || (path.basename(to) || './')
  const fromDir = from.endsWith('/') ? from.slice(0, -1) || '/' : path.dirname(from)
  const targetIsDir = to.endsWith('/')
  let rel = path.relative(fromDir, targetIsDir ? to.slice(0, -1) || '/' : to)
  if (!rel) rel = targetIsDir ? './' : path.basename(to)
  else if (targetIsDir) rel += '/'
  return rel + hash
}
