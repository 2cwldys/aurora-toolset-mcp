// Ada's face is changed with sliders in the window of our toolset: she is seen while one pulls, she turns, somebody else can be the beginning, and only "Keep it" changes the module. With "phone" the same with
// fingers on a phone that is held upright. In the browser that this computer has. node with_slides.mjs BROWSER FOLDER PICTURES URL [phone], see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';

const ADA = 'thing:hall/creature/0';
drive(async ({ call, run, shot }) => {
  const phone = process.argv[6] === 'phone', name = phone ? 'with_slides_phone' : 'with_slides';
  const hand = atHand({ call, run, shot }, name), { until, calm, worked, opens, mouse, begin } = hand;
  const { fingers, tap, opened, button, measured, pages, to } = withFingers({ call, run, shot }, hand, name);
  const press = phone ? button : async (words, where = '#ask') => run(`[...document.querySelectorAll('${where} button')].find((one) => one.innerText === ${JSON.stringify(words)}).click()`);
  const undo = () => run("return $('undo').disabled ? '' : $('undo').title");
  /** What is seen of her, as a number: another look is another number */
  const look = () => run(`const from = document.querySelector('#ask .seenso canvas'), to = new OffscreenCanvas(64, 64).getContext('2d'); to.drawImage(from, 0, 0, 64, 64);
    return to.getImageData(0, 0, 64, 64).data.reduce((all, one, n) => (all * 31 + one * (n % 7 + 1)) % 1000000007, 7);`);
  /** Until she is seen like that. What the window says instead went wrong, and nobody tries it again: so that is told at once */
  const drawn = (of) => until(`(() => {
    const said = document.querySelector('#ask .hint')?.innerText ?? '';
    if ($('ask').open && said && !/^(One moment|Pull at)/.test(said)) throw new Error('The sliders say: ' + said);
    return $('ask').open && document.querySelector('#ask .seenso canvas') && document.querySelector('#ask .seenso').dataset.of.includes(${JSON.stringify(of)}) && said.startsWith('Pull at');
  })()`);
  const pull = async (slider, value) => { await run(`const one = document.querySelector('#ask [name="${slider}"]'); one.value = ${value}; one.dispatchEvent(new Event('input'));`); await drawn(`"${slider}",${value}`); };
  const stands = () => run("return Object.fromEntries([...document.querySelectorAll('#ask [type=range]')].map((one) => [one.name, Number(one.value)]))");
  const open = async () => { await press('Shape the face', '#right'); await drawn('['); };
  const out = { looks: {} };

  await begin(process.argv[5], phone);
  if (phone) await to('left');
  if (!await run(`return Boolean(document.querySelector('#tree [data-key="${ADA}"]'))`)) await run("document.querySelector('#tree [data-key=\"in:hall/creature\"]').click()");
  if (phone) {
    await until(`document.querySelector('#tree [data-key="${ADA}"]')`);
    await opened(ADA);
    await to('right');
  } else await opens(ADA);
  await open();
  out.title = await run("return $('ask').querySelector('h2').innerText");
  out.parts = await run("return [...document.querySelectorAll('#ask .sliders fieldset')].map((one) => [one.querySelector('legend').innerText, one.querySelectorAll('[type=range]').length])");
  out.first = await stands();
  out.looks.first = await look();
  if (phone) await measured('first'); else await shot(`${name}_1`);
  await pull('jaw', 70);
  await pull('nose', -40);
  out.said = await run("return [...document.querySelectorAll('#ask output')].map((one) => one.value).filter((one) => ['+70', '-40'].includes(one))");
  out.looks.pulled = await look();
  if (phone) await measured('pulled'); else await shot(`${name}_2`);
  const [x, y] = await run("const { left, top, width, height } = document.querySelector('#ask .seenso').getBoundingClientRect(); return [Math.round(left + width / 2), Math.round(top + height / 2)]");
  if (phone) { await fingers('touchStart', [x, y]); for (const by of [15, 30, 45, 60, 75, 90, 90]) { await fingers('touchMove', [x + by, y]); await sleep(60); } await fingers('touchEnd'); } // quicker than any finger, and the browser takes the next tap for a part of it
  else { await mouse('mousePressed', [x, y]); for (const by of [30, 60, 90]) await mouse('mouseMoved', [x + by, y], { buttons: 1 }); await mouse('mouseReleased', [x + 90, y]); }
  await sleep(100);
  out.looks.turned = await look();
  await run("for (const one of document.querySelectorAll('#ask [type=range]')) { one.value = one.max; one.dispatchEvent(new Event('input')); }"); // all of them: that is a long request
  await drawn('"dark",');
  out.looks.all = await look();
  await press('As it was');
  await until("document.querySelector('#ask .seenso').dataset.of.length < 8");
  out.back = await stands();
  const before = await run("return document.querySelector('#ask .seenso').dataset.of");
  await press('Another person');
  await until(`document.querySelector('#ask .seenso').dataset.of !== ${JSON.stringify(before)}`); // the engine is asked for them first, and meanwhile the one before is still there
  await drawn('[');
  out.looks.other = await look();
  await press('Not now');
  out.left = [await run("return $('ask').open"), await undo()];

  await open();
  await pull('jaw', 70);
  await worked(() => press('Keep it'));
  out.kept = [await undo(), await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''")];
  await shot(`${name}_3`);
  out.told = await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''");
  if (phone && out.told) { await tap('#notice'); await until("!$('notice').classList.contains('on')"); } // it lies over the button
  await open();
  out.again = await stands();
  await press('Not now');
  return { ...out, pages };
});
