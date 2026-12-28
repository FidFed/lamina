// Optional, independent CT quality warning. No changes to Lamina's result.
(function (root) {
  "use strict";
  const threshold = 0.10;

  // A 3x3 symmetric Jacobi sweep, retaining eigenvalues only. The gap
  // compares the strongest gradient axis with its nearest competitor.
  function separation(zz, zy, zx, yy, yx, xx) {
    const trace = zz + yy + xx;
    if (trace === 0) return 0;
    const m = [zz, zy, zx, zy, yy, yx, zx, yx, xx];
    for (let sweep = 0; sweep < 16; ++sweep) {
      let changed = false;
      for (let i = 0; i < 2; ++i) for (let j = i + 1; j < 3; ++j) {
        const a = i * 4, d = j * 4, b = m[3 * i + j];
        if (Math.abs(b) <= trace * 1e-16) continue;
        const tau = (m[d] - m[a]) / (2 * b);
        const t = (tau < 0 ? -1 : 1) / (Math.abs(tau) + Math.sqrt(1 + tau*tau));
        const c = 1 / Math.sqrt(1 + t*t), s = c * t;
        m[a] -= t*b;
        m[d] += t*b;
        m[i*3+j] = m[j*3+i] = 0;
        const k = 3 - i - j;
        const u = m[i*3+k], v = m[j*3+k];
        m[i*3+k] = m[k*3+i] = c*u - s*v;
        m[j*3+k] = m[k*3+j] = s*u + c*v;
        changed = true;
      }
      if (!changed) break;
    }
    const eigen = [m[0], m[4], m[8]].sort((a,b) => b-a);
    return Math.max(0, Math.min(1, (eigen[0]-eigen[1])/trace));
  }

  root.laminaStructure = function laminaStructure(cube) {
    if (!ArrayBuffer.isView(cube) || Object.prototype.toString.call(cube) !== "[object Uint8Array]") {
      throw new TypeError("Expected a Uint8Array of CT voxels.");
    }
    if (cube.byteLength !== 128**3 || cube.length !== 128**3) {
      throw new RangeError("Expected exactly 128 × 128 × 128 voxels.");
    }
    // Same initial tensor as Lamina. A centred difference follows separable
    // [1,2,1] smoothing. The common scale cancels from the normalised gap.
    const mean = new Int16Array(128*60), dx = new Int16Array(128*60);
    const slices = new Int16Array(5*3*3600);
    let zz = 0, zy = 0, zx = 0, yy = 0, yx = 0, xx = 0;
    for (let z = 2; z <= 124; ++z) {
      for (let y = 2; y <= 124; ++y) {
        let p = (z*128+y)*128+4;
        for (let j = y*60, end = j+60; j < end; ++j, p += 2) {
          mean[j] = cube[p-1] + 2*cube[p] + cube[p+1];
          dx[j] = cube[p+2] - cube[p-2] + 2*(cube[p+1]-cube[p-1]);
        }
      }
      const current = (z%5)*10800;
      let h = current;
      for (let y = 4; y <= 122; y += 2) {
        for (let j = y*60, end = j+60; j < end; ++j, ++h) {
          slices[h] = mean[j-60] + 2*mean[j] + mean[j+60];
          slices[h+3600] = mean[j+120] - mean[j-120] + 2*(mean[j+60]-mean[j-60]);
          slices[h+7200] = dx[j-60] + 2*dx[j] + dx[j+60];
        }
      }
      if (z<6 || z%2) continue;
      const a=((z-4)%5)*10800, b=((z-3)%5)*10800;
      const c=((z-2)%5)*10800, d=((z-1)%5)*10800;
      for (let k=0; k<3600; ++k) {
        const gz=slices[current+k]-slices[a+k]+2*(slices[d+k]-slices[b+k]);
        const gy=slices[b+3600+k]+2*slices[c+3600+k]+slices[d+3600+k];
        const gx=slices[b+7200+k]+2*slices[c+7200+k]+slices[d+7200+k];
        zz+=gz*gz; zy+=gz*gy; zx+=gz*gx;
        yy+=gy*gy; yx+=gy*gx; xx+=gx*gx;
      }
    }
    const gap = separation(zz,zy,zx,yy,yx,xx);
    return { gap, low_structure: gap < threshold };
  };
})(globalThis);
