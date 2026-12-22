/**
 * @file website's browser side logic address page functions
 * See logbook: why lastRefreshAt armed at Date.now(), why wireFetchedItems exists,
 * why restoreDisplayChoices exists, why setCurrency/setTotalNoNft return early
 * for dynamic-page, why timerIncrement uses elapsed time, why noteActivity no
 * longer resets clock, why refreshOnReturn asks "since last refresh"
 * @author Ivica Paleka
 */

/** How long after the last refresh the next one is due, in ms. */
var REFRESH_AFTER_MS = 60000;
/** How still the reader has to be before a due refresh actually fires, in ms. */
var SETTLE_MS = 2000;
/** When the page last reloaded itself, as a timestamp. Armed at Date.now() (). */
var lastRefreshAt = Date.now();
/** When the reader last did anything, as a timestamp. */
var lastActivityAt = 0;
var chartDatasets = {};
/** What htmx swaps since the last pass replaced or filled; null until one is seen. */
var swappedRoots = null;


/**
 * Call main function upon finished document loading
 *
 */
$(mainAddress);
// Now, not on load: the toolbar's load-time swap can land first. Capture phase,
// so the targets are read before any after:swap listener runs.
document.addEventListener("htmx:before:swap", noteSwapped, true);


/*
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 * SECTION: Initialization
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 */

/**
 * Select all NFT images elements and call defer function on them.
 * @function initAddress
 *
 */
function initAddress() {
  deferImages(document.getElementsByClassName('nft'));
  lastRefreshAt = Date.now();
  checkOpened("asa");
  checkOpened("nft");
  wireFetchedItems();
}


/**
 * Defer the images in content htmx swapped in after page load.
 * See logbook: why wireFetchedItems exists (deferred NFT images from htmx swaps).
 * @function wireFetchedItems
 */
function wireFetchedItems() {
  document.body.addEventListener("htmx:after:swap", function (event) {
    var target = event && event.target;
    if (!target || !target.getElementsByClassName) {
      return;
    }
    deferImages(target.getElementsByClassName('nft'));
    // Opening fetches the items after `showTimes` ran; dynamic.js fills its own.
    if (!document.querySelector(".dynamic-page")) {
      fillEpochs($(target));
    }
    restoreDisplayChoices();
    repaintClassicLive();
  });
}


/**
 * Return `algo` in the reader's fiat, `price` being the header's ALGO per USD.
 * @param {Number|String} algo
 * @param {Number|String} price
 * @returns {Number}
 */
function algoToFiat(algo, price) {
  return parseFloat(algo) / parseFloat(price) * Fiat.rate();
}


/**
 * Return the unit shown for the `cur` choice: "ALGO" or the reader's fiat.
 * @param {String} code
 * @returns {String}
 */
function currencyLabel(code) {
  return Fiat.isFiatSide(code) ? Fiat.code() : "ALGO";
}


/**
 * Remember what an htmx swap is about to replace or fill.
 * See logbook: address.js scoped currency pass.
 * @function noteSwapped
 * @param {CustomEvent} event htmx's `htmx:before:swap`, carrying `detail.tasks`
 */
function noteSwapped(event) {
  var tasks = (event.detail && event.detail.tasks) || [];
  swappedRoots = swappedRoots || [];
  tasks.forEach(function (task) {
    if (task && task.target) {
      swappedRoots.push({ element: task.target, id: task.target.id });
    }
  });
}


/**
 * The swapped elements now in the document, and forget them.
 * @function takeSwappedRoots
 * @returns {Element[]|null} the elements ([] when a pass already took them), or
 *   null for the whole page: no swap noted yet, or one cannot be found again
 */
function takeSwappedRoots() {
  var noted = swappedRoots;
  if (noted === null) return null;
  swappedRoots = [];
  var roots = [];
  for (var index = 0; index < noted.length; index++) {
    var element = noted[index].element;
    if (!element.isConnected) {
      // outerHTML and out-of-band swaps replace the node: read the new one.
      element = noted[index].id ? document.getElementById(noted[index].id) : null;
      if (!element) return null;
    }
    roots.push(element);
  }
  return roots;
}


/**
 * Put the reader's currency and total mode back after a swap replaced them.
 * See logbook: why restoreDisplayChoices exists (live poll reverts choices),
 * and address.js scoped currency pass (only the swapped fragments).
 * @function restoreDisplayChoices
 */
function restoreDisplayChoices() {
  var roots = takeSwappedRoots();
  if (roots && roots.length === 0) return;
  var code = localStorage.getItem('cur') || 'ALGO';
  var nonft = localStorage.getItem('totalnonft') || '';
  if (!setCurrency(code, roots)) return;
  if (nonft) {
    setTotalNoNft(nonft);
  }
}


/**
 * The elements matching `selector` in `roots` (themselves included), or the page.
 * @function within
 * @param {Element[]|null|undefined} roots
 * @param {String} selector
 * @returns {jQuery}
 */
function within(roots, selector) {
  if (!roots) return $(selector);
  var found = [];
  roots.forEach(function (root) {
    if (root.matches && root.matches(selector)) found.push(root);
    found.push.apply(found, root.querySelectorAll(selector));
  });
  return $(found);
}


/**
 * Assign window onload method to initIndex function.
 * That function will be triggered after all the page content has been already loaded.
 *
 */
window.onload = initAddress;


/**
 * Main function
 * See logbook: why toggle on details not summary, why .tdist scoped to exclude dynamic-page,
 * why scroll wheel touchmove all call noteActivity
 * @function mainAddress
 */
function mainAddress() {
  // The accordions are native <details> elements now, and the tooltips are
  // CSS-only, so there is nothing left to initialise here: no
  // `.collapsible()`, no `.tooltip()`, and no Materialize on this page at all.
  // Sections open and close without JavaScript, which also means they keep
  // working if this script fails to load.
  // `toggle` fires on the <details>, not on its <summary>, and it fires for
  // keyboard and programmatic opens too -- which a click handler on the
  // header would miss.
  $("#id-cons").on("toggle", onConsolidatedClick);
  $(".floor").find("input[type=checkbox]").on("change", toggleNftFloor);
  $(".switch").find("input[type=checkbox]").on("change", toggleCurrency);
  $(".refresh").find("input[type=checkbox]").on("change", toggleRefresh);
  $(".totalnonft").find("input[type=checkbox]").on("change", toggleTotalNoNft);
  $(".price").on("click", togglePrice);
  $(".unitprice").on("click", toggleUnitPrice);
  // See logbook: why .tdist scoped to exclude dynamic-page (fights with dynamic.js)
  $(".tdist").not(".dynamic-page .tdist").on("click", toggleDist);
  $(window).on("scroll", toggleScrollToTopButton);
  $("#scroll-to-top").on("click", scrollToTop);
  toggleScrollToTopButton();
  populateDistChart();
  populatePieCharts();
  setCurrency(localStorage.getItem('cur') || 'ALGO');
  setRefresh(localStorage.getItem('refresh') || '');
  setTotalNoNft(localStorage.getItem('totalnonft') || '');
  setNftFloor(localStorage.getItem('nftfloor') || '');
  checkConsolidated(localStorage.getItem('cons') || '');
  $("#filter").on("keypress", filterChange);
  $(".nft.item-header").on("click", showTimes);
  $(".token.item-header").on("click", showExpiry);
  $(".nfticon").on("mouseover", nftShowTooltip);
  // See logbook: why click dismisses preview (Materialize tooltip behavior)
  $(".nfticon").on("mouseleave", nftHideTooltip);
  $(".nfticon").on("click", nftHideTooltip);
  setInterval(timerIncrement, 1000);
  $(this).mousemove(noteActivity);
  $(this).keypress(noteActivity);
  // See logbook: why scroll wheel touchmove all call noteActivity (scroll not reported by mousemove)
  $(this).on('scroll wheel touchmove', noteActivity);
  document.addEventListener('visibilitychange', refreshOnReturn);
}


/*
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 * SECTION: Helper functions
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 */

/**
 * Assign src attribute from element's dataset src attribute.
 * This is done after all the page content has been already loaded.
 * Automatically handles 404 fallbacks for missing CDN images.
 * @function deferImages
 *
 * @param {Array.<object>} images Array of image elements
 *
 */
function deferImages(images) {
  for (var i = 0; i < images.length; i++) {
    var img = images[i];
    var dataSrc = img.getAttribute("data-src");

    if (dataSrc) {
      // Attach the error handler for large NFTs BEFORE setting the new source
      img.onerror = function () {
        this.onerror = null; // Prevent infinite loop if the fallback is missing
        this.src = 'https://cdn.asastats.com/thumbnails/nft.png';
      };

      // Trigger the actual image load
      img.setAttribute("src", dataSrc);
    }
  }
}


/**
 * Return true if provided element in inside visible area
 *
 * @param {jQuery} element
 */
function isNotVisible(element) {
  // element's distance form the top of the window
  var offset = element.offsetTop;
  // current vertical position of the scroll bar as starting position
  var visible_area_start = $(window).scrollTop();
  // set ending position
  var visible_area_end = visible_area_start + window.innerHeight;
  // check if offset is not inside calculated boundary
  if (offset < visible_area_start || offset > visible_area_end)
    return true;
  return false;
}


/**
 * Return true if provided item is inside output array
 *
 * @param {Number} item
 * @param {Array.Number} array
 */
function isItemInArray(item, array) {
  if (typeof item === "undefined")
    return true;

  for (var i = 0; i < array.length; i++) {
    if (array[i] === item) {
      return true;
    }
  }
  return false;
}


/**
 * Return array of list items that contain provided text
 *
 * @param {String} text
 */
function getNodesThatContain(text) {
  var ids = [];
  // var items = [];
  var textNodes = $(".fitem").find(":not(iframe, script, style)")
    .contents().filter(
      function () {
        return this.nodeType == 3
          && this.textContent.toLowerCase().indexOf(text.toLowerCase()) > -1;
      });

  textNodes.parent().each(function (index) {
    var item = $(this).parents('.fitem');
    if (!(isItemInArray(item.attr("id"), ids))) {
      ids.push(item.attr("id"));
      // items.push(item);
    }
  });
  // return items;
  return ids;
}


/**
 * Show items found in all provided arrays
 *
 * @param {Array.Number} matches
 */
function showMatchedNodes(matches) {
  $(".section-list").hide();
  $(".fitem").hide();
  $(".nfticon").hide();
  if (matches.length === 0)
    return false;

  var common = matches.shift().filter(function (v) {
    return matches.every(function (a) {
      return a.indexOf(v) !== -1;
    });
  });

  common.forEach(function (id, index) {
    $("#" + id).show();
    $("#" + id).parents(".fitem").show();
    $("#" + id).parents(".section-list").show();
    $("#" + id).parents(".section-list").find(".nfticon").each(function (idx) {
      if ($(this).attr("id") === "t" + id)
        $(this).show();
    });
  });
}


/**
 * Change visibility of all accordions based on text entered
 *
 * @param {jQuery} evt
 */
function filterChange(evt) {
  var keys = [13, 32, 44, 108, 188];
  if (keys.indexOf(evt.keyCode) > -1) {
    var filter = $("#filter").val();
    // See logbook: why the fold controls hide while filtering, and why the
    // reset clears inline display instead of calling .show() (keeps the fold).
    var controls = $("[data-show-more]").parent();
    if (filter == "") {
      $(".fitem, .section-list, .nfticon").css("display", "");
      controls.css("display", "");
    } else {
      controls.hide();
      var matches = [];
      var array = filter.split(" ");
      if (filter.split(",").length > array.length)
        array = filter.split(",");
      for (var i = 0; i < array.length; i++) {
        matches[i] = getNodesThatContain(array[i]);
      }
      showMatchedNodes(matches);
    }
  }
}


/**
 * Toggles the visibility of the scroll-to-top button based on window scroll position.
 * @function toggleScrollToTopButton
 */
function toggleScrollToTopButton() {
  var scrollBtn = document.getElementById("scroll-to-top");
  if (!scrollBtn) return;

  // Check if scrolled more than 300 pixels
  if (window.scrollY > 300) {
    scrollBtn.classList.add("visible");
  } else {
    scrollBtn.classList.remove("visible");
  }
}


/**
 * Smoothly scrolls the window to the top.
 * @function scrollToTop
 * @param {Event} e - The triggered event object
 */
function scrollToTop(e) {
  if (e && e.preventDefault) {
    e.preventDefault();
  }
  window.scrollTo({top: 0, behavior: "smooth"});
}


/**
 * Parse JSON script with provided name.
 * @function parseJsonScript
 *
 * @param {String} script Name of JSON script to parse from DOM
 *
 * @returns {Object}
 */
function parseJsonScript(script) {
  if (script == "ratiochartfloor") {
    var data = JSON.parse(document.getElementById("consolidated").textContent);
    var total = 0;
    var percentages = [];
    for (var i = 0; i < data.length; i++) {
      total += parseFloat(data[i]);
    }
    for (var i = 0; i < data.length; i++) {
      percentages.push((100 * parseFloat(data[i]) / total).toString());
    }
    chartDatasets[script] = JSON.parse(document.getElementById("ratiochart").textContent);
    chartDatasets[script].datasets[0].data = percentages;
  } else {
    chartDatasets[script] = JSON.parse(document.getElementById(script).textContent);
  }
  return JSON.parse(JSON.stringify(chartDatasets[script]));
}


/**
 * Return legend list container element
 * @function getOrCreateLegendList
 *
 * @param {String} id
 *
 * @returns {Object}
 */
function getOrCreateLegendList(id) {
  var legendContainer = document.getElementById(id);
  var listContainer = legendContainer.querySelector('ul');
  if (!listContainer) {
    listContainer = document.createElement('ul');
    listContainer.style.display = 'flex';
    listContainer.style.flexDirection = 'column';
    listContainer.style.margin = 0;
    listContainer.style.padding = 0;
    legendContainer.appendChild(listContainer);
  }
  return listContainer;
};


var htmlLegendPlugin = {
  id: 'htmlLegend',
  afterUpdate: function afterUpdate(chart, args, options) {
    var ul = getOrCreateLegendList(options.containerID);

    // Remove old legend items
    while (ul.firstChild) {
      ul.firstChild.remove();
    }

    // Reuse the built-in legendItems generator
    var items = chart.options.plugins.legend.labels.generateLabels(chart);
    items.forEach(function (item) {
      var li = document.createElement('li');
      li.style.alignItems = 'center';
      li.style.cursor = 'pointer';
      li.style.display = 'flex';
      li.style.flexDirection = 'row';
      li.style.marginLeft = 0;

      li.onclick = function () { legendClickHandler(chart, item) };

      // Color box
      var boxSpan = document.createElement('span');
      boxSpan.style.background = item.fillStyle;
      boxSpan.style.borderColor = item.strokeStyle;
      boxSpan.style.borderWidth = item.lineWidth + 'px';
      boxSpan.style.display = 'inline-block';
      boxSpan.style.flexShrink = 0;
      boxSpan.style.height = '16px';
      boxSpan.style.marginRight = '4px';
      boxSpan.style.width = '16px';

      // Text
      var textContainer = document.createElement('p');
      textContainer.style.fontSize = "12px";
      textContainer.style.margin = 0;
      textContainer.style.padding = 0;
      textContainer.style.textDecoration = item.hidden ? 'line-through' : '';
      textContainer.className = "truncate text-base-content/70";
      var text = document.createTextNode(chartLabelText(item.text));
      textContainer.appendChild(text);
      li.appendChild(boxSpan);
      li.appendChild(textContainer);
      ul.appendChild(li);
    });
  }
};


/**
 * Toggle provided legend item visibility
 * @function toggleLegendVisibility
 *
 * @param {Object} chart
 * @param {Object} item
 * @param {String} type
 *
 */
function toggleLegendVisibility(chart, item, type) {
  if (type === 'pie') {
    // Pie and doughnut charts only have a single dataset and visibility is per item
    chart.toggleDataVisibility(item.index);
  } else {
    chart.setDatasetVisibility(item.datasetIndex, !chart.isDatasetVisible(item.datasetIndex));
  }
  chart.update();
};


/**
 * Update provided chart's dataset
 * @function updateChartData
 *
 * @param {Object} chart
 *
 */
function updateChartData(chart) {
  var name = chart.canvas.id.split("-")[1];
  var totalNew = totalChartFiltered(chart, name);
  for (var i = 0; i < chartDatasets[name].datasets[0].data.length; i++) {
    chart.data.datasets[0].data[i] = (
      100.0 * parseFloat(chartDatasets[name].datasets[0].data[i]) / totalNew
    ).toString();
  }
  chart.titleBlock.options.text = formatChartTotal(chart, name);
};


/**
 * Update distribution chart
 * @function updateDistChart
 *
 */
function updateDistChart() {
  var value = 0;
  var chart = Chart.getChart('id-distchart');
  var code = localStorage.getItem('cur') || 'ALGO';
  var price = $(".pricetip")[0].dataset.price;
  var datasets = chartDatasets["distchart"].datasets;

  for (var i = 0; i < datasets.length; i++) {
    for (var j = 0; j < datasets[i].data.length; j++) {
      value = parseFloat(chartDatasets["distchart"].datasets[i].data[j]);
      if (Fiat.isFiatSide(code)) {
        value = algoToFiat(value, price);
      }
      chart.data.datasets[i].data[j] = value.toString();
    }
  }
  chart.update();
};


/**
 * Read asset totals from rendered rows (#f* cards with data-val on #v*).
 * @returns {Object} asset key -> total value
 */
function readAssetValues() {
  var assets = {};
  document.querySelectorAll(".asasec details.fitem[id^='f']").forEach(function (card) {
    var id = card.id.slice(1);
    var unit = card.querySelector(".itemleft .unit");
    var value = document.getElementById("v" + id);
    if (!unit || !value) return;
    var key = unit.textContent.trim().toLowerCase();
    assets[key] = parseFloat(value.getAttribute("data-val")) || 0;
  });
  return assets;
}

/**
 * Initialize category buckets for each asset.
 * @param {Object} assets - asset key -> total value
 * @returns {Object} asset key -> { balance, staked, liquidity, defi, stable }
 */
function initCategoryBuckets(assets) {
  var categories = {};
  Object.keys(assets).forEach(function (key) {
    categories[key] = { balance: 0, staked: 0, liquidity: 0, defi: 0, stable: 0 };
  });
  return categories;
}

/**
 * Read program-value elements and add to category buckets.
 * @param {Object} categories - asset key -> { balance, staked, liquidity, defi, stable }
 * @returns {Object} updated categories
 */
function readProgramValues(categories) {
  document.querySelectorAll(".asasec .program-value[data-cat]").forEach(function (value) {
    var key = (value.getAttribute("data-asset") || "");
    var card = document.getElementById("f" + key);
    var unit = card && card.querySelector(".itemleft .unit");
    var category = value.getAttribute("data-cat");
    if (!unit || !categories[unit.textContent.trim().toLowerCase()]) return;
    if (categories[unit.textContent.trim().toLowerCase()][category] === undefined) return;
    categories[unit.textContent.trim().toLowerCase()][category] +=
      parseFloat(value.getAttribute("data-val")) || 0;
  });
  return categories;
}

/**
 * Return live classic asset and allocation values from the rendered rows.
 * Two-pass: first collect asset totals from #v* elements,
 * then accumulate program-value elements into category buckets.
 * @returns {Object} { assets: {...}, categories: {...} }
 */
function classicLiveValues() {
  var assets = readAssetValues();
  var categories = initCategoryBuckets(assets);
  categories = readProgramValues(categories);
  var byId = readAssetValuesById();
  return {
    assets: assets,
    categories: categories,
    byId: byId,
    categoriesById: readProgramValuesById(byId),
  };
}

/**
 * Read asset totals keyed by asset id: units repeat across assets, ids do not.
 * @returns {Object} asset id -> total value
 */
function readAssetValuesById() {
  var assets = {};
  document.querySelectorAll(".asasec details.fitem[id^='f']").forEach(function (card) {
    var id = card.id.slice(1);
    var value = document.getElementById("v" + id);
    if (!value) return;
    assets[id] = parseFloat(value.getAttribute("data-val")) || 0;
  });
  return assets;
}

/**
 * Sum program values into category buckets keyed by asset id.
 * @param {Object} byId - asset id -> total value, for the assets on the page
 * @returns {Object} asset id -> { balance, staked, liquidity, defi, stable }
 */
function readProgramValuesById(byId) {
  var categories = {};
  Object.keys(byId).forEach(function (id) {
    categories[id] = { balance: 0, staked: 0, liquidity: 0, defi: 0, stable: 0 };
  });
  document.querySelectorAll(".asasec .program-value[data-cat]").forEach(function (value) {
    var bucket = categories[value.getAttribute("data-asset") || ""];
    var category = value.getAttribute("data-cat");
    if (!bucket || bucket[category] === undefined) return;
    bucket[category] += parseFloat(value.getAttribute("data-val")) || 0;
  });
  return categories;
}

/**
 * Return the live value behind one chart slice: by asset id when the payload
 * carries ids, by lower-cased unit otherwise.
 * @param {Object} payload - a chart payload, `{labels, ids?}`
 * @param {number} index - the slice
 * @param {Object} byId - values by asset id
 * @param {Object} byUnit - values by lower-cased unit
 * @returns {*} the value, or undefined
 */
function sliceValue(payload, index, byId, byUnit) {
  var ids = Array.isArray(payload.ids) ? payload.ids : null;
  if (ids && ids[index] !== null && ids[index] !== undefined) return byId[ids[index]];
  return byUnit[String(payload.labels[index]).toLowerCase()];
}


/**
 * Update classic consolidated figures and charts after a live swap.
 * Early return on dynamic-page (toolbar.js owns charts there).
 * Reads live values from rendered rows, computes totals, and updates:
 *  - header data-attributes and displayed figures
 *  - consolidated JSON block
 *  - ratio chart (allocation)
 *  - asa chart (assets by value, with "others" slice)
 *  - distribution chart (stacked, with "others" slice, currency conversion)
 */
function repaintClassicLive() {
  if (document.querySelector(".dynamic-page")) return;
  var header = document.getElementById("id-cons-header");
  if (!header) return;

  var live = classicLiveValues();
  var totals = computeCategoryTotals(live);

  updateHeaderFigures(header, totals);
  updateConsolidatedData(totals);
  updateRatioChart(totals);
  updateAsaChart(live);
  updateDistributionChart(live);
}

/**
 * Sum category totals across all assets from live data.
 * @param {Object} live - { assets: {...}, categories: {...} }
 * @returns {Object} { balance, staked, liquidity, defi, stable }
 */
function computeCategoryTotals(live) {
  var totals = { balance: 0, staked: 0, liquidity: 0, defi: 0, stable: 0 };
  Object.keys(live.categories).forEach(function (asset) {
    Object.keys(totals).forEach(function (category) {
      totals[category] += live.categories[asset][category];
    });
  });
  return totals;
}

/**
 * Update header data-attributes and visible figures for each category.
 * @param {Element} header - #id-cons-header element
 * @param {Object} totals - { balance, staked, liquidity, defi, stable }
 */
function updateHeaderFigures(header, totals) {
  var code = localStorage.getItem("cur") || "ALGO";
  var price = parseFloat(document.querySelector(".pricetip").dataset.price) || 1;

  Object.keys(totals).forEach(function (category) {
    header.setAttribute("data-" + category, totals[category]);
    var figure = header.querySelector('.cons-value[data-band="' + category + '"]');
    if (!figure) return;
    figure.setAttribute("data-val", totals[category]);
    var displayValue = Fiat.isFiatSide(code) ? algoToFiat(totals[category], price) : totals[category];
    figure.textContent = cur(displayValue) + " " + currencyLabel(code);
  });
}

/**
 * Update the consolidated JSON block with new category totals.
 * @param {Object} totals - { balance, staked, liquidity, defi, stable }
 */
function updateConsolidatedData(totals) {
  var consolidated = document.getElementById("consolidated");
  if (!consolidated) return;
  var stored = JSON.parse(consolidated.textContent);
  ["balance", "staked", "liquidity", "defi", "stable"].forEach(function (category, index) {
    stored[index] = totals[category];
  });
  consolidated.textContent = JSON.stringify(stored);
}

/**
 * Return the shown name of a chart label. Category labels stay English keys
 * (RATIO_KEYS, the API); same table in dynamic.js.
 * @param {string} label
 * @returns {string}
 */
function chartLabelText(label) {
  var shown = {
    Balance: gettext("Balance"),
    Staked: gettext("Staked"),
    Liquidity: gettext("Liquidity"),
    DeFi: gettext("DeFi"),
    "Stable & wrapped": gettext("Stable & wrapped"),
    others: gettext("Others"),
  };
  return Object.prototype.hasOwnProperty.call(shown, label) ? shown[label] : label;
}

/** Ratio chart labels that do not lower-case to their category key. */
var RATIO_KEYS = { "Stable & wrapped": "stable" };

/**
 * Update the ratio (allocation) chart with new category totals.
 * Includes NFT in the total. Handles zero-total edge case.
 * @param {Object} totals - { balance, staked, liquidity, defi, stable }
 */
function updateRatioChart(totals) {
  var ratio = chartDatasets.ratiochart;
  var nft = parseFloat(document.querySelector(".pricetip").dataset.totalnft) || 0;
  var ratioTotal = nft + Object.keys(totals).reduce(function (sum, category) {
    return sum + totals[category];
  }, 0);

  if (!ratio || !ratio.datasets || !ratio.datasets[0]) return;

  ratio.datasets[0].data = ratio.labels.map(function (label) {
    var category = RATIO_KEYS[label] || String(label).toLowerCase();
    var value = category === "nft" ? nft : totals[category] || 0;
    return ratioTotal ? String(100 * value / ratioTotal) : "0";
  });

  var ratioChart = Chart.getChart("id-ratiochart");
  if (ratioChart) {
    ratioChart.data.datasets[0].data = ratio.datasets[0].data.slice();
    ratioChart.titleBlock.options.text = formatChartTotal(ratioChart, "ratiochart");
    ratioChart.update();
  }
}

/**
 * Update the ASA (assets by value) chart with live asset values.
 * Computes "others" slice as remainder. Handles zero-total edge case.
 * @param {Object} live - { assets: {...}, categories: {...} }
 */
function updateAsaChart(live) {
  var asachart = chartDatasets.asachart;
  var source = asachart && Array.isArray(asachart.ids) ? live.byId : live.assets;
  var assetTotal = Object.keys(source).reduce(function (sum, asset) {
    return sum + Math.max(source[asset], 0);
  }, 0);

  if (!asachart || !asachart.datasets || !asachart.datasets[0]) return;

  var named = 0;
  asachart.datasets[0].data = asachart.labels.map(function (label, index) {
    var key = String(label).toLowerCase();
    if (key === "others") return "0";
    var value = Math.max(sliceValue(asachart, index, live.byId, live.assets) || 0, 0);
    named += value;
    return assetTotal ? String(100 * value / assetTotal) : "0";
  });
  asachart.datasets[0].data = asachart.labels.map(function (label, index) {
    if (String(label).toLowerCase() !== "others") return asachart.datasets[0].data[index];
    return assetTotal ? String(100 * Math.max(assetTotal - named, 0) / assetTotal) : "0";
  });

  var asaChart = Chart.getChart("id-asachart");
  if (asaChart) {
    asaChart.data.datasets[0].data = asachart.datasets[0].data.slice();
    asaChart.titleBlock.options.text = formatChartTotal(asaChart, "asachart");
    asaChart.update();
  }
}

/**
 * Update the distribution (stacked) chart with live category data.
 * Computes "others" slice per dataset. Applies currency conversion on the fiat side.
 * @param {Object} live - { assets: {...}, categories: {...} }
 */
function updateDistributionChart(live) {
  var distribution = chartDatasets.distchart;
  if (!distribution || !distribution.datasets) return;

  var buckets = Array.isArray(distribution.ids) ? live.categoriesById : live.categories;
  distribution.datasets.forEach(function (dataset) {
    var category = RATIO_KEYS[dataset.label] || String(dataset.label || "").toLowerCase();
    var listed = 0;
    dataset.data = distribution.labels.map(function (label, index) {
      var key = String(label).toLowerCase();
      if (key === "others") return "0";
      var value =
        (sliceValue(distribution, index, live.categoriesById, live.categories) || {})[
          category
        ] || 0;
      listed += value;
      return String(value);
    });
    dataset.data = distribution.labels.map(function (label, index) {
      if (String(label).toLowerCase() !== "others") return dataset.data[index];
      var total = Object.keys(buckets).reduce(function (sum, asset) {
        /* istanbul ignore next */
        return sum + ((buckets[asset] || {})[category] || 0);
      }, 0);
      return String(total - listed);
    });
  });

  var distributionChart = Chart.getChart("id-distchart");
  if (!distributionChart) return;

  var price = parseFloat(document.querySelector(".pricetip").dataset.price) || 1;
  var isFiat = Fiat.isFiatSide(localStorage.getItem("cur"));

  distributionChart.data.datasets.forEach(function (dataset, index) {
    var source = distribution.datasets[index].data;
    dataset.data = source.map(function (value) {
      return String(isFiat ? algoToFiat(value, price) : value);
    });
  });
  distributionChart.update();
}


/**
 * Handler for legend label click event
 * @function legendClickHandler
 *
 * @param {Object} chart
 * @param {Object} item
 *
 * @returns {Object}
 */
function legendClickHandler(chart, item) {
  var type = chart.config.type;

  toggleLegendVisibility(chart, item, type);

  if (type === 'pie') {
    updateChartData(chart);
    chart.update();
  }
};


/**
 * Calculate and return total for chart defined by provided name
 * @function totalChart
 *
 * @param {String} name
 *
 * @returns {Number}
 */
function totalChart(name) {
  var total = 0;
  var code = localStorage.getItem('cur') || 'ALGO';
  var price = $(".pricetip")[0].dataset.price;

  if (name == "ratiochart" || name == "ratiochartfloor") {
    var data = JSON.parse(document.getElementById("consolidated").textContent);
    for (var i = 0; i < data.length - 1; i++) {
      total += parseFloat(data[i]);
    }
    if (name == "ratiochartfloor") {
      total += parseFloat(data[data.length - 1]);
    } else {
      total += parseFloat($(".pricetip")[0].dataset.totalnft);
    }
  } else if (name == "asachart" || name == "distchart") {
    total = $(".pricetip")[0].dataset.total * price - $(".pricetip")[0].dataset.totalnft;
  } else if (name == "nftchart") {
    total = $(".pricetip")[0].dataset.totalnft;
  } else if (name == "nftfloorchart") {
    // See logbook: found by attribute, not element (two designs, different places)
    total = document.querySelector("[data-totalnftfloor]").dataset.totalnftfloor;
  }

  if (Fiat.isFiatSide(code)) {
    total = algoToFiat(total, price);
  }

  return total;
};


/**
 * Calculate and return filtered total for chart defined by provided name
 * @function totalChartFiltered
 *
 * @param {Object} chart
 * @param {String} name
 *
 * @returns {Number}
 */
function totalChartFiltered(chart, name) {
  var totalNew = 0;
  var data = chartDatasets[name].datasets[0].data;
  for (var i = 0; i < data.length; i++) {
    if (!chart.legend.legendItems[i].hidden)
      totalNew += parseFloat(data[i]);
  }

  return totalNew;
};


/**
 * Calculate and return formatted chart total value
 * @function formatChartTotal
 *
 * @param {Object} chart
 * @param {String} name
 *
 * @returns {String}
 */
function formatChartTotal(chart, name) {
  var total = totalChart(name);
  var totalNew = totalChartFiltered(chart, name);
  var code = localStorage.getItem('cur') || 'ALGO';

  return cur(totalNew / 100.0 * total) + " " + currencyLabel(code);
};


/**
 * Calculate and set chart total titles
 *
 */
function setTotalCharts() {
  ["ratiochart", "ratiochartfloor", "asachart", "nftchart", "nftfloorchart"].forEach(function (name) {
    var chart = Chart.getChart('id-' + name);
    chart.titleBlock.options.text = formatChartTotal(chart, name);
    chart.update();
  });
  updateDistChart();
};


/**
 * Calculate and return section's percentage of all assets
 * @function percentDistAsset
 *
 * @param {Object} context
 *
 * @returns {String}
 */
function percentDistAsset(context) {
  var totalNew = 0;
  var code = localStorage.getItem('cur') || 'ALGO';
  var price = $(".pricetip")[0].dataset.price;
  var datasets = chartDatasets["distchart"].datasets;
  for (var i = 0; i < datasets.length; i++) {
    if (!context.chart.legend.legendItems[i].hidden) {
      totalNew += parseFloat(datasets[i].data[context.dataIndex]);
    }
  }
  if (Fiat.isFiatSide(code)) {
    totalNew = algoToFiat(totalNew, price);
  }
  return Numbers.format(100 * parseFloat(context.raw) / totalNew, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
};


/**
 * Calculate and return section's percentage of current asset
 * @function percentDistSection
 *
 * @param {Object} context
 *
 * @returns {String}
 */
function percentDistSection(context) {
  var totalNew = 0;
  var code = localStorage.getItem('cur') || 'ALGO';
  var price = $(".pricetip")[0].dataset.price;
  var data = chartDatasets["distchart"].datasets[context.datasetIndex].data;
  for (var i = 0; i < data.length; i++) {
    if (!context.chart.legend.legendItems[context.datasetIndex].hidden) {
      totalNew += parseFloat(data[i]);
    }
  }
  if (Fiat.isFiatSide(code)) {
    totalNew = algoToFiat(totalNew, price);
  }
  return Numbers.format(100 * parseFloat(context.raw) / totalNew, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + "%";
};


/**
 * Format and return section's value
 * @function valueDistSection
 *
 * @param {Object} context
 *
 * @returns {String}
 */
function valueDistSection(context) {
  var code = localStorage.getItem('cur') || 'ALGO';
  return cur(context.raw) + " " + currencyLabel(code);
};


/**
 * Calculate and return asset/collection value in ALGO or the reader's fiat
 * @function valueSection
 *
 * @param {String} name
 * @param {Integer} index
 *
 * @returns {String}
 */
function valueSection(name, index) {
  var total = totalChart(name);
  var code = localStorage.getItem('cur') || 'ALGO';
  return cur(chartDatasets[name].datasets[0].data[index] * total / 100.0) + " " + currencyLabel(code);
};


/**
 * Handle a chart click by scrolling to the matching unit and toggling
 * its accordion header.
 * @function chartClick
 *
 * @param {Object} chart
 * @param {Object} evt
 *
 */
function chartClick(chart, evt) {
  var points = chart.getElementsAtEventForMode(evt, 'nearest', { intersect: true }, true);
  if (points.length) {
    var duration = 250;
    var firstPoint = points[0];
    var label = chart.data.labels[firstPoint.index];
    var unit = $(".unit").filter(function () { return ($(this).text() === label) });
    // Not every slice has a row behind it: a portfolio past
    // PIE_CHART_MAXIMUM_ITEMS gets an "others" slice that stands for the tail,
    // and nothing on the page carries that unit. Without this, clicking it
    // hands `undefined` to scrollToView, which reads `.offsetTop` and throws.
    if (!unit.length) return;
    var unmoved = scrollToView(unit.get(0), duration);
    var header = unit.parent().parent();
    if (!header.parent().hasClass("active"))
      setTimeout(
        function () { header.trigger("click"); },
        unmoved ? 0 : duration
      );
  }
}


/**
 * Retrieve distribution chart data and assign them to chart.
 * @function populateDistChart
 *
 */
function populateDistChart() {
  var name = "distchart";
  var canvas = document.getElementById('id-' + name);
  // The canvases live inside the consolidated <details>, so a page rendered
  // without that section has none of them. `mainAddress` calls this before it
  // binds the filter, the currency switch and the rest, and a throw here
  // abandons every one of those -- the same way the home page lost its
  // sorting. `checkConsolidated` already guards for the section being absent;
  // this is the other half of that.
  if (!canvas) return;
  var ctx = canvas.getContext('2d');
  if (Chart.defaults) {
    Chart.defaults.locale = Numbers.locale();
    ChartTheme.follow(chartDatasets);
  }
  var chart = new Chart(ctx, {
    type: 'bar', data: ChartTheme.data(name, parseJsonScript(name)), options: {
      indexAxis: 'y',
      responsive: true,
      animation: {
        duration: 300
      },
      scales: {
        x: {
          stacked: true,
          position: 'top'
        },
        y: {
          stacked: true,
          ticks: {
            autoSkip: false
          }
        }
      },
      plugins: {
        tooltip: {
          callbacks: {
            label: function (context) {
              return " " + percentDistAsset(context) + " | " + valueDistSection(context);
            },
            footer: function (context) {
              return interpolate(gettext("%(share)s of %(label)s"), { share: percentDistSection(context[0]), label: chartLabelText(context[0].dataset.label) }, true);
            }
          }
        },
        title: {
          display: false
        },
        htmlLegend: {
          containerID: 'id-legend-' + name
        },
        legend: {
          display: false,
        }
      },
      onHover: function (evt, elem) {
        evt.native.target.style.cursor = elem[0] ? 'pointer' : 'default';
      },
    },
    plugins: [htmlLegendPlugin]
  });

  canvas.onclick = function (evt) {
    chartClick(chart, evt);
  };
}


/**
 * Retrieve charts data and assign them to charts.
 * @function populatePieCharts
 *
 */
function populatePieCharts() {
  ["ratiochart", "ratiochartfloor", "asachart", "nftchart", "nftfloorchart"].forEach(function (name) {
    var canvas = document.getElementById('id-' + name);
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    if (Chart.defaults) Chart.defaults.locale = Numbers.locale();
    var chart = new Chart(ctx, {
      type: 'pie', data: ChartTheme.data(name, parseJsonScript(name)), options: {
        responsive: true,
        animation: {
          duration: 300
        },
        plugins: {
          tooltip: {
            callbacks: {
              label: function (context) {
                return " " + context.formattedValue + "% | " + valueSection(name, context.dataIndex);
              }
            }
          },
          title: {
            display: true,
            position: "bottom",
            align: "center",
            text: ''
          },
          htmlLegend: {
            containerID: 'id-legend-' + name
          },
          legend: {
            display: false,
          }
        },
        onHover: function (evt, elem) {
          if (name.indexOf("ratiochart") === -1)
            evt.native.target.style.cursor = elem[0] ? 'pointer' : 'default';
        }
      },
      plugins: [htmlLegendPlugin]
    });

    canvas.onclick = function (evt) {
      chartClick(chart, evt);
    };
  });
}


/**
 * Save charts visibility status
 *
 */
function onConsolidatedClick(e) {
  // `<details>.open` is the state, and it is already updated by the time
  // `toggle` fires. The old check read `style.display`, which only ever had a
  // value because Materialize wrote one inline.
  var section = document.getElementById('id-cons');
  localStorage.setItem('cons', section && section.open ? '' : 'h');
}


/**
 * Hide charts if last status was hidden
 *
 */
function checkConsolidated(value) {
  if (value === 'h') {
    var elem = document.getElementById('id-cons');
    // Closing a <details> is setting a property; there is no instance to
    // fetch and nothing to animate.
    if (elem)
      elem.open = false;
  }
}


/**
 * Set visibility of NFT and NFT floor charts based on provided value
 *
 * @param {String} value
 *
 */
function setNftFloor(value) {
  var nftdiv = document.getElementById('id-chart-nft');
  var nftfloordiv = document.getElementById('id-chart-nftfloor');
  var ratiodiv = document.getElementById('id-chart-ratio');
  var ratiofloordiv = document.getElementById('id-chart-ratiofloor');

  // All four live inside the consolidated <details>, so they are absent
  // together on a page without it -- and this runs from `mainAddress` before
  // the filter and the currency switch are bound, so a throw here takes those
  // with it.
  if (!nftdiv || !nftfloordiv || !ratiodiv || !ratiofloordiv) return;

  if (value === 'y') {
    nftdiv.classList.remove('scale-in');
    nftdiv.classList.add('scale-out');
    ratiodiv.classList.remove('scale-in');
    ratiodiv.classList.add('scale-out');

    setTimeout(() => {
      nftdiv.style.display = 'none';
      ratiodiv.style.display = 'none';

      nftfloordiv.classList.remove('scale-out');
      nftfloordiv.classList.add('scale-in');
      ratiofloordiv.classList.remove('scale-out');
      ratiofloordiv.classList.add('scale-in');

      nftfloordiv.style.display = 'block';
      nftfloordiv.classList.add('valign-wrapper');
      nftfloordiv.style.display = 'flex';
      ratiofloordiv.style.display = 'block';
      ratiofloordiv.classList.add('valign-wrapper');
      ratiofloordiv.style.display = 'flex';
    }, 300);

  } else {
    nftfloordiv.classList.remove('scale-in');
    nftfloordiv.classList.add('scale-out');
    ratiofloordiv.classList.remove('scale-in');
    ratiofloordiv.classList.add('scale-out');

    setTimeout(() => {
      nftfloordiv.style.display = 'none';
      ratiofloordiv.style.display = 'none';

      nftdiv.classList.remove('scale-out');
      nftdiv.classList.add('scale-in');
      ratiodiv.classList.remove('scale-out');
      ratiodiv.classList.add('scale-in');

      nftdiv.style.display = 'block';
      nftdiv.classList.add('valign-wrapper');
      nftdiv.style.display = 'flex';
      ratiodiv.style.display = 'block';
      ratiodiv.classList.add('valign-wrapper');
      ratiodiv.style.display = 'flex';
    }, 300);

  }

  $(".floor").find("input[type=checkbox]").prop('checked', value == 'y');
}


/**
 * Switch visibility of NFT and NFT floor charts
 *
 */
function toggleNftFloor(e) {
  var value = $(this).prop('checked') ? 'y' : '';
  localStorage.setItem('nftfloor', value);
  setNftFloor(value);
}


/**
 * Hide NFT preview upon clicking on its thumbnail
 *
 * @param {jQuery} elem
 *
 */
function nftHideTooltip(elem) {
  var preview = document.getElementById("id-nft-preview");
  if (preview)
    preview.remove();
}


/**
 * Show NFT preview upon hovering on its thumbnail
 * Built as elements, not HTML string (unsafeHTML injection risk).
 * @param {jQuery} elem
 *
 */
function nftShowTooltip(elem) {
  nftHideTooltip();
  if (!this.dataset.path)
    return;

  // Built as elements rather than an HTML string. The old call handed
  // `unsafeHTML` a concatenated `<img src='...'>`, so an engine-supplied path
  // containing a quote could close the attribute and inject markup. Setting
  // `.src` cannot do that whatever the value.
  var preview = document.createElement("div");
  preview.id = "id-nft-preview";
  preview.className = "nftpreview";
  var image = document.createElement("img");
  image.src = this.dataset.path;
  image.alt = this.alt || "";
  preview.appendChild(image);

  var box = this.getBoundingClientRect();
  preview.style.top = (box.bottom + window.scrollY + 8) + "px";
  preview.style.left = (box.left + window.scrollX) + "px";
  document.body.appendChild(preview);
}


/**
 * Scrolls browser so provided element could be seen
 *
 * @param {jQuery} element
 * @param {Number} duration
 *
 */
function scrollToView(element, duration) {
  if (isNotVisible(element)) {
    // animate scrolling for a period of duration ms until element
    // has been placed in the first third of the screen
    $('html,body').animate({
      scrollTop: element.offsetTop - 2 * window.innerHeight / 3
    }, duration);
    return false; // scroll is triggered
  }
  return true; // scroll is not triggered
}


/**
 * Represent provided interval base on its size
 *
 * @param {Number} interval
 *
 */
function timeEntry(interval) {
  var prefix;
  var count;
  if (interval < 91) {
    count = Math.round(interval);
    prefix = ngettext("%s second", "%s seconds", count);
  } else if (interval < 5460) {
    count = Math.round(interval / 60);
    prefix = ngettext("%s minute", "%s minutes", count);
  } else if (interval < 133200) {
    count = Math.round(interval / 3600);
    prefix = ngettext("%s hour", "%s hours", count);
  } else {
    count = Math.round(interval / 86400);
    prefix = ngettext("%s day", "%s days", count);
  }
  return interpolate(prefix, [count]);
}


/**
 * Show how much time passed for children NFT purchases
 *
 * @param {jQuery} evt Triggered click event
 *
 */
function showExpiry(elem) {
  var interval;
  var now = Date.now();
  $(this).siblings(".item-body").find("span.epoch").each(function () {
    interval = parseInt(this.dataset.epoch) - now / 1000;
    isEnded = parseInt(this.dataset.epoch) - now / 1000;
    if (this.dataset.ended) {
      this.innerHTML = interpolate(gettext("Ended %s ago on "), [timeEntry(Math.abs(interval))]);
    } else {
      if (interval > 0)
        this.innerHTML = interpolate(gettext("%s to expire on "), [timeEntry(interval)]);
      else
        this.innerHTML = interpolate(gettext("Expired %s ago on "), [timeEntry(Math.abs(interval))]);
    }
  });
}


/**
 * Show how much time passed for children NFT purchases
 *
 * @param {jQuery} evt Triggered click event
 *
 */
function showTimes(elem) {
  fillEpochs($(this).siblings(".item-body"));
}


/**
 * Write how long ago each purchase inside provided element happened
 * @function fillEpochs
 *
 * @param {jQuery} root Element whose `span.epoch` children are filled
 *
 */
function fillEpochs(root) {
  var interval;
  var now = Date.now();
  root.find("span.epoch").each(function () {
    interval = now / 1000 - parseInt(this.dataset.epoch);
    this.innerHTML = interpolate(gettext("%s ago on "), [timeEntry(interval)]);
  });
}


/**
 * Switch price to the reciprocal one
 * @function togglePrice
 *
 * @param {jQuery} event Triggered click event object
 *
 */
function togglePrice(event) {
  // The space tells "ALGO/xALGO" from "xALGO/ALGO".
  var reciprocal = event.target.textContent.indexOf(" ALGO/") === -1;
  if (reciprocal) {
    this.textContent = Numbers.format(parseFloat(this.dataset.val), { minimumFractionDigits: 2, maximumFractionDigits: 8 }) + " ALGO/" + this.dataset.unit;
  } else {
    this.textContent = Numbers.format(parseFloat(1.0 / this.dataset.val), { minimumFractionDigits: 2, maximumFractionDigits: 8 }) + " " + this.dataset.unit + "/ALGO";
  }
}


/**
 * Switch unit price to the reciprocal one
 * @function toggleUnitPrice
 *
 * @param {jQuery} event Triggered click event object
 *
 */
function toggleUnitPrice(event) {
  var code = localStorage.getItem('cur') || 'ALGO';
  var price = $(".pricetip")[0].dataset.price;

  var value = this.dataset.val;

  if (Fiat.isFiatSide(code)) {
    value = algoToFiat(value, price);
  }
  var unit = currencyLabel(code);

  var reciprocal = event.target.textContent.indexOf(this.dataset.unit + "/") === -1;
  if (reciprocal) {
    this.textContent = Numbers.format(parseFloat(1.0 / value), { minimumFractionDigits: 2, maximumFractionDigits: 6 }) + " " + this.dataset.unit + "/" + unit;
  } else {
    this.textContent = Numbers.format(parseFloat(value), { minimumFractionDigits: 2, maximumFractionDigits: 6 }) + " " + unit;
  }
}


// Same output as Numbers.format(value, options), without a lookup per call
// (see logbook: address.js number formatters).
var CUR_FORMAT = Numbers.formatter({ minimumFractionDigits: 2, maximumFractionDigits: 2 });
var DEC6_FORMAT = Numbers.formatter({ minimumFractionDigits: 2, maximumFractionDigits: 6 });
var VAL6_FORMAT = Numbers.formatter({ minimumFractionDigits: 0, maximumFractionDigits: 6 });


/**
 * Shows provided number as currency
 *
 * @param {jQuery} num
 *
 */
function cur(num) {
  return CUR_FORMAT.format(parseFloat(num));
}


/**
 * Shows provided number as 6 digits decimal
 *
 * @param {jQuery} num
 *
 */
function dec6(num) {
  return DEC6_FORMAT.format(parseFloat(num));
}


/**
 * Give an element a tooltip carrying the given text.
 * data-tip for DaisyUI/.htip; wrote data-tooltip (Materialize) before.
 * aria-describedby for screen reader (tooltip not announced).
 * @function setTip
 * @param {Element} element element to give a tooltip to
 * @param {String} text the tooltip's text
 */
function setTip(element, text) {
  // Attribute goes on element that draws tooltip.
  var host = element.closest(".tooltip") || element;
  if (host.dataset.tip !== text) host.dataset.tip = text;
  var describedBy = element.getAttribute("aria-describedby");
  if (describedBy) {
    var note = document.getElementById(describedBy);
    if (note) note.textContent = text;
  }
}


/**
 * Set an element's text, skipping the write when it already reads so.
 * See logbook: why setCurrency skips unchanged writes
 * @function setText
 * @param {Element} element element to write into
 * @param {String} text the text it should read
 */
function setText(element, text) {
  if (element.textContent !== text) element.textContent = text;
}


/**
 * Calculate and set currency values based on provided currency code
 * See logbook: why setCurrency/setTotalNoNft return early for dynamic-page
 * @param {String} code
 * @param {Element[]} [roots] only the figures in these (default: the page)
 * @returns {Boolean} whether there were figures to set
 */
function setCurrency(code, roots) {
  // Design 1 only; toolbar.js owns currency on dynamic-page
  if (document.querySelector(".dynamic-page")) return false;
  var pricetip = $(".pricetip")[0];
  if (!pricetip) return false;
  var tips = within(roots, ".pricetip");
  var vals = within(roots, "span.val");
  var vals6 = within(roots, "span.val6");
  if (roots && !tips.length && !vals.length && !vals6.length) return false;
  var price = pricetip.dataset.price;
  var pricealgo = pricetip.dataset.pricealgo;
  var total = pricetip.dataset.total;
  var fiat = Fiat.code();
  var rate = Fiat.rate();
  if (Fiat.isFiatSide(code)) {
    tips.each(function () {
      setTip(this, cur(total * price) + " ALGO (" + dec6(price / rate) + " ALGO/" + fiat + ")");
      setText(this, cur(total * rate) + " " + fiat);
    });
    vals.each(function () {
      if (this.classList.contains("pricealgo"))
        setText(this, dec6(price / rate) + " ALGO/" + fiat);
      else
        setText(this, cur(algoToFiat(this.dataset.val, price)) + " " + fiat);
      // The class as well as the text. `data-tip` has been written to these
      // spans since before the conversion and only `.pricetip` ever carried the
      // class that displays it, so every figure computed a tooltip on every
      // switch that nothing could show. The tip is the same amount in the other
      // currency, which is worth a hover and is what the code always meant.
      if (!this.classList.contains("tooltip")) this.classList.add("tooltip");
      setTip(this, cur(this.dataset.val) + " ALGO");
    });
    // No `pricealgo` check here, unlike the `.val` loop above: that class is
    // rendered on `.val` spans only (snippets/asas/program.html), and the one
    // template that emits `.val6` pairs it with `.unitprice`. The condition
    // was copied down with the loop and could never be true.
    vals6.each(function () {
      setText(this, VAL6_FORMAT.format(algoToFiat(this.dataset.val, price)) + " " + fiat);
    });
  } else {
    tips.each(function () {
      setTip(this, cur(total * rate) + " " + fiat + " (" + dec6(pricealgo * rate) + " " + fiat + "/ALGO)");
      setText(this, cur(total * price) + " ALGO");
    });
    vals.each(function () {
      if (this.classList.contains("pricealgo"))
        setText(this, dec6(pricealgo * rate) + " " + fiat + "/ALGO");
      else
        setText(this, cur(this.dataset.val) + " ALGO");
      if (!this.classList.contains("tooltip")) this.classList.add("tooltip");
      setTip(this, cur(algoToFiat(this.dataset.val, price)) + " " + fiat);
    });
    vals6.each(function () {
      setText(this, VAL6_FORMAT.format(parseFloat(this.dataset.val)) + " ALGO");
    });
  }
  setTotalCharts();

  $(".switch").find("input[type=checkbox]").prop('checked', Fiat.isFiatSide(code));
  return true;
}


/**
 * Switch amounts from ALGO to the reader's fiat back and forth
 *
 */
function toggleCurrency() {
  var code = $(this).prop('checked') ? Fiat.code() : 'ALGO';
  localStorage.setItem('cur', code);
  setCurrency(code);
}


/**
 * Switch visibility of the ASA distribution section
 * See logbook: why hidden class toggle, why stable attribute not parent
 * @param {jQuery} event Triggered click event object
 *
 */
function toggleDist(event) {
  // `hidden` is display:none under both frameworks, so the toggle survived
  // the migration untouched. `z-depth-1` was Materialize's shadow; `shadow`
  // is the DaisyUI/Tailwind one, and the pair is swapped rather than added
  // so an expanded row reads as raised and a collapsed one as flush.
  $("#" + this.dataset.distid).toggleClass("hidden");
  // Found by a stable attribute rather than by `.parent()`: the control is the
  // value span, and which element it sits directly inside is a layout
  // decision -- wrapping those lines in a block, which is what replacing a
  // column of `<br>` tags means, would silently move the shadow onto the
  // wrapper. Not `.closest(".asar")` either: `asar` is half of what this
  // toggles, so the second click would no longer find the panel.
  $(this).closest("[data-program-panel]").toggleClass("shadow asar");
}


/**
 * Switch total without NFTs on and off
 *
 */
function toggleTotalNoNft() {
  var value = $(this).prop('checked') ? 'y' : '';
  localStorage.setItem('totalnonft', value);
  setTotalNoNft(value);
}


/*
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 * SECTION: Auto-refresh
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 */

/**
 * Check if a section entry should be reopened
 * Entries are <details> children; addressed by id, not index.
 * .find() not .children(): rows wrapped in section.
 * @param {String} section
 */
function checkOpened(section) {
  var id = localStorage.getItem("open" + section) || ''
  if (id != '') {
    // Entries are <details> children; addressed by id, not index.
    // .find() not .children(): rows wrapped in section.
    $('.' + section + 'sec').find('.fitem').each(function () {
      if ($(this).attr("id") == id) {
        this.open = true;
        localStorage.removeItem('open' + section);
        return false;
      }
    });
  }
}


/**
 * Reload page and reopen the same accordions
 * Stores open section ids in localStorage before reload.
 */
function reloadPage() {
  $('.asasec').find('.fitem[open]').each(function () {
    localStorage.setItem('openasa', $(this).attr("id"));
  });
  $('.nftsec').find('.fitem[open]').each(function () {
    localStorage.setItem('opennft', $(this).attr("id"));
  });
  window.location.reload();
}


/**
 * Record that the reader just did something.
 * No longer resets the refresh clock (fixed time, firing waits).
 */
function noteActivity() {
  lastActivityAt = Date.now();
}


/**
 * Set refresh value based on provided value
 *
 * @param {String} value
 *
 */
function setRefresh(value) {
  $(".refresh").find("input[type=checkbox]").prop('checked', value == 'y');
}


/**
 * Set total value with or without NFTs based on user setting
 * Design 1 only; toolbar.js owns total on dynamic-page.
 * @param {String} value
 */
function setTotalNoNft(value) {
  // Design 1 only; toolbar.js owns total on dynamic-page
  if (document.querySelector(".dynamic-page")) return;
  var pricetip = $(".pricetip")[0];
  if (!pricetip) return;
  var price = pricetip.dataset.price;
  var pricealgo = pricetip.dataset.pricealgo;
  var totalwnft = pricetip.dataset.totalwnft;
  var totalnft = pricetip.dataset.totalnft;

  var code = localStorage.getItem('cur') || 'ALGO';
  var total = value === 'y' ? (totalwnft - totalnft) / price : totalwnft / price;

  pricetip.dataset.total = total;
  var fiat = Fiat.code();
  var rate = Fiat.rate();

  if (Fiat.isFiatSide(code)) {
    $(".pricetip").each(function () {
      setTip(this, cur(total * price) + " ALGO (" + dec6(price / rate) + " ALGO/" + fiat + ")");
      this.textContent = cur(total * rate) + " " + fiat;
    });
  } else {
    $(".pricetip").each(function () {
      setTip(this, cur(total * rate) + " " + fiat + " (" + dec6(pricealgo * rate) + " " + fiat + "/ALGO)");
      this.textContent = cur(total * price) + " ALGO";
    });
  }

  $(".totalnonft").find("input[type=checkbox]").prop('checked', value == 'y');

}


/**
 * Reload the page if one is due and the reader is not in the middle of
 * something.
 *
 * **Elapsed time, not a count of ticks.** The old version added one per second
 * and compared against 60, which a browser breaks in two ways: it throttles a
 * background tab's interval to roughly once a minute, so the counter advanced
 * sixty times too slowly and a tab left open came back an hour stale; and it
 * cannot notice time the machine spent asleep at all. A timestamp is immune to
 * both, and it is what lets `refreshOnReturn` ask one question instead of
 * keeping its own clock.
 *
 * **Due, but busy, defers rather than cancels.** A reader who is scrolling
 * gets left alone - a reload mid-scroll throws the page out from under them -
 * but the due time does not move, so the refresh happens the moment they
 * settle rather than being pushed another minute away.
 */
function timerIncrement() {
  var now = Date.now();
  if (lastRefreshAt > now || lastActivityAt > now) {
    // **The clock moved backwards** - an NTP correction, a laptop waking with
    // a corrected time, or the reader setting it by hand. Left alone, a stamp
    // in the future makes `now - then` negative, which reads as "just now"
    // forever: the refresh would defer for as long as the jump was, which can
    // be hours. Start the minute again instead, with the reader counted as
    // idle so a due refresh is not held back by an interaction that now
    // appears not to have happened yet.
    lastRefreshAt = now;
    lastActivityAt = 0;
  }
  if ((localStorage.getItem('refresh') || '') != 'y') {
    // Disarmed: keep the clock with the reader, so ticking the box does not
    // immediately fire a refresh left over from however long it has been off.
    lastRefreshAt = now;
    return;
  }
  if (document.getElementById('id-liverefresh')) {
    // **The subscriber poll owns refreshing this page.** It swaps the figures
    // that changed and leaves scroll position, open sections and filters
    // alone; reloading on top of that would throw away the one thing it exists
    // to preserve. The marker arrives in a non-cached partial after load, so
    // this is asked every tick rather than once at startup.
    lastRefreshAt = now;
    return;
  }
  if (document.visibilityState === 'hidden' && document.documentElement.classList.contains('in-app')) {
    // App only; a hidden browser tab keeps reloading. Stays due: refreshOnReturn catches up. See logbook.
    return;
  }
  if (now - lastRefreshAt < REFRESH_AFTER_MS) {
    return;
  }
  if (now - lastActivityAt < SETTLE_MS) {
    return;
  }
  lastRefreshAt = now;
  reloadPage();
}


/**
 * Catch up when a hidden tab is shown again.
 *
 * Asked as "how long since the last refresh", not "how long was it hidden":
 * the two agree in the ordinary case and differ in the one that matters - a
 * tab hidden for thirty seconds when the clock already stood at forty-five has
 * been stale for over a minute, and only the first question notices.
 */
function refreshOnReturn() {
  if (document.visibilityState === 'visible') {
    timerIncrement();
  }
}

/**
 * Switch auto-refresh on and off
 *
 */
function toggleRefresh() {
  var value = $(this).prop('checked') ? 'y' : '';
  localStorage.setItem('refresh', value);
  setRefresh(value);
}


/*
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 * SECTION: exports needed by jest testing framework
 * * * * * * * * * * * * * * * * * * * * * * * * * * *
 */

/* istanbul ignore next */
if (typeof exports !== 'undefined') {
  module.exports = {
    mainAddress,
    chartLabelText,
    timerIncrement,
    noteActivity,
    refreshOnReturn,
    // Exported so the tests cannot drift from the value they assert around.
    SETTLE_MS,
    isNotVisible,
    parseJsonScript,
    populatePieCharts,
    scrollToView,
    showTimes,
    fillEpochs,
    filterChange,
    setTip,
    setText,
    setCurrency,
    restoreDisplayChoices,
    noteSwapped,
    setTotalNoNft,
    toggleCurrency,
    toggleDist,
    togglePrice,
    toggleUnitPrice,
    chartClick,
    showMatchedNodes,
    totalChart,
    toggleScrollToTopButton,
    scrollToTop,
    classicLiveValues,
    repaintClassicLive,
    chartDatasets,
    computeCategoryTotals,
    updateHeaderFigures,
    updateConsolidatedData,
    updateRatioChart,
    updateAsaChart,
    updateDistributionChart,
    readAssetValues,
    initCategoryBuckets,
    readProgramValues,
  };
}
