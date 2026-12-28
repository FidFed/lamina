// Classic script for a browser window, worker or Node.js. No I/O.
// Pass the bytes of the bundled lamina.wasm and keep the returned function.
(function (root) {
  "use strict";
  const count = 128 * 128 * 128;

  root.createLamina = async function createLamina(bytes) {
    const { instance } = await WebAssembly.instantiate(bytes, {});
    const { memory, input, output, output_count, size, run } = instance.exports;
    if (typeof output_count !== "function" || output_count() !== 15) {
      throw new Error("Use the paired Lamina WebAssembly binary with this interface.");
    }
    const start = input();
    const source = new Uint8Array(memory.buffer, start, count);
    const workspace = new Uint8Array(memory.buffer, start, size());
    const result = new DataView(memory.buffer, output(), output_count() * 8);
    const value = index => result.getFloat64(index * 8, true);

    return function evaluate(cube) {
      if (!ArrayBuffer.isView(cube) ||
          Object.prototype.toString.call(cube) !== "[object Uint8Array]") {
        throw new TypeError("Expected a Uint8Array of CT voxels.");
      }
      if (cube.byteLength !== count || cube.length !== count) {
        throw new RangeError("Expected 2,097,152 voxels (128 × 128 × 128, ZYX, X fastest).");
      }
      try {
        source.set(cube);
        const status = run();
        if (status === 2) throw new RangeError("A constant cube has no identifiable direction.");
        if (status !== 0) throw new Error("Lamina failed with status " + status + ".");
        for (let i=0; i<15; ++i) {
          if (!Number.isFinite(value(i))) throw new Error("Lamina returned a non-finite result.");
        }
        const z = value(0), y = value(1), x = value(2), score = value(3);
        return {
          normal_zyx: [z, y, x],
          score,
          ambiguous: value(4) !== 0,
          near_vertical_axis: Math.abs(z) > 0.9,
          edge: {
            normal_zyx: [value(5), value(6), value(7)],
            confidence: value(9),
            abstain: value(10) !== 0,
            near_vertical_axis: value(11) !== 0,
            score: value(8),
            density: score,
            edge_1: value(12),
            edge_2: value(13),
            curvature: value(14)
          }
        };
      } finally {
        // Clear the private input, result and scratch region, including on errors.
        workspace.fill(0);
      }
    };
  };
})(globalThis);
