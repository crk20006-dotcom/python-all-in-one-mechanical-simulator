// Run only on trusted, locally generated replays. Exercise controls without a display.
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const test = require('node:test');
const {join} = require('node:path');

const files = process.argv.slice(2);
if (!files.length) files.push(join(__dirname, '../examples/spring.html'));
for (const file of files) test(file, () => {
  const page = readFileSync(file, 'utf8');
  const elements = {};
  for (const match of page.matchAll(/ id="(\w+)"/g)) {
    elements[match[1]] = { setAttribute(k, v) {
      assert.doesNotMatch(String(v), /NaN|undefined|Infinity/);
      this[k] = v;
    }};
  }
  const max = Number(page.match(/id="seek"[^>]*max="(\d+)"/)[1]);
  elements.speed.value = '1';
  let next;
  const ui = {
    document:{getElementById:id=>elements[id]},
    performance:{now:()=>0},
    requestAnimationFrame:fn=>{ next=fn; return 1 },
    cancelAnimationFrame:()=>{next=null}
  };
  vm.runInNewContext(page.split('<script>')[1].split('</script>')[0], ui, {timeout:2000});
  const {seek, play, t, reset, mass} = elements;
  assert.equal(t.textContent, '0.000 s');
  for (let i=0;i<=max;i++) {
    seek.value = String(i);
    seek.oninput();
    assert.ok(mass.cx>=0 && mass.cx<=480 && mass.cy>=0 && mass.cy<=224);
  }
  play.onclick();
  next(500);
  assert.equal(t.textContent,'0.500 s');
  play.onclick();
  assert.equal(next,null);
  reset.onclick();
  elements.speed.value = '0.5';
  play.onclick();
  next(500);
  assert.equal(t.textContent,'0.250 s');
  next(200000);
  assert.equal(seek.value,max);
  assert.equal(play.textContent,'Play');
  reset.onclick();
  assert.equal(seek.value,0);
});
