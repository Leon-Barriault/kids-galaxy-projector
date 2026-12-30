import { h } from './dom.js';

/** The provinces, as the room names them. Each one has its own holidays. */
const NAMES = {
  'ca-qc': 'regionQuebec',
  'ca-on': 'regionOntario',
  'ca-ab': 'regionAlberta',
  'ca-bc': 'regionBritishColumbia',
  'ca-sk': 'regionSaskatchewan',
  'ca-nb': 'regionNewBrunswick',
  'ca-other': 'regionOther',
};

/**
 * The list of the provinces, for the first setup and for the page of the managers.
 *
 * @param {import('./messages.js').Words} words
 * @param {{ id: string, chosen?: string, choose: (region: string) => void }} parts
 */
export function provinceList(words, { id, chosen, choose }) {
  const list = /** @type {HTMLSelectElement} */ (
    h(
      'select',
      { id, onchange: () => choose(list.value) },
      ...Object.entries(NAMES).map(([region, name]) =>
        h('option', { value: region, selected: region === chosen }, words.say(name)),
      ),
    )
  );
  return list;
}
