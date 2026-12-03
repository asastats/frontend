/**
 * @file Visible text through Django's `/jsi18n/` catalogue, English where it is not loaded (docs/logbook.md).
 *
 * Call `gettext` with a literal msgid: `scripts/i18n-strip.cjs` feeds the stripped
 * sources to `makemessages -d djangojs`, which only extracts literals.
 */

/** Values for the msgid's `%(name)s` placeholders. */
export type Params = Record<string, string | number>;

interface Catalogue {
  gettext?: (msgid: string) => string;
}

/**
 * Fill `%(name)s` placeholders, the format Django's own `interpolate` uses.
 *
 * @param text - Translated text.
 * @param params - Placeholder values; an unknown placeholder stays as it is.
 * @returns The filled text.
 */
export function fill(text: string, params?: Params): string {
  if (!params) {
    return text;
  }
  return text.replace(/%\((\w+)\)s/g, (match, key: string) =>
    Object.prototype.hasOwnProperty.call(params, key) ? String(params[key]) : match,
  );
}

/**
 * The reader's translation of `msgid`, or `msgid` itself without the catalogue.
 *
 * @param msgid - English text, a string literal.
 * @param params - Placeholder values.
 * @returns The text to show.
 */
export function gettext(msgid: string, params?: Params): string {
  const catalogue = globalThis as Catalogue;
  const text = typeof catalogue.gettext === "function" ? catalogue.gettext(msgid) : msgid;
  return fill(text, params);
}
