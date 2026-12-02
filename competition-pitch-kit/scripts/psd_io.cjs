// Use raw RGBA so writing and checking Photoshop layers needs no GUI or canvas.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const psd = require('../vendor/ag-psd/ag-psd.cjs');

psd.initializeCanvas(
  () => { throw new Error('Only 8-bit RGBA image buffers are supported'); },
  (width, height) => ({ width, height, data: new Uint8ClampedArray(width * height * 4) })
);

function inventory(items, list = [], prefix = '') {
  for (const item of items || []) {
    const name = prefix + item.name;
    const entry = { name, kind: item.children ? 'group' : item.text ? 'text' : 'pixels' };
    list.push(entry);
    if (item.children) inventory(item.children, list, name + '/');
  }
  return list;
}

function inspect(input) {
  const doc = psd.readPsd(fs.readFileSync(input), {
    skipLayerImageData: true, skipCompositeImageData: true, skipThumbnail: true
  });
  const layers = inventory(doc.children);
  console.log(JSON.stringify({
    width: doc.width, height: doc.height, ppi: doc.imageResources?.resolutionInfo?.horizontalResolution,
    groups: layers.filter(x => x.kind === 'group').length,
    textLayers: layers.filter(x => x.kind === 'text').length,
    pixelLayers: layers.filter(x => x.kind === 'pixels').length, layers
  }, null, 2));
}

function write(specFile, dest) {
  const base = path.dirname(specFile);
  const spec = JSON.parse(fs.readFileSync(specFile, 'utf8'));
  function pixels(item) {
    const data = fs.readFileSync(path.join(base, item.raw));
    assert.equal(data.length, item.width * item.height * 4);
    return { width: item.width, height: item.height, data };
  }
  function layer(item) {
    const result = { name: item.name, hidden: Boolean(item.hidden) };
    if (item.children) {
      result.children = item.children.map(layer);
    } else {
      result.left = item.left;
      result.top = item.top;
      result.imageData = pixels(item);
      if (item.text) result.text = item.text;
    }
    return result;
  }
  const resolutionInfo = {
    horizontalResolution: spec.ppi, verticalResolution: spec.ppi,
    horizontalResolutionUnit: 'PPI', verticalResolutionUnit: 'PPI', widthUnit: 'Inches', heightUnit: 'Inches'
  };
  const content = {
    width: spec.width, height: spec.height, imageData: pixels(spec),
    imageResources: { resolutionInfo }, children: spec.layers.map(layer)
  };
  fs.writeFileSync(dest, psd.writePsdUint8Array(content, { noBackground: true }), { flag: 'wx' });
  // Check individual saved layers and their order, not just the flattened preview.
  const saved = psd.readPsd(fs.readFileSync(dest), {
    useImageData: true, skipThumbnail: true, skipCompositeImageData: true
  });
  assert.equal(saved.width, content.width);
  assert.equal(saved.height, content.height);
  assert.ok(Math.abs(saved.imageResources.resolutionInfo.horizontalResolution - spec.ppi) < 0.001);
  function verify(actual, expected) {
    assert.equal(actual.length, expected.length);
    actual.forEach((a, i) => {
      const b = expected[i];
      assert.equal(a.name, b.name);
      assert.equal(Boolean(a.hidden), b.hidden);
      if (b.children) {
        verify(a.children, b.children);
        return;
      }
      assert.equal(a.left, b.left);
      assert.equal(a.top, b.top);
      assert.equal(a.imageData.width, b.imageData.width);
      assert.equal(a.imageData.height, b.imageData.height);
      assert.ok(Buffer.from(a.imageData.data).equals(b.imageData.data), b.name + ' RGBA mismatch');
      assert.equal(a.text?.text, b.text?.text);
      if (b.text) {
        assert.equal(a.text.style.font.name, b.text.style.font.name);
        assert.deepEqual(a.text.transform, b.text.transform);
      }
    });
  }
  verify(saved.children, content.children);
  console.log('PSD layer pixels, positions, visibility, names and native text verified.');
}

const [mode, input, output] = process.argv.slice(2);
if (mode === 'inspect' && input) inspect(input);
else if (mode === 'write' && input && output) write(input, output);
else throw new Error('Usage: node psd_io.cjs inspect FILE.psd | write PREPARED.json OUT.psd');
