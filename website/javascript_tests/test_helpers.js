/*
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 * Helper functions
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 */

global.getEvents = (element) => {
  var elemEvents = $._data(element, "events");
  var allDocEvnts = $._data(document, "events");
  for (var evntType in allDocEvnts) {
    if (allDocEvnts.hasOwnProperty(evntType)) {
      var evts = allDocEvnts[evntType];
      for (var i = 0; i < evts.length; i++) {
        if ($(element).is(evts[i].selector)) {
          if (elemEvents == null) {
            elemEvents = {};
          }
          if (!elemEvents.hasOwnProperty(evntType)) {
            elemEvents[evntType] = [];
          }
          elemEvents[evntType].push(evts[i]);
        }
      }
    }
  }
  return elemEvents;
}

// Stand-ins for Django's /jsi18n/ catalogue (base.html loads it before the page scripts):
// English in, English out, with the same plural and interpolation rules.
global.gettext = (msgid) => msgid;
global.ngettext = (singular, plural, count) => (count == 1 ? singular : plural);
global.pgettext = (context, msgid) => msgid; // the widgets' scripts (dust sweep) use it
global.interpolate = (fmt, obj, named) =>
  named
    ? fmt.replace(/%\(\w+\)s/g, (match) => String(obj[match.slice(2, -2)]))
    : fmt.replace(/%s/g, () => String(obj.shift()));

require("../static/js/numbers.js"); // sets window.Numbers, as base.html does before the page scripts
require("../static/js/charttheme.js"); // sets window.ChartTheme, as address.html does

// base.html loads fiat.js before every page script; without `data-fiat` it answers USD.
require("../static/js/fiat.js"); // sets window.Fiat, which is the global
