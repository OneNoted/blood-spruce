const EDGE = 10

export function chart(canvas) {
  const pen = canvas.getContext('2d')
  const style = getComputedStyle(document.documentElement)
  const color = (name) => style.getPropertyValue(`--${name}`)
  const [now, past, thread, bad, badPale] = ['shoot', 'needle', 'rule', 'cone', 'cone-pale'].map(color)
  const later = '#a9bab0'

  const spacing = (moments) => (canvas.clientWidth - 2 * EDGE) / Math.max(moments - 1, 1)

  return {
    momentAt(x, moments) {
      return Math.min(moments - 1, Math.max(0, Math.round((x - EDGE) / spacing(moments))))
    },
    draw({ lines, at, crashed, rows, inset }) {
      const { clientWidth: width, clientHeight: height } = canvas
      const scale = window.devicePixelRatio || 1
      canvas.width = Math.round(width * scale)
      canvas.height = Math.round(height * scale)
      pen.setTransform(scale, 0, 0, scale, 0, 0)

      const row = (height - 2 * inset) / rows
      const step = spacing(lines.length)
      const cell = Math.min(Math.max(step - 2, 1.5), 13)
      const tall = Math.min(13, Math.max(2, row - 1))
      const x = (moment) => EDGE + moment * step
      const y = (line) => inset + (line + 0.5) * row
      const ended = at === lines.length - 1
      const failing = ended && crashed

      if (lines[at] !== null) {
        pen.fillStyle = failing ? badPale : now
        pen.fillRect(0, y(lines[at]) - row / 2, width, row)
      }
      pen.fillStyle = failing ? badPale : now
      const column = Math.max(cell + 6, 6)
      pen.fillRect(x(at) - column / 2, 0, column, height)

      if (step > 6) {
        pen.strokeStyle = thread
        pen.lineWidth = 1.5
        pen.beginPath()
        lines.forEach((line, moment) => line !== null && pen.lineTo(x(moment), y(line)))
        pen.stroke()
      }
      lines.forEach((line, moment) => {
        if (line === null) return
        const crash = crashed && moment === lines.length - 1
        pen.fillStyle = crash ? bad : moment <= at ? past : later
        pen.fillRect(x(moment) - cell / 2, y(line) - tall / 2, cell, tall)
      })
    },
  }
}
