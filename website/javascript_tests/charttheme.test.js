/**
 * @jest-environment jsdom
 */

const Theme = window.ChartTheme;

/** The theme under test: what each custom property resolves to. */
let theme;
let scheme;

/* jsdom resolves no var(), so the probe's own declaration is looked up here. */
beforeEach(() => {
  theme = {
    "--color-base-100": "rgb(1, 1, 1)",
    "--color-base-300": "rgb(3, 3, 3)",
    "--color-base-content": "rgb(9, 9, 9)",
    "--c-balance": "rgb(10, 0, 0)",
    "--c-staked": "rgb(20, 0, 0)",
    "--c-defi": "rgb(40, 0, 0)",
  };
  jest.spyOn(window, "getComputedStyle").mockImplementation((element) => {
    const name = /var\((--[\w-]+)/.exec(element.style.color);
    return { color: name ? theme[name[1]] : element.style.color };
  });
  scheme = { addEventListener: jest.fn() };
  window.matchMedia = jest.fn(() => scheme);
  window.Chart = { defaults: { set: jest.fn() }, instances: {} };
  document.body.innerHTML = '<div class="charts"></div>';
});

afterEach(() => {
  jest.restoreAllMocks();
  document.documentElement.removeAttribute("data-theme");
});

/** A drawn chart, as Chart.js keeps it in `Chart.instances`. */
function drawn(id, datasets) {
  const chart = { canvas: { id: id, isConnected: true }, data: { datasets: datasets }, options: {}, update: jest.fn() };
  window.Chart.instances[id] = chart;
  return chart;
}

describe("color", () => {
  it("resolves a custom property inside the charts, where theirs are declared", () => {
    const append = jest.spyOn(document.querySelector(".charts"), "appendChild");
    expect(Theme.color("var(--c-balance)")).toBe("rgb(10, 0, 0)");
    expect(append).toHaveBeenCalledTimes(1);
    expect(document.querySelectorAll("span")).toHaveLength(0);
  });

  it("falls back to the page when it has no charts", () => {
    document.body.innerHTML = "";
    expect(Theme.color("var(--color-base-100)")).toBe("rgb(1, 1, 1)");
    expect(document.querySelectorAll("span")).toHaveLength(0);
  });
});

describe("data", () => {
  it("gives a pie's category colours the theme's values", () => {
    const payload = { datasets: [{ backgroundColor: ["#005a34", "#00c896", "#ababab"] }] };
    expect(Theme.data("ratiochart", payload).datasets[0].backgroundColor)
      .toEqual(["rgb(10, 0, 0)", "rgb(20, 0, 0)", "rgb(40, 0, 0)"]);
  });

  it("gives each dataset of the bar chart its category's colour", () => {
    const payload = { datasets: [{ backgroundColor: "#005a34" }, { backgroundColor: "#00c896" }] };
    expect(Theme.data("distchart", payload).datasets.map((set) => set.backgroundColor))
      .toEqual(["rgb(10, 0, 0)", "rgb(20, 0, 0)"]);
  });

  it("leaves a colour that is no category alone", () => {
    const payload = { datasets: [{ backgroundColor: ["#123456"] }] };
    expect(Theme.data("ratiochartfloor", payload).datasets[0].backgroundColor).toEqual(["#123456"]);
  });

  it("leaves the asset and NFT charts alone, where #ababab is Others", () => {
    const payload = { datasets: [{ backgroundColor: ["#ababab"] }] };
    expect(Theme.data("asachart", payload)).toBe(payload);
    expect(payload.datasets[0].backgroundColor).toEqual(["#ababab"]);
  });
});

describe("follow", () => {
  it("hands Chart.js the theme's text, line and card colours", () => {
    Theme.follow({});
    expect(window.Chart.defaults.set).toHaveBeenCalledWith({
      color: "rgb(9, 9, 9)",
      borderColor: "rgb(3, 3, 3)",
      elements: { arc: { borderColor: "rgb(1, 1, 1)", hoverBorderColor: "rgb(1, 1, 1)" } },
    });
  });

  it("repaints every chart after the reader picks another theme", async () => {
    const payloads = { ratiochart: { datasets: [{ backgroundColor: ["#005a34"] }] } };
    const pie = drawn("id-ratiochart", [{ backgroundColor: ["rgb(10, 0, 0)"] }]);
    const wallets = drawn("", [{ backgroundColor: ["red"] }]);
    Theme.follow(payloads);
    theme["--c-balance"] = "rgb(77, 0, 0)";
    document.documentElement.setAttribute("data-theme", "mocha");
    await Promise.resolve();

    expect(pie.data.datasets[0].backgroundColor).toEqual(["rgb(77, 0, 0)"]);
    expect(pie.update).toHaveBeenCalledWith();
    expect(wallets.data.datasets[0].backgroundColor).toEqual(["red"]);
    expect(wallets.update).toHaveBeenCalledWith();
    expect(payloads.ratiochart.datasets[0].backgroundColor).toEqual(["#005a34"]);
  });

  it("leaves out a chart that is no longer on the page", () => {
    const old = drawn("id-distchart", [{ backgroundColor: "red" }, { backgroundColor: "blue" }]);
    old.canvas.isConnected = false;
    Theme.follow({ distchart: { datasets: [{ backgroundColor: "#005a34" }] } });
    scheme.addEventListener.mock.calls[0][1]();
    expect(old.update).not.toHaveBeenCalled();
  });

  it("repaints the axes, which keep a copy of the defaults", () => {
    const bar = drawn("id-distchart", []);
    const old = () => ({ color: "old" });
    bar.options.scales = { x: { ticks: old(), grid: old(), border: old() }, y: { ticks: old(), grid: old(), border: old(), title: old() } };
    window.Chart.defaults.set = (values) => Object.assign(window.Chart.defaults, values);
    Theme.follow({});
    scheme.addEventListener.mock.calls[0][1]();
    const line = { color: "rgb(3, 3, 3)" };
    expect(bar.options.scales.x).toEqual({ ticks: { color: "rgb(9, 9, 9)" }, grid: line, border: line });
    expect(bar.options.scales.y.title).toEqual({ color: "rgb(9, 9, 9)" });
  });

  it("repaints when the device changes between light and dark", () => {
    const pie = drawn("id-ratiochart", [{ backgroundColor: ["rgb(10, 0, 0)"] }]);
    Theme.follow({});
    expect(window.matchMedia).toHaveBeenCalledWith("(prefers-color-scheme: dark)");
    const [event, listener] = scheme.addEventListener.mock.calls[0];
    expect(event).toBe("change");
    listener();
    expect(pie.update).toHaveBeenCalledWith();
  });
});
