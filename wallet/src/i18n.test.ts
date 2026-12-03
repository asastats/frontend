import { fill, gettext } from "./i18n";

describe("gettext", () => {
  afterEach(() => {
    delete (globalThis as any).gettext;
  });

  it("returns the English text without the catalogue", () => {
    expect(gettext("Not now")).toBe("Not now");
  });

  it("returns the catalogue's translation when /jsi18n/ is loaded", () => {
    (globalThis as any).gettext = (msgid: string) => (msgid === "Not now" ? "Ne sada" : msgid);
    expect(gettext("Not now")).toBe("Ne sada");
  });

  it("fills placeholders after translating", () => {
    (globalThis as any).gettext = () => "Otvori %(wallet)s i potpiši poruku.";
    expect(gettext("Open %(wallet)s and sign the message.", { wallet: "Pera" })).toBe(
      "Otvori Pera i potpiši poruku.",
    );
  });

  it("ignores a catalogue global that is not a function", () => {
    (globalThis as any).gettext = "not loaded";
    expect(gettext("Option %(index)s", { index: 2 })).toBe("Option 2");
  });
});

describe("fill", () => {
  it("leaves the text alone without params", () => {
    expect(fill("100%(x)s")).toBe("100%(x)s");
  });

  it("keeps a placeholder it has no value for", () => {
    expect(fill("%(a)s and %(b)s", { a: 1 })).toBe("1 and %(b)s");
  });

  it("does not read inherited properties", () => {
    expect(fill("%(toString)s", {})).toBe("%(toString)s");
  });
});
