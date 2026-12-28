// Somebody opens a module whose tileset is in a hak that isn't here. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin } = atHand({ call, run, shot }, 'with_lost_hak');
  const out = {};
  await begin(process.argv[5], false, "/lostcity/.test($('notice')?.textContent)");
  const list = async (kind) => {
    await run(`document.querySelector('#kit [data-kit=${kind}]').click()`);
    await until(`document.querySelector('#kit [data-kit=${kind}][aria-pressed=true]') && !$('palette').hidden && $('palette').childElementCount`);
    await calm();
    return run("return [$('palette').querySelectorAll('.row').length, $('palette').innerText]");
  };
  out.creatures = (await list('creature'))[0];
  out.own = await run("return !document.getElementById('own').hidden");
  out.ground = await list('ground');
  await shot('with_lost_hak');
  out.buildings = await list('building');
  out.again = (await list('item'))[0];
  await run("document.getElementById('own').click()");
  await until("$('ask').open && document.querySelector('#ask form')?.elements.name");
  await run("document.querySelector('#ask form').elements.name.value = 'Lantern of the Deep'");
  await run("document.querySelector('#ask .answers .first').click()");
  await until("!$('ask').open && /Lantern of the Deep/.test($('undo').title)");
  await calm();
  out.after = await run("return [document.documentElement.dataset.held ?? '', document.querySelector('#undo').title]");
  return out;
});
