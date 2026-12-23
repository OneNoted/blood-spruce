const TOKENS = /(#.*)|("(?:[^"\\\n]|\\.)*"?)|(\b\d+\b|\b(?:true|false|nil)\b)|(\b(?:let|var|fn|if|else|for|in|while|break|continue|return|print|dict|import|as)\b)|([{}()[\],;])/g

export function tint(code) {
  const pieces = []
  let from = 0
  for (const match of code.matchAll(TOKENS)) {
    pieces.push(code.slice(from, match.index))
    const [token, comment, text, constant, keyword] = match
    const element = document.createElement(text || constant ? 'i' : keyword ? 'b' : comment ? 'u' : 's')
    element.textContent = token
    pieces.push(element)
    from = match.index + token.length
  }
  pieces.push(code.slice(from), '\n')
  return pieces
}
