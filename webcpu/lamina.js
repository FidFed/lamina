// Classic script for a browser window, worker or Node.js. No I/O.
// Pass the bytes of the bundled lamina.wasm and keep the returned function.
(function (root) {
  "use strict";
  const count = 128 * 128 * 128;

  root.createLamina = async function createLamina(bytes) {
    const { instance } = await WebAssembly.instantiate(bytes, {});
    const { memory, input, output, size, run } = instance.exports;
    const start = input();
    const source = new Uint8Array(memory.buffer, start, count);
    const workspace = new Uint8Array(memory.buffer, start, size());
    const result = new DataView(memory.buffer, output(), 5 * 8);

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
        const z = result.getFloat64(0, true);
        const y = result.getFloat64(8, true);
        const x = result.getFloat64(16, true);
        const score = result.getFloat64(24, true);
        if (![z, y, x, score].every(Number.isFinite)) {
          throw new Error("Lamina returned a non-finite result.");
        }
        return {
          normal_zyx: [z, y, x],
          score,
          ambiguous: result.getFloat64(32, true) !== 0,
          near_vertical_axis: Math.abs(z) > 0.9
        };
      } finally {
        // Clear the private input, result and scratch region, including on errors.
        workspace.fill(0);
      }
    };
  };
})(globalThis);
