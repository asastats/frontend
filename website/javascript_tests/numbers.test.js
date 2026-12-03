/**
 * @jest-environment jsdom
 */
// numbers.js is loaded by test_helpers.js; each test sets the page language and
// the catalogue's separators, then asks for a fresh formatter.

describe("Numbers", () => {
  afterEach(() => {
    document.documentElement.removeAttribute("lang");
    delete window.django;
  });

  test("formats in English without a language or a catalogue", () => {
    expect(window.Numbers.format(1234567.891, { maximumFractionDigits: 2 })).toBe("1,234,567.89");
  });

  test("uses the page language and Django's separators for it", () => {
    document.documentElement.setAttribute("lang", "de");
    window.django = { get_format: (name) => ({ THOUSAND_SEPARATOR: ".", DECIMAL_SEPARATOR: "," })[name] };
    expect(window.Numbers.format(1234.5, { minimumFractionDigits: 2, maximumFractionDigits: 2 })).toBe("1.234,50");
  });

  test("puts Django's group separator where Intl has its own", () => {
    document.documentElement.setAttribute("lang", "fr");
    window.django = { get_format: (name) => ({ THOUSAND_SEPARATOR: " ", DECIMAL_SEPARATOR: "," })[name] };
    expect(window.Numbers.format(1234567, { maximumFractionDigits: 0 })).toBe("1 234 567");
  });

  test("accepts Django's language codes", () => {
    document.documentElement.setAttribute("lang", "zh-hans");
    expect(window.Numbers.locale()).toBe("zh-Hans");
  });

  test("falls back to English for a code Intl refuses", () => {
    document.documentElement.setAttribute("lang", "not a language");
    expect(window.Numbers.locale()).toBe("en");
  });
});
