// One photo: where to look and what the network says.
import { surest } from './evidence.js';
import { zooms, places } from './crop.js';
import { look } from './net.js';

const at = async (bitmap, windows) => look(await createImageBitmap(bitmap), windows);

/** The middle of the photo first; if nothing is there, the whole photo is searched. `spot` {x, y, side}: only there. */
export async function analyse(bitmap, spot) {
  const w = bitmap.width, h = bitmap.height;
  let windows = spot ? zooms(w, h, spot.x, spot.y, spot.side) : zooms(w, h), looks = await at(bitmap, windows);
  if (spot || !surest(looks).none) return { windows, looks };
  const W = places(w, h), b = surest(await at(bitmap, W));
  if (b.none) return { windows, looks };
  const [x, y, s] = W[b.i];
  windows = zooms(w, h, x + s / 2, y + s / 2, s);
  return { windows, looks: await at(bitmap, windows) };
}
