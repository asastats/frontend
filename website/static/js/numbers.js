/**
 * Numbers in the reader's format: the page's language (`<html lang>`), with
 * Django's separators for it, so a script-made figure reads like a server-made
 * one and `display.js` (shorten, mask) can parse both. base.html loads this
 * right after /jsi18n/; page scripts read window.Numbers.
 */
(function () {
  "use strict";

  /** @returns {string} the page's language, as Intl wants it. */
  function locale() {
    var lang = document.documentElement.getAttribute("lang") || "en";
    try {
      return Intl.getCanonicalLocales(lang)[0];
    } catch (error) {
      return "en";
    }
  }

  /**
   * @param {string} name - a Django format name.
   * @param {string} fallback - the English value, without the catalogue.
   * @returns {string}
   */
  function djangoFormat(name, fallback) {
    var get = window.django && window.django.get_format;
    var value = get ? get(name) : null;
    return typeof value === "string" && value !== name ? value : fallback;
  }

  var cache = {};

  /**
   * An Intl.NumberFormat look-alike: `format(value)` in the reader's format.
   * @param {Object} [options] - Intl.NumberFormat options.
   * @returns {{format: function(number): string}}
   */
  function formatter(options) {
    var key = locale() + JSON.stringify(options || {});
    if (cache[key]) return cache[key];
    var intl = new Intl.NumberFormat(locale(), options);
    var group = djangoFormat("THOUSAND_SEPARATOR", ",");
    var decimal = djangoFormat("DECIMAL_SEPARATOR", ".");
    cache[key] = {
      format: function (value) {
        return intl
          .formatToParts(value)
          .map(function (part) {
            if (part.type === "group") return group;
            if (part.type === "decimal") return decimal;
            return part.value;
          })
          .join("");
      },
    };
    return cache[key];
  }

  window.Numbers = {
    locale: locale,
    formatter: formatter,
    /**
     * @param {number} value
     * @param {Object} [options] - Intl.NumberFormat options.
     * @returns {string}
     */
    format: function (value, options) {
      return formatter(options).format(value);
    },
  };
})();
