// Where a door or a trigger leads: somebody chooses the other side from a list, and both lead to each other then. Which tags that takes the engine knows, see aurora_mcp/leadsto.py
import { read } from './small.js';

/** pick(field, chosen): the list with a search. does(tool, given, hand): one step in the module */
export async function joins(key, title, pick, does) {
  const its = key.replace(/^thing:/, '');
  const { rows, now } = await read('choices', `ways from ${its}`);
  await pick({ rows, now, bare: true, title: `Where does ${title} lead?` }, async (other) => {
    if (other === now) return;
    const { steps, says } = await read('choices', `join ${its} with ${other}`);
    await does('do_steps', { steps }, says);
  });
}
