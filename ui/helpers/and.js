'use strict'
module.exports = (...args) => {
  args.pop()
  return args.every(Boolean) ? args[args.length - 1] : false
}
