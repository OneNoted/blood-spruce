import { chart } from './chart.js'
import { load } from './spruce.js'
import { tint } from './tint.js'

const LIMIT = 100_000
const LONGEST = 600
const UNNAMED = { '<script>': 'the script', '<anonymous>': 'an unnamed function' }

const at = (id) => document.getElementById(id)
const bench = document.querySelector('.bench')
const score = at('score')
const code = at('code')
const text = at('text')
const slider = at('moment')
const band = at('band')
const track = at('track')
const picture = chart(at('chart'))

const make = (tag, props = {}, ...children) => {
  const element = Object.assign(document.createElement(tag), props)
  element.append(...children)
  return element
}
const shorten = (value) => (value.length > LONGEST ? `${value.slice(0, LONGEST)}…` : value)
const depthOf = (frames, index) => frames.length - 1 - index

const spruce = await load(fetch(new URL('spruce.wasm', import.meta.url))).catch((reason) => {
  at('outcome').textContent = `The playground did not load: ${reason.message}`
  throw reason
})

let script = ''
let lines = []
let recordedRows = 1
let answer = { output: '', diagnostics: [] }
let moment = 0
let moments = new Map()
let event = {}

const last = () => lines.length - 1
const crashed = () => answer.diagnostics.length > 0

function visit(index) {
  if (!moments.has(index)) moments.set(index, spruce.revisit(script, index, LIMIT))
  return moments.get(index)
}

function locate(frames, { name, captured, depth }) {
  const indexIn = (frame) => frames[frame]?.variables.findIndex((variable) => variable.name === name) ?? -1
  const usual = frames.length - 1 - depth
  if (indexIn(usual) >= 0) return [usual, indexIn(usual)]
  const other = captured ? frames.findIndex((_, frame) => indexIn(frame) >= 0) : -1
  return other < 0 ? null : [other, indexIn(other)]
}

function find(frames, variable) {
  const place = locate(frames, variable)
  return place && frames[place[0]].variables[place[1]]
}

function describeFlaw() {
  const [{ message, range }] = answer.diagnostics
  return `Line ${range.start.line + 1}: ${message}`
}

function describeOutcome() {
  if (crashed()) return describeFlaw()
  const value = answer.value === 'nil' ? '' : ` with ${shorten(answer.value)}`
  const count = answer.steps === 1 ? '1 instruction' : `${answer.steps.toLocaleString('en')} instructions`
  return `Ended${value} after ${count}`
}

function describePlace() {
  const count = `Moment ${moment + 1} of ${lines.length}`
  if (event.text) return `${count}: ${event.text}`
  if (moment === last()) return `${count}: ${crashed() ? 'the crash' : 'the script is over'}`
  return `${count}: next is line ${lines[moment] + 1}`
}

function drawCode() {
  const count = script.split('\n').length
  at('ink').replaceChildren(...tint(script))
  at('numbers').replaceChildren(...Array.from({ length: count }, (_, line) => make('li', { textContent: line + 1 })))
  text.rows = count
}

function drawFlaw() {
  if (!crashed()) return at('flaw').replaceChildren()
  const [{ message, range }] = answer.diagnostics
  const rows = script.split('\n')
  const { line, character } = range.start
  const row = rows[line] ?? ''
  const before = [...rows.slice(0, line), row.slice(0, character)].join('\n')
  const end = range.end.line === line ? range.end.character : row.length
  const mark = make('mark', { textContent: row.slice(character, end) || ' ' })
  at('flaw').replaceChildren(before, mark, row.slice(end), make('em', { textContent: message }))
}

function drawCalls() {
  const calls = at('calls')
  const heading = make('h2', { textContent: 'Variables' })
  const { frames } = visit(moment)
  const before = moment > 0 ? visit(moment - 1).frames : []
  const shown = frames.map((frame, index) => {
    const depth = depthOf(frames, index)
    const rows = frame.variables
      .filter(({ type }) => type !== 'function')
      .map(({ name, value, captured }) => {
        const variable = { name, captured, depth }
        const old = find(before, variable)
        const changed = old && old.value !== value
        const button = make('button', { type: 'button', textContent: name, title: `Go back to where ${name} last changed` })
        button.dataset.key = `${depth} ${name}`
        button.addEventListener('click', () => goToChange(variable, button.dataset.key))
        const detail = make('dd', {}, shorten(value))
        if (changed) detail.append(make('span', { textContent: `was ${shorten(old.value)}` }))
        return make('div', { className: changed ? 'changed' : '' }, make('dt', {}, button), detail)
      })
    const title = `In ${UNNAMED[frame.name] ?? frame.name}, line ${frame.start.line + 1}`
    return rows.length ? make('div', { className: 'call' }, make('p', { textContent: title }), make('dl', {}, ...rows)) : ''
  })
  const some = shown.some((call) => call !== '')
  const hint = some
    ? 'Pick a name to go back to where it last changed.'
    : frames.length
      ? 'None so far.'
      : 'The script is over. Step back to see them.'
  calls.replaceChildren(heading, make('p', { className: 'hint', textContent: hint }), ...shown)
}

function drawPrinted() {
  const { output } = visit(moment)
  const rest = answer.output.slice(output.length)
  at('printed').replaceChildren(output, make('span', { className: 'later', textContent: rest }))
  at('unprinted').textContent = rest ? 'The grey lines come later.' : answer.output ? '' : 'Nothing.'
}

function drawChart() {
  if (!lines.length) return
  const inset = track.clientHeight < code.clientHeight ? 6 : 10
  picture.draw({ lines, at: moment, crashed: bench.classList.contains('crashed'), rows: recordedRows, inset })
}

function keepInView(line) {
  const box = score.scrollHeight > score.clientHeight + 1 ? score : code
  const row = parseFloat(getComputedStyle(code).lineHeight)
  const top = 10 + line * row
  if (top < box.scrollTop + row) box.scrollTop = top - 2 * row
  if (top > box.scrollTop + box.clientHeight - 2 * row) box.scrollTop = top - box.clientHeight + 3 * row
}

function draw() {
  const line = lines[moment]
  const failing = crashed() && moment === last()
  band.hidden = line === null
  band.classList.toggle('bad', failing)
  band.style.setProperty('--line', line ?? 0)
  const numbers = at('numbers').children
  for (const number of numbers) number.className = ''
  numbers[line]?.classList.add('now')
  numbers[event.line]?.classList.add('cause')
  slider.max = last()
  slider.value = moment
  at('place').textContent = describePlace()
  slider.setAttribute('aria-valuetext', describePlace())
  for (const id of ['back', 'first']) at(id).ariaDisabled = moment === 0
  for (const id of ['forward', 'last']) at(id).ariaDisabled = moment === last()
  drawChart()
  drawCalls()
  drawPrinted()
}

function go(target, why = {}) {
  moment = Math.min(last(), Math.max(0, target))
  event = why
  draw()
  if (lines[moment] !== null) keepInView(lines[moment])
}

function lastChange(variable, moves) {
  const place = locate(visit(moves).frames, variable)
  return place && spruce.lastChange(script, moves, ...place, LIMIT)
}

function goToChange(variable, key) {
  let change = lastChange(variable, moment)
  if (change?.moves === moment) change = lastChange(variable, moment - 1) ?? change
  if (!change) return go(moment, { text: `${variable.name} is the same since the start` })
  const { moves, line } = change
  const verb = find(visit(moves - 1).frames, variable) ? 'changed' : 'set'
  go(moves, { text: `line ${line + 1} ${verb} ${variable.name}`, line })
  const name = document.querySelector(`[data-key="${CSS.escape(key)}"]`)
  name?.focus({ preventScroll: true })
  name?.scrollIntoView({ block: 'nearest', behavior: 'instant' })
}

function run() {
  script = text.value
  drawCode()
  const recording = spruce.record(script, LIMIT)
  answer = recording.answer
  const compiled = recording.lines.length > 0
  bench.classList.toggle('stale', !compiled)
  at('calls').inert = !compiled
  drawFlaw()
  const outcome = at('outcome')
  outcome.textContent = describeOutcome()
  outcome.classList.toggle('bad', crashed())
  for (const control of [slider, at('back'), at('forward'), at('first'), at('last')]) control.disabled = !compiled
  if (!compiled) {
    band.hidden = true
    return
  }
  lines = recording.lines
  recordedRows = script.split('\n').length
  bench.classList.toggle('crashed', crashed())
  moments = new Map()
  slider.disabled = lines.length < 2
  go(last())
}

function open(source, name) {
  text.value = source
  at('own').hidden = name !== 'own'
  at('example').value = name
  run()
}

let typing = 0
text.addEventListener('input', () => {
  script = text.value
  drawCode()
  at('flaw').replaceChildren()
  at('own').hidden = false
  at('example').value = 'own'
  clearTimeout(typing)
  typing = setTimeout(run, 150)
})

at('example').addEventListener('change', async ({ target }) => {
  const name = target.value
  if (name === 'own') return
  const reply = await fetch(new URL(`examples/${name}.spr`, import.meta.url))
  open((await reply.text()).trimEnd(), name)
})

at('back').addEventListener('click', () => go(moment - 1))
at('forward').addEventListener('click', () => go(moment + 1))
at('first').addEventListener('click', () => go(0))
at('last').addEventListener('click', () => go(last()))
slider.addEventListener('input', () => go(Number(slider.value)))

const follow = ({ clientX }) => {
  if (!bench.classList.contains('stale')) go(picture.momentAt(clientX - at('chart').getBoundingClientRect().left, lines.length))
}
track.addEventListener('pointerdown', (event) => {
  track.setPointerCapture(event.pointerId)
  follow(event)
})
track.addEventListener('pointermove', (event) => track.hasPointerCapture(event.pointerId) && follow(event))

const encode = (source) => {
  const bytes = Array.from(new TextEncoder().encode(source), (byte) => String.fromCharCode(byte))
  return btoa(bytes.join('')).replaceAll('+', '-').replaceAll('/', '_')
}
const decode = (hash) => {
  const bytes = atob(hash.replaceAll('-', '+').replaceAll('_', '/'))
  return new TextDecoder().decode(Uint8Array.from(bytes, (char) => char.charCodeAt(0)))
}

function openShared() {
  const shared = location.hash.match(/^#code=(.+)$/)
  if (!shared) return false
  try {
    open(decode(shared[1]), 'own')
    return true
  } catch {
    return false
  }
}

at('share').addEventListener('click', async ({ target }) => {
  history.replaceState(null, '', `#code=${encode(text.value)}`)
  try {
    await navigator.clipboard.writeText(location.href)
    target.textContent = 'Link copied'
  } catch {
    target.textContent = 'Copy the address'
  }
  setTimeout(() => (target.textContent = 'Copy link'), 2500)
})

for (const button of document.querySelectorAll('.lines button')) {
  button.addEventListener('click', () => {
    open(button.textContent, 'own')
    bench.scrollIntoView({ block: 'start' })
    text.focus({ preventScroll: true })
  })
}

new ResizeObserver(drawChart).observe(track)

document.body.classList.add('live')
for (const control of document.querySelectorAll('#example, #share, .lines button')) control.disabled = false
if (!openShared()) {
  text.value = text.value.trimEnd()
  run()
}
addEventListener('hashchange', openShared)
document.fonts.ready.then(drawChart)
