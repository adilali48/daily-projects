// Pure inference, shared with the cross-language parity test.
function predict(net, pixels) {
  if (pixels.length !== 64 || pixels.some(x => !Number.isFinite(x) || x < 0 || x > 1))
    throw new Error("Expected 64 normalized pixels");
  function layer(input, k) {
    const out = net.bias[k].slice();
    input.forEach((v, i) => net.weights[k][i].forEach((w, j) => { out[j] += v * w; }));
    return out;
  }
  const hidden = layer(pixels, 0).map(v => Math.max(0, v));
  const logits = layer(hidden, 1);
  const peak = Math.max(...logits);
  const exps = logits.map(v => Math.exp(v - peak));
  const sum = exps.reduce((a, b) => a + b);
  const scores = exps.map(v => v / sum);
  const choices = scores.map((p, i) => p >= net.threshold ? i : -1).filter(i => i >= 0);
  return {scores, digit: choices.length === 1 ? choices[0] : null};
}
if (typeof module !== "undefined") module.exports = predict;
