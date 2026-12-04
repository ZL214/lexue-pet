const fs = require('node:fs')
const path = require('node:path')
const { parse, compileScript, compileTemplate } = require('@vue/compiler-sfc')

const targets = [
  path.resolve(__dirname, 'src/views/QuestionsView.vue'),
  path.resolve(__dirname, '../miniapp/src/pages/tutoring/tutoring.vue'),
]

let failed = 0
for (const file of targets) {
  const label = path.relative(path.resolve(__dirname, '..'), file)
  if (!fs.existsSync(file)) {
    console.log(`SKIP ${label} (not found)`)
    continue
  }
  const source = fs.readFileSync(file, 'utf8')
  const { descriptor, errors } = parse(source, { filename: file })
  if (errors.length) {
    console.log(`PARSE ERRORS ${label}:`, JSON.stringify(errors, null, 2))
    failed += 1
    continue
  }
  try {
    const script = compileScript(descriptor, { id: 'sfc-check' })
    const template = compileTemplate({
      source: descriptor.template.content,
      filename: file,
      id: 'sfc-check',
    })
    if (template.errors.length) {
      console.log(`TEMPLATE ERRORS ${label}:`, JSON.stringify(template.errors, null, 2))
      failed += 1
      continue
    }
    console.log(
      `OK ${label}: script bindings=${Object.keys(script.bindings || {}).length}, template ok`,
    )
  } catch (error) {
    console.log(`SCRIPT ERROR ${label}:`, error.message)
    failed += 1
  }
}
process.exit(failed ? 1 : 0)