const encoder = new TextEncoder()
const decoder = new TextDecoder()

export async function load(source) {
  const { instance } = await (source instanceof Uint8Array
    ? WebAssembly.instantiate(source)
    : WebAssembly.instantiateStreaming(source))
  const wasm = instance.exports
  wasm.__wasm_call_ctors?.()
  let room = 4096

  const ask = (call, code, ...numbers) => {
    const text = encoder.encode(code)
    const input = wasm.blood_alloc(text.length + 1, 16) >>> 0
    new Uint8Array(wasm.memory.buffer, input, text.length).set(text)
    try {
      for (;;) {
        const size = room
        const output = wasm.blood_alloc(size, 16) >>> 0
        try {
          const length = call(input, text.length, ...numbers, output, size) >>> 0
          if (length <= size) return JSON.parse(decoder.decode(new Uint8Array(wasm.memory.buffer, output, length)))
          room = length * 2
        } finally {
          wasm.blood_free(output, size)
        }
      }
    } finally {
      wasm.blood_free(input, text.length + 1)
    }
  }

  return {
    check: (code) => ask(wasm.spruce_check, code),
    run: (code, limit = 1_000_000) => ask(wasm.spruce_run, code, limit),
    record: (code, limit = 100_000) => ask(wasm.spruce_record, code, limit),
    revisit: (code, moves, limit = 100_000) => ask(wasm.spruce_revisit, code, limit, moves),
    lastChange: (code, moves, frame, variable, limit = 100_000) =>
      ask(wasm.spruce_last_change, code, limit, moves, frame, variable),
  }
}
