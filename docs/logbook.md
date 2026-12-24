# Frontend logbook

Why the code in this repository is the way it is: the measurements, the
outages, the decisions taken and the ones reversed.

One section per module, under its path from the repository root. Inside it,
`## Module` holds notes about the file as a whole and a subsection per
function, method or constant carries the rest.

The code carries what a reader needs to *use* it correctly. This carries what
they would need to *change* it safely. Nothing here is required reading to work
in a module; it is here so that nobody has to reconstruct a decision from a
diff, and so that the decision survives the comment being edited away.

Entries are dated where the date is known, and append-only: a note that turned
out to be wrong gets a correction beneath it rather than an edit, because "we
believed X until 2026-09-19" is the useful part.

---

## website/api/data.py

Nothing recorded. The module is a table.

---

## website/api/permissions.py

### `CanAccessApiPermission`

**Why enforcement ships off.** The check was written when the API shipped and
then left returning `True`, so every caller has had access for as long as the
endpoint has existed. Turning it on is not a configuration change to them - it
is the day their integration stops working - and the access logs cannot say
which tier any of them holds. Shadow mode is how the population gets measured
before anything is taken away, using the same code that will later refuse
rather than a second implementation that could disagree with it.

**What the population actually is.** Measured over five weeks of access logs
before the check was written: 2,068,287 public API requests, of which 1,011,635
were already 401 and 983,244 were redirects. Only 70,969 succeeded - about
2,000 a day. Enforcement can break that population, not the two million.

---

## website/api/tiers.py

### Module

**Why the widget's bands are not imported.** Conflating the API's
addresses-per-request with the `liverefresh` widget's addresses-per-reader is a
mistake this project made twice, once in the widget runbook and once in
`live/API-TIERS.md`. The numbers are written out here so the two cannot be
edited as though they were one.

**Why `block_time` left this table and came back.** It was taken out once: a
flag read by nothing and asserted by a test, which is how a later change comes
to be written against a promise the code never kept. The rule then was that it
returns when the promise is kept. Engine `d5e318c` publishes a full serialized
account per block for pages an API caller keeps warm, and `api/live.py` asks,
reads and serves it, so it is back.

### `enforce_address_limit`

The integration tests found this the day it was added: they build two- and
three-address bundles for a caller with no tier and started failing with 400 -
precisely what a real unentitled caller would have met on deploy day. That is
what shadow mode is protecting against, and it is why this limit shadows on the
same switch as the permission gate rather than on one of its own.

`DEFAULT_BAND` exists only because the gate shadows: an unentitled caller is
let through and still has to be given some answer.

The Asastatser band deliberately keeps the 60-second cached path. `DECIDED.md`
records that as intentional rather than an oversight: freshness is
Professional's whole advantage over it.

---

## website/api/authentication.py

### Module

**Why not the two options the library offers.** Rotating `SIMPLE_JWT_KEY`
invalidates every token at once - `WIDGETS_API_TOKEN`, the token baked into the
published mobile app, and every third-party integration - which makes it
unusable for the case it would be needed in. `token_blacklist` is the
documented alternative and is the wrong shape: a table and a lookup per
request, covering *refresh* tokens by default rather than the access tokens in
circulation.

The move to `JWTAuthentication` already pays for a profile read on every API
request, so the `iat` comparison is free by comparison.

---

## website/api/widgets.py

### `page_key_from_addresses`

Added 2026-09-24, after two different callers computed this key two different
wrong ways. The alerts widget stored the space-joined address list, so
`payload_for` read `lvp:<ADDR ADDR>` - a key nothing publishes - and every
alert on a multi-address bundle silently never fired; past 128 characters the
rule could not be saved at all and the reader got a 500. `api.live.page_key`
had the mirror of it, returning the path's value for a single address, so a
bundle hash naming one address asked for a key the engine never writes and the
API caller silently never saw a snapshot.

The engine's rule is `bundle_from_addresses(addresses) if " " in addresses else
addresses`, in `utils.transmitters._live_page`. It depends on the addresses and
never on the path.

---

## website/api/live.py

### Module

**Why a second published thing exists.** The live pass already published a diff
for browsers (`lvp`). A REST caller holds no rendered page, so a diff is not an
answer to its first request at all. Engine `d5e318c` added the full serialized
account (`lvn:{page}`), gated on membership of `lva` so that it is built only
for pages somebody is paying to keep warm.

**Why subscribing and capping arrived in the same change.** Before this module,
an API request cost the engine nothing per block - `website/api/` wrote none of
the live keys - so a cap on API callers would have refused the heaviest of them
for no saving. That is where `post-deploy/NEXT-unified-budget.md` stopped its
step 3. Asking for a page to be kept warm is what makes the cap bound something
real, so the two had to ship together.

**Why `lvn:` may not grow a wrapper.** 2026-09-23: the engine briefly wrapped
the snapshot as `{"holdings": ..., "account": ...}` so the browser's regroup
path could tell which fingerprint it had. That changes what an entitled API
caller receives, and the engine and the website sync separately - an engine
deployed a few minutes early would have served every Professional caller a
shape their client had never seen. Replaced by a second key, `lvnh:`, the same
day. Anything else the browser needs *about* a snapshot goes beside it too.

**Tier scope.** Professional and up. `api/tiers.py` says freshness lands in its
table when something serves it, and this is that something; Asastatser keeps
the 60-second cached path unchanged.

### `_warm_set`

2026-09-20: a module-level `from widgets...` import here took the whole site
down. The widgets repo syncs separately from the frontend, so "the frontend is
ahead of the widgets" is an ordinary state of the world for minutes at a time.
The import made `api.views` unimportable, which made `config/urls.py`
unimportable, which 500s every page rather than the one feature that wanted the
module.

### `SUBSCRIBED_KEY` / `API_WARM_KEY`

The scoring scheme is the whole subscription model, and it was chosen so that
there is nothing to unsubscribe. A member is scored by the unix time it was
last asked for, and the engine only reads back members inside a 90-second
window, so a caller that stops asking stops costing the engine anything without
any party having to notice or clean up. The widget writes `lvx` the same way
for the same reason: a reader who closes a tab simply stops polling.

### `SNAPSHOT_HOLDINGS_PREFIX`

Added 2026-09-23 as the second half of the `lvn:`-shape decision recorded under
Module. The first attempt put the fingerprint inside the snapshot; this is the
version that keeps the API contract fixed.

### `subscribing_enabled`

Ships inert, like `API_TIER_ENFORCED` beside it. Subscribing starts costing the
engine per block the moment one entitled caller makes a request - there is no
ramp - so it waits on the engine publishing being deployed and on the
shared-token question being settled.

### `is_shared_token`

`FINDING-shared-token-vs-per-account-limits.md` reaches the conclusion and
`RUN-mobile-token-swap.md` §4 states it as a rule: the mobile app stays on the
cached path and never subscribes. It ships one baked credential for 80 client
addresses with no login, so its account is a population rather than a reader.
Written as an explicit exclusion rather than a tier check, because a tier check
that happens to exclude it today stops doing so the moment somebody upgrades an
account. `WIDGETS_API_TOKEN` has the same shape and belongs in the same list.

### `subscribe`

**Why admission is all-or-nothing.** Option C during the tier design was to
keep part of a bundle warm and serve the rest from cache. That produces a
response where some rows are block-fresh and others are a minute old with
nothing in the payload saying which, which is what ruled it out. `evict=False`
is the same decision in code: the API refuses rather than pushing another of
the reader's pages out, because a machine consumer wants to be told, while the
browser's half evicts because a tab going static beats an error nobody sees.

**An unresolved bundle hash used to reach `lvx`, 2026-09-24.** `api/views.py`
computes `addresses` as `"" if len(bundle) == ADDRESS_LEN else
check_bundle_addresses(bundle)`, and `check_bundle_addresses` returns `""` on a
cache miss — so a bundle hash nobody can resolve produces exactly the same
falsy `addresses` a single-address request does, and `addresses or value` then
fell through to `value`, which for a bundle request is the 40-character SHA-1
hash. `enforce_address_limit` was skipped on that path too, being guarded by
`if addresses:`.

The engine's live pass then called `fetch_account("<40 hex>")` on it every
block, which reached `box/reti.py:_box_name_for_address` and raised
`WrongKeyLengthError: key length must be 58`. Two such members sat in `lvx`
from somewhere between 09:28 and 11:11 on 2026-09-24 until this was fixed on
2026-09-25.

No reader saw a wrong figure — a page that raises falls back to the cached
answer, which is the right answer for a bundle that does not resolve. The
damage was noise: the liveserver's `appstransmitter` log went from ~330 KB per
two-hour rotation to ~8 MB, 5,053 WARNING lines against 379 INFO lines, about
96 MB a day of one repeated traceback, plus two wasted `fetch_account`
attempts a block.

Found by reading the liveserver logs, not by any alert. The tell was the page
label: `_live_page` logs `addresses[:6]`, and `6F50FC` and `9F055C` both
contain `0`, which is not in the base32 alphabet an Algorand address is written
in. Every page that succeeded in the same file had a base32 label.

### `stamped_snapshot`

Added 2026-09-23 for the live widget's regroup path, which re-renders one venue
group instead of reloading the address page. The fingerprint has to be the one
the snapshot describes: writing the *published* fingerprint onto a page
rendered from an older snapshot leaves wrong rows with no mismatch left to
notice them. Read in the same `MGET` as the account for the same reason.

---

## website/api/position_id.py

### Module

**What the six fields are worth, measured.** On the real 76-asset bundle they
distinguish 185 of 190 positions. The remaining five are not merely hard to
tell apart, they are identical in type, name, provider, code and link: two Pact
ALGO-ASASTATS liquidity positions, two Lofty AMM entries, two Cometa stakes,
two Gora.fi validator delegations.

Two of the five are recoverable at this layer. A Pact liquidity position
carries a ``Source LP token`` in its ``linked`` data and the two hold different
tokens - 1129173576 against 2757667448 - so promoting that asset id into the
identifier separates them and takes the bundle to 187 distinct ids.

The other three need a discriminator from the provider: an application id, an
escrow address, a position index. They are flagged rather than papered over.

### `position_id_from_fields`

The live pass works from the engine's own structures because serializing an
account every block per page is the cost that design exists to avoid. Both
paths meet at `_parts`, and the test suite pins that against the real bundle
rather than trusting it.

### `identifying_link_ids`

"A Pact liquidity position is only distinguishable by its LP token" is written
down once, here, rather than in the engine.

---

## website/api/main.py

### `fetch_and_serialize_account`

**Why the annotation sits at this layer.** Before it did, the address page
rendered every position without an identity - no ``data-pid``, and therefore
not one position-pin control on the whole page. `pins.js`, the pinned band and
the whole position-pinning feature were dead against the real backend while
passing every test, because the fixtures annotated themselves.
``integration_tests/test_address_dynamic_integration.py`` is what found it and
is what keeps it found.

---

## website/api/client.py

### `_request`

Opening an NFT collection while the engine was restarting answered a 500 rather
than the "could not be loaded" the template already carries, and the same held
for every other caller in this module: they all catch `BackendError` and a
transport failure was not one.

### `fetch_collection_items`

The re-hash was added after a reader's NFT collection silently never filled.
The *page* renders for an old bundle bookmark because
`api.main.fetch_and_serialize_account` normalises the hash, while this call
400s underneath it - 44 times in one day on a single page, once a minute.

---

## website/api/views.py

### `_etag_for`

**Why an ETag rather than an encoding trick.** `ANALYSIS-bandwidth-lever.md`
measured the real lever and it is poll rate: 22x between block-rate and
60-second polling, against which no encoding competes. This bounds the caller
who polls faster than blocks and nothing else - a re-price moves some figure
most blocks even when the total moves 0.0003%, so a block-rate poller still
gets a changed body.

### `AccountView` (the warm header)

`NEXT-unified-budget.md` specified a 429 when a caller is over their warm-set
cap, on the reasoning that a machine consumer wants a status code rather than
stale data. Half right: they are entitled to the data and asked only for more
breadth than their plan keeps warm, so refusing would turn a working
integration into an outage. The answer is served and the fact is stated
instead.

`request.user` being absent on a bare WSGIRequest has now caused the same
would-be 500 twice in this file, two lines apart. `enforce_address_limit`
learned it from a unit test first.

### Module

`ValidationError` sat imported and unused here after the address refusal moved
to `api/tiers.py`; removed 2026-09-24.

---

## website/api/helpers.py

Nothing recorded. The module is data shaping: no comments and no prose
docstrings.

---

## website/api/structs.py, urls.py, data.py, widgets.py

Nothing recorded beyond `page_key_from_addresses`, above.

---

## website/utils/layouts.py

### Module

The registry follows the same shape as :data:`EXPLORERS` and the swap-router
discovery: joining the table is how a thing becomes selectable. The difference
is that every other preference on the settings page is a single gate - you may
choose an explorer or you may not - while layouts are handed out in stages.

**Why a lapsed subscription loses the layout but keeps the explorer.** Every
explorer is worth the same, so a saved one keeps applying; the layout *is* the
subscription benefit, so it does not.

### `layout_for_user`

It used to return the key paired with a presentation modifier, from when the
page was one template that varied by attribute. Callers now look up whichever
of `layout_template` and `layout_compact` they need.

### `locked_layouts`

Naming the tier a locked layout needs is the same courtesy the explorer section
pays by naming Intro.

---

## website/utils/charts.py

### Module

The six `for i, item in enumerate(rows)` loops each used to open with
`if i == count - 1: break`, and every one was a no-op: `count` is the length of
the list being iterated, so the loop ends on that index anyway, and the only
statement the break skipped is already false at that index.

It was not harmless. The loop could never end by exhaustion, and the guard
above each one makes the list non-empty, so the exit arc was unreachable:
coverage reported six partial branches no test could close, and a real gap in
this file would have been indistinguishable from them.

---

## website/utils/helpers.py

### `canonical_bundle`

`bundle_from_addresses` became sort-and-dedupe over the address set at some
point, and visitors who saved a bundle URL before that still arrive with the
hash it produced then.

Resolving through the cache rather than asking callers for `addresses` kept
this to a one-line change at each call site; threading the addresses through
would have touched four signatures to answer a question the cache already
holds.

---

## website/utils/cache.py

### `cached_live_holdings`

This is the one fact both services agree on, which is why it keys the rendered
address page as well as the widget's reload decision.

### `nft_floor_price`

Allo is the default explorer and the historical hard-coded provider.

The two payload shapes are a deliberate split: the closed page only ever needed
the number, and the listing around it was a quarter of an NFT record's
serialization cost.

Which caller multiplies the price by the item's amount diverges, and predates
the light payload: `utils.charts._nftfloor_totals_from_serialized_data` does,
`core.templatetags.core_extras._collection_totals` does not. Not this
function's to settle.

---

## website/utils/userhelpers.py

### `liverefresh_terms`

The address bands belong to the widget's manifest. This exists only so the
settings page can put a label on them without importing a widget's internals.

---

## website/core/views.py

### `service_worker`

`index_file` above already serves `robots.txt` from the root this way; this is
the same trick with a different content type.

### `AddressView._live_holdings`

The fingerprint is what lets a live page show an asset that has just arrived.
An out-of-band swap reaches only an element the page already has: a bought
asset has no row to land in, a sold one is never mentioned and its row stays as
it was. So the widget answers a change to it with a reload - and a reload
served out of a `cache_page` entry built before the change would show the same
stale rows, which is why the fingerprint is in the key.

Every page nobody watches keys exactly as it did before, at the cost of one
Redis field lookup.

### `AddressView.get_context_data`

**Why only the layout may be reader-derived.** Everything else about the reader
- their addresses, their router, their subscription - is shared between
signed-in readers by the cache entry. `core/tests/test_address_layout.py` holds
the line.

**What the light payload bought.** Measured on a 7,002-NFT account: NFT
serialization from 0.499 s to about 0.126 s. Every collection and item is still
present; what each record drops is the listings and purchase history only an
opened collection shows.

The engine sizes admission by the reader's permission rather than by a
per-minute limit that punishes a lone reader on an idle box. See
`core.views.reader_permission` there.

### `preferred_linked_address`

Alphabetical order was the previous rule and correlates with nothing at all. On
a bundle page it silently picked whichever of the reader's accounts happened to
sort first.

### `SwapEntryView`

**The 2026-09-13 report.** The Dust Sweep button was missing in a normal window
and present in a private one. An old heuristically-cached copy of this partial
holds old content-hashed URLs and keeps loading the old scripts indefinitely,
which is why `never_cache` is on it - the same decorator the widgets' own
router endpoints carry.

**Why the swap marker carries a list and not just a guess.** The guess alone
was wrong on a bundle: it opened on the profile's primary, so a reader
connected to the bundle's *other* address was shown that other account's
holdings. Nothing unsafe - the Swap button stays disabled unless the wallet
owns the from-address - but the holdings, balances and percentage buttons were
all somebody else's.

The ASA Stats router's endpoint URLs were absent entirely until they were
added, which is why selecting our own router on an address page answered "this
deployment has no ASA Stats router endpoint".

### `NftCollectionItemsView`

A page showing 7,002 NFTs opens almost none of them, which is the whole reason
the payload is split in two.

---

## website/core/templatetags/core_extras.py

### `identicon`

Every account has one on the day it is created, including the
wallet-authenticated majority who would never have a social avatar, and there
is no image to host, resize or moderate. It is also the honest picture for this
product: what identifies a row here *is* its addresses.

Five columns rather than the more common eight - at the 32px this is drawn at,
eight columns is a texture rather than a mark.

### `program_groups`

The reference address groups 18 LP positions across five venues under one
"Liquidity" heading, because that is what `program.name` says for a liquidity
position. It is a useful grouping and an honest one; calling it a venue
grouping would not be.

Design 1 renders the same programs ungrouped, which is why the grouping is
presentation rather than payload.

### `position_band`

**Why the band and the filter must agree exactly.** A reader who presses
"Staked" and sees a balance row has been told the band was lying. The category
has to be known per position and `utils.structs.Consolidated` arrives already
summed, so the rule is reproduced here.

The deliberate difference: `_balance_totals` uses `next(...)`, so a second
`Balance` position on the same asset contributes nothing to the balance total,
and the `defi` comprehension excludes every `Balance` position - so that second
one lands in no category and is missing from the band. This filter calls it
`balance`. The reference payload has no such asset, which is why the two agree
today; if one appears, the band under-reports and this filter is right.

### `breakdown_key`

Three pairs of positions on the reference bundle are genuinely
indistinguishable, so `position_id` gives each pair one identifier and flags
it. The markup already declined to put `pq-`/`pv-` ids on those; the breakdown
panel did not, so expanding one position opened the other one's breakdown.

### `defer_items`

Measured on one real account - 1,990 collections, 28,008 NFTs - the rendered
items were 19.3 MB of a 22 MB page and 152,294 elements the browser had to lay
out before it would scroll.

---

## website/core/models.py

### `Profile.api_tokens_valid_from`

`token_blacklist` would have added a table and a lookup per request, and by
default covers refresh tokens rather than the access tokens actually in
circulation. Rotating `SIMPLE_JWT_KEY` invalidates every token at once,
including `WIDGETS_API_TOKEN` and the one baked into the published mobile app.
Neither is usable for a single leaked credential.

### `Profile.can_access_fold_setting`

The address page's cache key is `layout-{layout}-e{export}h{historic}-{holdings}`.
Folding a fourth boolean into it would double the entries for every address,
and what that buys is stopping a reader hand-editing their own browser storage
to see more of their own rows. Not worth halving the hit rate of the cache that
heavy pages depend on.

### `LiveAllowanceBucket`

**Why the free tier is keyed by address and Intro by reader.** An allowance
bound to an account is bound to the cheapest thing in the system - accounts are
free and need no email - so a hundred of them would be a hundred allowances.
Bound to the address, getting more free time means splitting a portfolio, which
costs fees and minimum balances and fragments the combined view that was the
reason to watch. The abuse has to destroy the thing it is abusing for.

A paying reader is not what that defends against, and per-address would hand an
Intro subscriber four hours for every address they open, which is no limit at
all.

**Why the row exists at all when Redis carries the spend.** Redis is allowed to
lose things - an eviction, a flush, a failover. For a daily allowance that
costs a reader one day; for a refilling bucket it would hand every key a fresh
grant. The failure mode of the anti-abuse mechanism must not be the abuse.

---

## website/walletauth/crypto.py

### Module

Ported from the Rewards Suite's `utils.helpers.verify_signed_transaction`, with
Falcon-1024 (`pqsig`) verification added. Two deliberate differences from that
reference: the domain-separation prefix is named rather than written as a
literal, and the caught exceptions are broadened because this is called
straight from the verifier rather than from inside a view's blanket
`try/except`.

### `verify_pq_signed_transaction`

**Why it asks a node instead of verifying locally.** The first implementation
used `falcon_python.Falcon1024`, which is standard, *randomized* Falcon-1024.
Algorand's post-quantum accounts use a deterministic variant, and Algorand's
own `deterministic.h` records the three ways they differ on the wire: the
deterministic signature drops the 40-byte nonce, adds a salt-version byte, and
changes the header from `0x3A` to `0xBA`. No message preimage and no header
fix-up bridges that - the verifier was running a different algorithm on an
encoding missing a field it requires. `~/claude/post-quantum/FINDING-falcon-mismatch.md`
has the working.

There is no Python binding for the deterministic variant. There is a correct
implementation in every algod node.

**It also outlives this scheme.** The `pqsig` envelope is built to carry others
- `f5`, Falcon-512, is defined and reserved - and a node-side check supports
each the day the network does, with no new binding to build.

The re-encoding diagnostic exists because this module has already taken the
detour once: a mismatch between the bytes the wallet sent and the bytes the SDK
re-encodes fails the signature, which reads as bad cryptography rather than as
an encoding problem.

---

## website/walletauth/management.py

### `is_bootstrap_promotion`

The branch exists for accounts whose `Profile.address` predates the
linked-address registry. Linking that same address creates a *non-primary* row,
because `link_address` sees `Profile.address` already set - so the account has
a proven address and no primary, and step-up can never be satisfied. Removing
the bootstrap path strands them.

---

## website/walletauth/verifiers.py

### `EvmXChainVerifier`

The xChain logicsig's own on-chain scheme is EIP-712, which matters when
spending from the account. It does not matter here, because proving control of
the EVM key is what proves control of the derived Algorand account.

---

## website/widgethost/registry.py

### `swap_endpoint_urls`

Written because the address-page modal did not carry these at all. The router's
own shell page has always rendered `data-quote-url`, so the ASA Stats router
worked there and failed everywhere else with "this deployment has no ASA Stats
router endpoint" - a message about configuration for what was two missing lines
of context.

**Why the optional URL is resolved separately.** `reauthorize` was added to the
dict inside the same `try`. On a deployment whose widgets are a release behind
- which is every deployment for as long as the second repository takes to ship
- resolving it raised `NoReverseMatch` and the `except` discarded `quote_url`
and `group_url` with it. The swap panel then rendered with no endpoints and
refused every quote: one optional feature taking the whole router down, in
production, for a URL nothing needs until a wallet rewrites a group.

### `swap_sdk_static`

A router with no bundle turned the per-user partial into a 500 under
`ManifestStaticFilesStorage`: no marker, no modal, no `swap.js`, and a Swap
button that fell through to its no-JS `href` and navigated. Development uses a
storage that returns the URL and lets the browser 404 it, which is why nothing
caught it before production.

---

## website/nameservice/

`anssdk/` is a vendored third-party SDK. It is excluded from black, isort and
ruff: every finding in the package is inside it, and fixing them would be
editing an upstream copy to satisfy a convention it never agreed to.

`nfd.py`, `ans.py`, `main.py` and `xchain.py` carry no history worth moving -
section markers and step comments only. `xchain.py` is excluded from black for
the same reason as the fixture files: one line of it is a 2,598-character data
literal.

---

## website/permissiondapp/ and website/widgets/

Submodules, each with its own repository. `widgets/` gets its own logbook at
`website/widgets/docs/logbook.md` rather than entries here; `permissiondapp/`
is out of scope.

---

# Templates

The same rule as for the Python modules. A template comment stays when a
reader editing the markup would otherwise break something they cannot see -
an attribute a script binds to, an id a fragment swaps on, an element another
widget replaces whole. Everything else is here.

---

## website/templates/snippets/dynamic/asset.html

### Module

**Why a `<details>` and not a button and a panel.** Design 1 uses the latter.
This one works with the script disabled, the open state is the browser's to
remember, and a screen reader is told it is a disclosure without being told so
twice.

**The header is five rigid cells** - grip, tile, identity, value, pin - and the
fourth is the money column, `--col` wide, the same width the venue subtotals and
every position row inside use. Below 620px they cannot all fit and the
stylesheet drops to two rows with the value under the name; the media query in
`input.css` carries the measurement behind that number.

**Why design 1's `.fitem` and `f<id>` are reused rather than renamed.** They are
what a reader's saved order is remembered against, so reusing them is what lets
an arrangement survive switching designs.

**Why the sort keys are attributes.** `toolbar.js` sorts, filters and re-cuts
the list in the browser. Reading the keys back out of the rendered text would
mean parsing "1,234.57", whose separator is locale-dependent, against a figure
that is already rounded - so a sort would silently tie rows that differ.
`data-val` existed for the currency switch for exactly this reason; the other
three are the same idea.

`data-search` is deliberately not the card's `textContent`, which includes the
asset id, decimals, total supply and every provider link in the closed body:
typing "6" would match most of the page.

### The header controls

There was a shared `entry_controls.html` snippet wrapping the grip and the pin.
It was written for design 1 back when the controls were going there, nothing
included it once design 1 was restored, and a wrapper is wrong here anyway -
each control is a named grid area and a wrapper collapses both into one cell.

The prototype puts a dismiss control in the pin's cell, hiding an asset from the
list. That is a separate feature and is not built.

### `assetamount` and the unit span

**2026-09-19, live for about an hour.** The asset's own unit was wrapped in
`<span class="u unit">`, which looks like styling and is not: `paintUnits`
selects `.dynamic-page .u.unit` and writes the *display currency* into every one
of them. Every row of every non-ALGO asset read "0.1022 ALGO" where "0.1022 g"
belonged. A class here is a subscription to somebody else's behaviour.

The `q` span carries no class, because it inherits the cell's styling and a
class would be a name that does nothing and still has to be de-collided against
DaisyUI. `q` for quantity: `v` is the value and `.amt` is taken - it is the
value span on a position and `pins.js` reads it.

The band above follows the opposite rule: `bandtotal` keeps its unit *inside*,
precisely because `address.js` overwrites that element wholesale. Which element
the swap replaces is what decides where the unit goes.

### `assetvalue`

`data-sort-value` on the row was a stale sort key until `toolbar.js` was pointed
at this span's `data-val` instead - the same unrounded quantity, swapped every
block, with the row attribute as the fallback when the cell is missing or
unreadable. A sort after an hour of updates now agrees with the column beside
it.

### Total supply

Read `amount_repr` until it was noticed being wrong by orders of magnitude
against the same asset in design 1: ALGO's ten billion rendered as ten thousand.
`amount_repr` divides by `10 ** decimals` and is right everywhere else in these
templates because everywhere else is a holding, which the chain reports in base
units. `asset.total` arrives already scaled.

### The Swap entry

Placed with the asset's own facts rather than at the foot of the row, where it
sat below every position and every provider link - a scroll away from the thing
it operates on.

**Design 1's inline panel is deliberately not copied.** It carries a
`swap-panel-<id>` div for `handleInlineSwapClick`, which reads a
`data-swap-target` attribute no template sets, and which is not registered as a
listener either. Only `handleSwapModalClick` is. The panel is vestigial there
and would be dead markup here.

### `programgroups`

Positions are grouped by venue because a reader holding the same asset in four
places is asking how much of it is on Tinyman, and a flat list makes them add it
up themselves.

A position opening or closing used to reload the whole page: a fragment reaches
only elements that already exist, and the value fragments carry figures rather
than rows. Re-rendering the group from this markup is what makes the heading,
the count and the subtotal right at once, without a second copy of the markup in
JavaScript.

### The group heading

Moved into a venue card, a group named by its venue would be a column of
identical "Wallet balance" headings with no way to tell which holding each one
is. Both headings render and the stylesheet picks, so the switch cannot get out
of step with where the group sits - which a script writing the text would
eventually manage.

A group of one had the same figure twice, three lines apart: the subtotal beside
the venue and the position's own value under it. They cannot differ, because
with one position the subtotal is that position.

### The position counter

Two ambiguous positions in different groups collided exactly as the shared `pid`
did, because positions are a loop inside a loop over program groups and the
inner counter restarts.

---

## website/templates/snippets/dynamic/position.html

### Module

**Why the row's class is `.position` and not the prototype's `.pos`.**
`static/js/pins.js` and its jest suite already address positions by that name
and are covered to 100%. A cosmetic rename would churn a tested engine to no
reader's benefit. The prototype is the spec for the design, not for
identifiers.

**Why the two link idioms have to be distinguishable at rest.** A reader
deciding where to click has not pointed at anything yet. `.out` underlines on
hover; `.tdist` is dotted at rest and resolves to solid under the pointer.

**Why `data-pid` does not hash the amount.** The amount moves. Hashing it would
restabilise nothing while destabilising every position that never changed.
Three positions on the reference bundle are genuinely indistinguishable, which
is what `data-amount` and `pid_ambiguous` exist for.

### `counter` and the breakdown key

This template's header carried a "known collision, not fixed here" note for as
long as the breakdown id was `prog.pid|default:counter`: ambiguous positions
shared an element id, so expanding either toggled whichever `getElementById`
reached first. Substituting `counter` outright was worse - it is the grouped
inner loop's counter, so it restarts at 1 in every group and collides within a
single asset.

**Closed** by `breakdown_key` plus a two-number counter from `asset.html`
(`"<group>-<position>"`, namespaced by asset id). Positional keys are acceptable
for this one thing and nowhere else in the feature: a breakdown panel opens and
closes inside a single rendered page, so a key that changes on the next render
costs nothing, while a pid that moved between renders would silently move a
reader's pin.

### `positionamount`

**2026-09-19.** Nothing inside a position carried an id, so no fragment could
reach one and a full reload was the only thing that ever updated a position. A
row's aggregate would move while the "Wallet balance" inside it sat at its
rendered figure.

---

## website/templates/snippets/dynamic/collection.html

### Module

A collection is a holding, so it uses the asset card's shell. Giving it its own
layout would break the one thing this design promises.

**The `.nft` tile modifier was a collision.** Design 1 owns `.nft` and pairs it
with the colour slot in `.nft.cN` rules, which were landing on the collection
tile and setting a `--stripe` nothing here consumes. Renamed to `.collection`.

`.cid-meta` carries the floor/estimate split as a two-part bar because it is the
one fact about a collection a single figure cannot express: the estimate is what
the section totals, the floor is what a marketplace will pay today, and the gap
between them is the risk. A collection whose floor is most of its estimate reads
as solid; one where it is a sliver reads as mostly hope.

### The `hx-get`

**htmx 4 has no `from:` modifier.** It was
`hx-trigger="toggle once from:closest details"` on the inner div: the string
never bound, the toggle never fired, and opening a collection fetched nothing.
Three browser tests caught it and nothing else could, because the markup is
still valid HTML and the card still opens. Moved to the `<details>` rather than
respelled, so there is no modifier left to get wrong.

### The header cells

The grip cell was empty while the space it reserves was still there, so a
collection header had an asset's indent with nothing in it.

The tile held the collection's initials for a while, as a stand-in for "a
collection has no logo of its own". Four grey capitals tell a reader nothing
they cannot read in the name beside them, so the one place on the row reserved
for recognition was spending itself on a second copy of the name. The art is
what a reader recognises a collection by, and the first item is on the page
anyway.

### `items-<slug>`

Rendering every item for every collection put **87.9% of one real account's
22 MB page** into markup nobody could see - a closed `<details>` renders none of
it - and then discarded it on open. The measurement is in
`snippets/nfts/collection.html`.

---

## website/templates/snippets/dynamic/toolbar.html

### Module

Filtering 190 positions is a class toggle rather than a round trip, which is why
every sort key and category is rendered onto the rows.

**Two prototype controls are deliberately absent.** A Rows/Cards toggle: that
choice is the layout the reader picked on the settings page, `dynamic` against
`dynamic-compact`, which is a server-side preference and part of the cache key -
a second client-side control would let the two disagree about which design the
reader is looking at. And dismissing an asset, which is not built, so `reset`
has nothing to undo for it.

There was a 95%/99%/99.5%/All control. It was never a setting: it existed to
demonstrate the page with everything on screen, before a load-more did. "Show me
the rows carrying 99.5% of the value" is not a sentence a reader thinks in. Each
section now shows a fixed first batch and offers the next - see
`ADDRESS_INITIAL_ASSETS` and `ADDRESS_INITIAL_COLLECTIONS`.

There was also a spacer between the two halves, as the prototype has, pushing
the right-hand controls to the edge. With a dozen controls the row wraps on any
realistic width, so all it achieved was a gap in the middle of the first line
and two lonely controls on the second.

### `tb-toggle`

`aria-pressed` was all there was for a while: a screen reader was told which of
these was on and a sighted reader was told nothing, because `.ghost` had rules
for rest, hover and disabled and none for the pressed state.

### `tb-refresh`

The title said "about once a minute", was corrected to "after 60 seconds of
inactivity" because that was what the code did - `resetTimer` was bound to
`mousemove` and `keypress`, so any movement put the count back to zero and a
reader who moved the mouse never saw it fire at all - and then went back, once
the code was fixed so that only the *firing* waits for a pause. A reader who
keeps touching the page now gets refreshed a little late rather than never.

---

## website/templates/base.html

### Module

This file is the DaisyUI base standing beside the Materialize one; when the last
page moves off that one, this becomes `base.html`. The eleven-class collision
listed at the top is why the cutover is page by page rather than global.

### The header

Three changes made when the chrome was rebuilt: the primary nav marks the
current section with `aria-current="page"` (the same contract the auth tabs and
the profile sub-nav use, and without it a reader could only tell where they were
by reading the url); account actions were separated from navigation, because
Logout sat in the same row as Home and API and so leaving the site looked like
another destination; and the appearance control, which was an unlabelled circle,
now says what it is to a screen reader and on hover.

**Why `h-14`.** 56px with a 40px logo leaves 8px above and below. The wordmark is
two lines of type in a 605x256 bitmap with no padding baked in, so every pixel of
the bar that is not the logo reads as air around it - at the previous 64/36 it
was 14px a side, nearly a third of the logo's own height.

### The favicon links

`favicon-16x16` and `favicon-32x32` carry `expires 365d`, so a reader who visited
before the 2026-09-05 logo change would otherwise have kept the old tab icon for
up to a year.

Pera Wallet's SDK reads `favicon: ae()[0]`, where `ae()` collects every `<link>`
whose `rel` *contains* "icon". The 180x180 apple-touch-icon is first because it
is the best size of the set for a wallet's connect screen.

### The footer

The old footer was two structures stacked: a column grid, a rule, then a second
row for copyright, legal and the app stores. That split is Materialize's -
`.page-footer` above `.footer-copyright` - and it made the footer read as two
footers, the second an afterthought holding whatever did not fit above.

The copyright now leads the tagline instead of closing the page. As the last line
under the columns it put the one piece of text nobody reads at the end of the
scroll, and gave the footer a second horizontal band.

The liquidity entries were sprite images, fixed at 133x32 with a light background
and both states baked in, so they could not follow a theme and were invisible on
the dark ones.

Each footer column is a heading and its list, so the groups stay landmarks for a
screen reader rather than one flat run of links. Two columns below `sm` is the
only thing that changes on a narrow screen.

### Fonts

Self-hosted: every face is declared in `typefaces.css` and served from
`static/fonts`. Only the pair the active theme uses is downloaded, because a
browser fetches a font file when text actually matches it - so declaring 77
families costs their declarations and nothing more.

---

## website/templates/address_dynamic.html

### Module

**One template for two layouts.** Two files would duplicate every asset row,
venue group and chart in order to change a handful of grid rules.

**Why the charts are SVG and not Chart.js.** Design 1 keeps Chart.js; this page
does not load it. 57 themes an SVG `fill` can follow and a canvas cannot, slices
that are real buttons sharing one filter state, and ~200 KB saved. The full
reasoning is in `frontend/docs/address_page_dom.rst`.

### `bandtotal`

The unquoted-attribute bug: a payload without `pricealgo` made `data-pricealgo`
read `"data-total=216.3"` and `data-total` vanish entirely, so the currency
switch computed the total from `undefined`. Two figures lost to one missing key.

### The header actions

A reader reported not being able to find the CSV export at all: a bare `.btn`
fills with a colour within a few percent of the page background, so on a dark
theme both buttons read as static text.

### The fold control

The venue list sat between the asset list and its fold control, which pointed
`showmore.js` at the empty venue container - so pressing "Show 38 more assets"
revealed nothing and every measurement of a folded row read zero. It degrades to
the right answer through a fallback, which is not where this belongs.

### `venue-list`

Rendering the venue grouping server-side as a second list was the alternative. It
doubles a page that already carries 190 positions, and the two copies would drift
the first time one of them was edited.

---

## website/templates/address.html

### Module

**What the Materialize removal changed beyond styling.** The accordions became
native `<details>`/`<summary>`, so `address.js` no longer initialises anything
and the hook names moved with them: `.collapsible-header` to `.item-header`,
`.collapsible-body` to `.item-body`, and the `<ul class="collapsible">`
containers to `.section-list`. `.tooltipped`/`data-tooltip` needed `M.Tooltip`
to say anything at all and became DaisyUI's CSS-only pair. The icon font went,
which is one fewer font to load and no stray ligature while the page fetches.

The consolidated totals were a Materialize collapsible whose open state had to
be restored by JavaScript.

### The h1

The heading was the number itself, so a screen reader announced "heading level
one, 1,234.56 ALGO" - a figure with nothing saying what it counts, on a page
whose actual subject, the address, sat below it as a paragraph.

Every tooltip other than the total's repeats an amount in the other currency,
which the currency switch gives in one keystroke. Those stay pointer
conveniences rather than a tab stop on each of several dozen numbers.

The money designs need none of this: their `.pricetip` carries no `.tooltip`
class, and `.total-sub` prints the same figure and rate permanently, for
everyone.

### The system warning

It was an `<h2>` carrying red text, which put a heading in the document outline
that is not a section and left the message to be noticed by colour alone.

### The action buttons

A reader reported not being able to find the CSV export at all, on this design
and on the money ones, where it was rendering as text with no edge. The old
Materialize markup was `btn-flat`, so the weak affordance was carried across
faithfully rather than introduced by the conversion.

### The filter row

These controls sat bare between the totals card and the first asset row, so the
one region a reader operates was the one region with no surface under it. It
read as a gap rather than as a toolbar.

### The swap modal

Included here as well as in the per-user partial, it put two `#swap-modal`
elements and two sets of its controls on the page for any linked viewer. For
anonymous viewers the copy was inert, because the controller is loaded by that
same partial and never arrived.

---

## website/templates/snippets/asas.html

### The load-more rule

It was a magnitude rule: show whatever number of rows accounted for 99.5% of the
section's value, then reveal *all* of the rest in one press. Both halves read as
arbitrary from the outside. The first showed 33 rows on one address and 8 on the
next with nothing on the page to explain the difference; the second made the
control's own promise wrong - "Show 39 more assets" over a button that then
showed thirty-nine, which is an unfold rather than a load-more. The dynamic
designs already used a plain count, so the change was the two designs agreeing.

### The asset header

The icon sits in the middle of the header because that is where the old design
put it: `.icondiv` was absolutely positioned at `left: 50%`, and the conversion
moved it to the start of a flex row instead.

Each program panel used to end with a `<br />` to separate it from the next.
Spacing between siblings belongs to the list that holds them.

### `classicamount` and the unit

The band above follows the opposite rule: `bandtotal` keeps its unit *inside*,
because `address.js` overwrites that element wholesale. Which element the swap
replaces is what decides where the unit goes. See
`snippets/dynamic/asset.html` for the `u unit` incident and the `q`/`v` naming.

---

## website/templates/snippets/asas/program.html

### Module

The `{% templatetag openblock %} with %}` binding of `decimals` was written
after this shape took the address page down with a 500 on 2026-09-18, in
`snippets/nonval.html`. `amount_repr` already answers "0" to anything it cannot
divide by, so a wrong figure on one line beats a dead page.

The template still carries the shape of a phase of work labelled W1-W7: the
distribution-bearing rows starting as `asar` and toggling to `shadow`; non-ALGO
Balance rows structured like generic rows, with the same `tdist`/`data-distid`
toggle and panel rather than a stand-alone provider line; per-row price lines on
distribution sub-rows; "Source LP token" filtered out of linked rows; the
amount line rendered after them; and negative programs - Borrowed, Loss, Debt,
the legacy `ffb`/`afb`/`gab`/`gl` keys - shown as an absolute value in
parentheses and `text-error`, triggered on `prog.value < 0` alone.

### The Balance label

It was green because the Materialize site painted this label in its link colour
and the conversion carried the colour across as the nearest token rather than as
a decision - so the one coloured label on the page was claiming "success", which
is not what a balance is. `text-primary` says "this is the site's colour", is
defined by all 57 themes, and already marks emphasis here through `btn-primary`
and the scroll-to-top control.

### The breakdown panel

Until it was given a surface and a border it was bare text, distinguished from
the summary it belongs to only by position.

---

## website/templates/_swap_entry.html

### The Dust Sweep button

It was a button per linked address, so a bundle page offered several - of which
every one but the connected account is an offer the reader cannot take. A sweep
is signed by one key and a wallet has one active account, so pressing any of the
others built a group that account cannot sign, and the reader found that out at
the signature prompt.

### Alerts

They sit in this partial rather than behind a second htmx request because what
the toolbar says is per-reader - how many rules you keep, how many your tier
still allows - and that second partial would be a second request for a question
this one already answers.

The count badge lives in the toolbar while the panel swap replaces the modal's
contents only, so nothing touched it and the count went stale the moment a reader
added their first rule.

### `id-liverefresh-left`

Rendering a per-reader balance into the shared address-page entry would show
whoever warmed the cache to everybody else. This is the trap the Dust Sweep
button hit; see `dustsweep-button-hidden-by-swap-bridge`.

---

## website/templates/home.html

### Module

Rebuilt on 2026-08-22 from a page that centred every line, spaced with
`<br><br>`, and put each bundle's name *above* the card rather than in it - so a
bundle was three separate things: a centred name, a centred "Historic data"
link, and a wide box whose entire area was a fourth link to a fourth place.
Nothing said which of the three destinations a click would take, and a column of
centred names of different widths has no edge to scan down.

The rail went with the shell. It held one box printing `profile.name`,
`user.username` and `user.email`, which are the same address three times on
every account that signed up with one.

### The account chip

**It was a grey line of text that did not look like anything**: a name and an
email in the same muted colour as the rest of the page, underlined only on
hover, directly under a heading. A reader had no reason to think it went
anywhere, and the profile page is where the subscription address is authorised.

`profile.name` answers "what do we call this reader" - first and last name if
either is set, else the username, else the local part of the email. Naming the
email directly ignored a name the reader had set, and an account without one - a
wallet sign-in has no email at all - fell back through a different chain.

`identicon` draws the mark from the reader's own subscription address: no
upload, no storage, nothing to moderate, and every account has one the day it is
created, including the wallet-authenticated ones a social avatar would leave
blank.

### The sort panel

The radios were two ragged fieldsets with the second pushed down five units, so
its rows never lined up with the first's. As one segmented row, four sort
options plus a label and a Descending toggle pushed past both edges of the card
and clipped the label, because the group's own content sets a floor it cannot
shrink below.

---

## website/templates/snippets/nfts/collection.html

### The deferred item list

The measurement behind `ADDRESS_DEFER_ITEMS_ABOVE_COLLECTIONS`: on one real
account, 1,990 cards carrying a 9,698-character body each came to **19.3 MB of
the page's 22 - 87.9% of it markup nobody could ever see** - and 152,294 `<div>`
elements for a browser to lay out before it would scroll at all. The page never
finished loading.

---

## website/templates/snippets/dynamic/band.html

### Module

The segments and figures became controls in pass 2. Before that the band was a
picture: three drawings of one set of numbers that a reader could read but not
act on.

The charts panel is a `<details>` so that a closed page costs nothing to draw;
`dynamic.js` renders the donuts as inline SVG from the JSON payload blocks, and
design 1's Chart.js is not loaded here at all.

The prototype models the fifth category the same way this does: four entries in
`CAT`, and a separate `showNft`.

---

## Template comments compile into CSS, and can keep a dead hook alive

Found on 2026-09-24 while shortening the comments, by two tests that changed
their answer when prose was deleted.

**Tailwind scans the comments.** `@source` in `input.css` names the template
roots, and the extractor reads the whole file - so a bare word in a
`{% templatetag openblock %} comment %}` block is a candidate class. "a social
avatar would leave blank" in `home.html` is why `.avatar` and `.avatar-group`
had rules in the committed stylesheet; nothing rendered either. Writing the
word "sticky" into a rewritten comment put a `.sticky` rule back the same way.
Keep framework words out of prose, or spell them as part of a sentence rather
than as a bare token.

**`test_template_hooks` was satisfied by prose.** `address.html` explained that
`<ul class="collapsible">` containers had become `.section-list`. That sentence
contains the literal `class="collapsible"`, which is what the test searches
for - so `.collapsible` counted as still rendered, and
`profile-authorize.js`'s `M.Collapsible.init(...)` looked live. No template has
rendered it since the Materialize removal. The dead initialiser is gone, its
three jest tests with it (they built their own `.collapsible` element, so they
passed on a DOM no page produces), and `_template_markup` now strips comments
before searching.

---

## website/templates/snippets/messages.html

### Module

Before this existed, **nine templates each rendered `messages` themselves and no
two agreed**. Six used a bare `alert` with no tag branch, so a failure and a
success were the same neutral box. `export.html` put Django's tag straight into
`class` - `class="success"`, which is not a DaisyUI class - and rendered plain
unstyled list items. `base.html` rendered none, which is why each page had to.

The section tags are skipped here so a full page load does not show them twice:
the htmx post keeps only its `hx-select` fragment, and those sections render
their own from `snippets/messages_section.html`.

---

## website/templates/snippets/dynamic/nfts.html

### Module

This page included design 1's `snippets/nfts.html` unchanged at first, which made
the section a different design bolted to the bottom of this one: its rows are a
three-column flex arrangement with the value wherever the text left room, so the
money column stopped at the assets. A section that opts out of that column is not
a section of this page.

---

## website/templates/base_profile.html

### Module

The profile pages inherited `base_home`'s three-column shape: a breadcrumb rail
on the left, content in the middle, actions stacked on the right. On a profile
page that produced two mostly empty gutters, a ragged column of identical green
pills for navigation, and page actions sitting so far from the fields they
operate on that the relationship was invisible. Every control was the same
weight, so nothing read as the primary one.

---

## website/templates/snippets/theme_picker.html

### Module

Recent is a separate group rather than the list re-sorting itself because a menu
that reorders under a reader makes their muscle memory wrong every time they use
it.

A reader who never reaches the appearance page is not shown a credit for themes
they were never offered, which is why the credit renders there and not here.

---

## website/templates/profile_settings.html

### The fold section

It sits beside the layout preference because both are about how the address page
is arranged, and a reader looking for "how much of my account do I see at once"
looks there rather than under Themes.

### The live-refresh section

The upgrade prompt names the allowance at the point it means something. Every
authenticated reader may switch live refresh on; what a subscription buys is the
limit coming off, and a page that quietly stops later is indistinguishable from
a broken one.

---

## website/templates/profile_appearance.html

### Module

The header dropdown lists every theme by name, which is a list you scan rather
than choose from - "abyss" and "nightfox" tell a reader nothing.

Three tabs replaced one long page: 57 swatches in a single column meant
scrolling past every dark theme to reach a light one, and the typeface section -
an independent axis, and the only gated one - was stranded at the bottom where a
reader had to already know it existed.

Radio tabs so the panels switch with no script: a reader whose JavaScript failed
still gets a working page rather than three headings and nothing under them.

`tabs-lift` is gone. It is DaisyUI's folder-tab style, and it was the one
control on the site that did not match the rest. What replaced it is the login
modal's segmented control, which is itself the swap modal's `.swap-modes`
written against theme tokens instead of `--swap-*`.

Every specimen renders in the face it offers, for the same reason the theme
swatches render in their own colours.

---

## website/templates/snippets/dynamic/nft.html

### Module

Design 1 lays the same facts out as three columns of running text with the
numbers wherever they fall, and renders "Floor price: 25.00 ALGO" eight lines
from the estimate it should be read against. None of these numbers means
anything alone: an estimate above a floor and one below it are the same number
and opposite news.

The "best offer" line shows only when it beats the last purchase, because on the
reference address the two are the same transaction for most items.

---

## website/templates/profile_authorize.html

### Module

The page now states the two routes before offering either, rather than
presenting the wallet cards and leaving the by-hand fallback to be discovered
inside a collapsible with no lead-in. That collapsible was Materialize's, and
nothing on the page initialises one any more.

What else changed in that pass: `<blockquote>` was used for addresses, though
nothing here is being quoted - the same call was already made for the historic
page, where `test_historic_assets_template.py` asserts the element is gone. The
messages block carried four colour classes at once (`badge-outline bg-neutral
text-neutral-content text-base-content/60`), so which one won depended on source
order, and carried no `role`, without which a message appearing after load is
announced to nobody. `<!-- HTML comments -->` shipped three banner rules to every
reader. And there was a `<br><br>` before the check button, above a 7/5 grid
whose right-hand column held one button.

---

## website/templates/base_bundlename.html

### Module

Rebuilt on 2026-08-22 with the shell. The fields sat in nine of twelve columns
with the actions in the other three, so Save was a third of a page to the right
of the last field it saves, level with the first - and the list of other bundles
was wedged into the rail beside them, which is real navigation in a gutter.

The primary action was previously indistinguishable from Back.

A list that silently omits the current entry makes the reader count, which is why
sibling navigation includes the page you are on.

---

## website/templates/profile_link_address.html

### Module

The two wallet families were two bare `<div>`s in a row with nothing saying where
one ended and the next began. A reader with only an Algorand wallet met a
heading-less empty area below their own wallets and no way to know it was for
something else.

**This template used to hand-roll its own copy of the EVM container, and the copy
was wrong twice over.** It had no `#evm-app-error`, so a reader with no EVM
wallet met an empty box and no explanation - `evmWalletComponent.showNoWallets`
looks for that id and does nothing without it. And it read
`wallet_connect_project_id`, which nothing provides: the context processor
supplies `WALLET_CONNECT_PROJECT_ID`, so the attribute was always empty and
WalletConnect was unconfigured on this page alone.

A second `#app-error` was invalid HTML whose only effect was that a page which
could not fetch its wallet list showed the snippet's banner and left this one
hidden forever.

---

## website/templates/snippets/home_bundlenames.html

### Module

The old card was four links to three destinations with nothing to tell them
apart: the name went to the evaluation, a line under it to the historic widget,
and the entire box below - addresses, size badge and all - was a fourth link to
the edit form. A reader could not know where a click would take them without
watching the status bar.

The filter also read `$(this).children().children().attr('title')`, which was the
literal string "Evaluate bundle" on every row - so typing "eval" showed
everything and the title matched nothing a reader would type. `home.js` matches
on the data attributes only now.

---

## website/templates/snippets/taxfinished.html

### Module

This snippet was still shaped for Materialize, and a reader reported the page
arriving as one undifferentiated column: under Tailwind's preflight the bare
`<h4>` and `<h5>` had no size and no weight, so both headings read as body text.
The redesigned `taxprepare.html` beside it already carried its own classes.

The three buttons were each wrapped in `<div class="w-1/3">` with no flex parent,
so they stacked vertically at a third of the width apiece. The agreement was four
paragraphs separated by `<br><br>` and numbered by hand; it is an `<ol>`, which
is what it always was.

### The contact links

They were four empty `<a>` elements with the label pushed off-screen by
`text-indent: -99999px` and the icon coming from `img/social/social-c.png`, a
sprite sheet no longer in the tree. With the image gone they rendered as four
blank 32x32 boxes: a paragraph asking the reader to get in touch, followed by
nothing to click.

---

## website/templates/profile_addresses.html

### The button hierarchy

Every action was a plain `btn`, so "Remove" - which is irreversible and asks for
confirmation - looked exactly like "Make primary", and "Add address", the reason
most people open this page, looked like neither.

---

## website/templates/snippets/asas/meta.html

### The metadata list

It was a `<dl>` whose children were plain `<div>`s with the label written into
the text, so it announced a list with no terms and no definitions in it - the one
structure a screen reader could have used to read "Total supply" and its number
as a pair.

---

## website/templates/snippets/nonval.html

### The amount

Observed in production on 2026-09-18 against `BNFIREKG…`: a null `asset` in a
filter argument took the whole address page down with a 500. This is the shape
`snippets/asas/program.html` was then guarded against too.

---

## website/templates/base_home.html

### Module

These pages kept the arrangement the profile section left behind on 2026-08-22: a
four-column grid with the content in three of them and a narrow rail in the
fourth, carrying right-aligned breadcrumbs and whatever the page had spare. On
home that rail held one box printing the reader's email three times, and
three-quarters of the column was empty; on the bundle forms it held a list of
other bundles, which is real content wedged into a gutter.

The old shell put the main column first so a phone met the content before the
navigation. A single column does that by construction.

---

## website/templates/profile_api.html

### Module

**The copy controls were dead.** `site.js` binds `copyToClipboard` to `.copy` and
copies `$(this).prev()`; both clipboard spans here carried `cursor-pointer` and
no `.copy`, so they said "click me" and did nothing. Three other templates -
`snippets/asas/meta.html`, `nonval.html`, `nfts/item.html` - had it right, which
is why this went unnoticed: the control looks identical and only this copy of it
was inert.

Rebuilt otherwise from a page that used `<br><br>` five times for spacing and put
the tier in a right-hand column opposite the tokens, as though the two were
comparable.

---

## website/templates/profile_account.html

### Module

Rebuilt from a 25-line page that used `<br><br>` twice for vertical spacing and
`&nbsp;` for horizontal, inside a 7/5 column split holding one line of text on
each side. The split was inherited from a denser page and made the tier and the
deactivate link read as two comparable things placed side by side, when one is a
status and the other is the most destructive action in the account.

A solid red button in the middle of a settings page is inviting, which is the one
thing deactivation must not be.

---

## website/templates/snippets/show_more.html

### Module

The rows are in the document already because the payload is in hand by the time
the page renders: a round trip to reveal dust would cost more than the markup
does, and the reader gets an instant answer instead of a spinner.

"Show more" alone tells a reader nothing about whether it is worth the tap.

---

## The Materialize migration is finished

Confirmed 2026-09-24: nothing under `website/templates/` or `website/static/`
loads Materialize, no first-party script reads `window.M`, and every template
extends `base.html` or one of its shells. What remains are prose references and
two legacy stylesheets under `widgets/inhouse/historic/`.

Three template comments still described the migration as under way, each
claiming a Materialize counterpart that no longer exists - `base.html` ("this
file becomes base.html when the last page moves off"), `snippets/modal_login.html`
and `snippets/wallet_signing.html` (both "the Materialize original stays at
<their own path>", a self-reference left by the rename). All three are corrected.

`site.js` still carries two `M.` mentions, both in comments explaining what a
call used to do. `snippets/wallet_signing.html` still explains why
`browser-default` is absent, which is worth keeping: it is a class somebody
would otherwise add back.

---

## website/templates/account/base_auth.html

The Sign up / Log in pair was a Materialize `.tabs` widget, but it never was one:
the two anchors are ordinary links to two different pages, and the child template
marked the current one with `class="active"`.

The wide-screen order - providers left of the form - is the order the old
`push-m6`/`pull-m6` pair produced.

---

## website/templates/snippets/taxprepare.html

Every hint on this page was a Materialize tooltip: `.tooltipped` with
`data-tooltip` and `data-position`, initialised by `$.fn.tooltip()`. That plugin
left with Materialize and `tax.js` guards the call, so **the hints rendered as
nothing at all** - the "Not implemented yet" note on every provider but Koinly,
and both option help texts from `core/forms.py`, were invisible. `.providertip`
went with the plugin call that was its only reader.

---

## website/templates/profile.html

`{{ field }}` was rendered *before* `{{ field.label_tag }}`, which is a
Materialize floating-label arrangement; without it the page read
"2EVGZ4... Address:" - value first, label after.

The widgets in `core/forms.py` carry no class, so they rendered with no border at
all: the name fields were invisible and only their labels showed.

Every control was a filled button, so Update carried no more weight than Social.

---

## website/templates/index.html

A lone theme switcher floating above the logo made it the first thing on the
page, which is not what it is worth - hence `footer_appearance`.

The provider icons were `{% templatetag openblock %} static %}` calls, but there
is no `static/icons/` directory any more, so nginx's `try_files` fallback had
been quietly serving `empty.png` in place of both.

**Short landscape screens (2026-10-29).** The logo (912×386) fills the 672px
column, so it stood ~284px tall: on a phone on its side (~390px high) it took
nearly the whole screen, and with the keyboard open the field was all that was
left. The user asked for a fix for the website and the app alike.
`input.css` caps `#logo` at `25vh` under
`(orientation: landscape) and (max-height: 540px)` (`width: auto` keeps the
ratio; `margin-inline: auto` because preflight makes images block-level and
the column's `text-center` no longer centres it). Measured in headless
Chromium: 844×390 → logo ~97px, field and Track button in view.
The same query also matches any screen whose *layout* viewport the keyboard
squeezes wider than tall (a WebView that resizes for the keyboard), where the
cap shrinks with it. Chrome and Safari in the browser do not resize the layout
viewport for the keyboard, so there the cap stays at 25% of the full height,
and the browser scrolls the field into view. Whether the app's WebView resizes
(no `windowSoftInputMode` set; edge-to-edge on API 36) is to be checked on the
Redmi. Rejected: hiding the logo while the field has focus, because
`autofocus` focuses it on load, so the logo would vanish before any keyboard.
Tests: `core/tests/test_index_logo.py`, `functional_tests/test_index_page.py`
`IndexLogoTest` (fails until `style.tw.css` is rebuilt).

---

## website/templates/export.html

`mb-10` on the page header is load-bearing: `test_page_headers` finds the header
by it.

---

## website/templates/tokenomics.html

This page had its Tailwind wrappers already - the centred column, `space-y-4`,
the muted body colour - around content still written the way Materialize left it:
every list a run of `&#8226;` characters and `<br>` tags inside one `<p>`. So the
five facts under Token Overview were one paragraph, and that is what a screen
reader announced. The table was a bare `<table>`, browser default, no borders and
no padding.

---

## Smaller templates: what was moved out of them

**`snippets/taxprocessing.html`** — the heading was a bare `<h4>` followed by a
`<br>`, which under Tailwind's preflight is body text followed by a blank line.
Same shape as `taxfinished.html`.

**`disclaimer.html`** — the first page on the DaisyUI base. Its sections were
`row` + `col s12` purely to get one readable column, so they became a capped
measure and spacing utilities: no grid is needed to replace a grid that was not
doing any grid work.

**`account/snippets/already_logged_in.html`** — was a Materialize `.chip` with a
close icon that closed nothing. There was no handler behind it.

**`features.html`** — the lead-in read "ASASTATS is used for:", copied from the
token page's Utility section. These bullets are about the tracker, not the token.
Removed rather than reworded, because every other feature below is bullets with
no lead-in.

**`subscriptions.html`** — the "1. 2. 3." were literal text, so nothing announced
the steps as a sequence and nothing would renumber them if one were added.

**`about.html`** — the pull quote was a line of text in an unclosed paragraph, so
nothing said it was a quotation.

**`bundlename_edit.html`** — deletion was a red link three lines under Save.

**`snippets/evm_signing.html`** — its comment said `data-notice` is styled by
*both* stylesheets so the snippet needs no Materialize/DaisyUI variant. There is
one stylesheet now; the snippet is still the single EVM container shared by the
authorize and link pages, which is the part worth keeping.

**`snippets/theme_icon.html`** — a half-filled circle reads as light/dark at that
size, where a sun or moon would claim a state the control does not always have.

---

## pyproject.toml

### `[tool.black] extend-exclude`

`website/utils/tests/fixtures.py` and `website/nameservice/xchain.py` are
captured payloads and fixture tables whose long lines are single data literals
black will not split; hand-wrapping them only makes them harder to diff against
a fresh capture. `website/nameservice/anssdk` is a vendored SDK and should stay
diffable against whatever it came from.

**The two submodules were added 2026-09-25.** Black picks its project root by
walking up until it finds `.git`, and a submodule's `.git` is a *file* — which
still counts — so given a path inside one it already re-roots there and reads
that submodule's own config. The exclusion covers the other case: a run from
this directory that walks into them, which would format them under this file's
settings and produce a diff in a repository this one does not own.

**This is also why `line-length = 90` had never applied inside the submodules.**
Black fell back to its default 88 there. Measured: 30 of 120 widget files format
differently at 88 than at 90. `widgets/pyproject.toml` now sets 90 explicitly,
which is also what the standalone checkout at `~/dev/widgets` needs, since this
file does not exist there. `permissiondapp/` carries no black config and is
somebody else's code.

### `[tool.isort]`

**This block does not govern `website/`.** isort walks up from each file and
stops at the first config it finds, so `website/.isort.cfg` wins for everything
under it and this one is reached only for paths outside `website/`. Verified
2026-09-25:

    website/core/views.py            -> website/.isort.cfg
    website/widgets/views.py         -> website/widgets/pyproject.toml
    website/permissiondapp/dapp/...  -> website/permissiondapp/dapp/.isort.cfg

The two disagree: `.isort.cfg` has `line_length=79`, no `profile`, and an empty
`known_first_party`, against 90/black/ten packages here. The wrapping style
matches anyway — `multi_line_output=3` plus `include_trailing_comma` is what
`profile=black` sets — so the practical difference is only how early an import
list wraps. Worth consolidating onto one file; not done.

`website/.isort.cfg` already skipped `widgets/*` and `permissiondapp/*` before
today. The globs here repeat that so the two cannot drift.

---

## website/static/js/address.js

### Module

**Why `lastRefreshAt` is armed at `Date.now()` rather than left at zero.** The tick starts at DOM ready, but `initAddress` runs on `window.onload` — after every image, font and stylesheet. On a slow page there was a window where the clock read zero, the refresh was already an eternity overdue, and the first two quiet seconds reloaded a page the reader had only just opened. On a heavy bundle that window is tens of seconds: one reloaded itself twenty-five seconds in, to a byte-identical copy of what was already on screen.

The `#id-liverefresh` guard below cannot cover it, because the marker arrives in a non-cached partial later still — twenty seconds after the document on that same page.

### `wireFetchedItems`

**A collection's items are not on the page until the reader opens it.** They used to be: every collection wrote out every item, hidden inside a closed `<details>`, and the fetch on open replaced them. On one real account that was 87.9% of a 22 MB page — markup nobody could see, and 152,294 elements a browser had to lay out before the page would scroll.

`deferImages` runs once, over the elements present at load, so items arriving later never had their `data-src` promoted to `src` and their art never appeared. That was already true of the design-2 layout, which has fetched on open all along; it is simply visible now that both layouts do.

### `restoreDisplayChoices`

**The live poll ships figures the server rendered, and the server does not know what the reader chose.** `lvp` is one payload per page, shared by everyone watching it, so it can only ever carry ALGO and the full total. The classic fragments swap the band, the `.pricetip` and every changed `span.val` — each one arriving as freshly rendered ALGO — so a reader who picked USD watched it revert on the next block, and one who had turned NFTs out of the total watched them come back.

`setCurrency` and `setTotalNoNft` ran once, at load. That was true for as long as nothing rewrote a figure after load, which stopped being true when real-time refresh shipped.

Only when the reader is away from the defaults: both functions walk every `span.val` on the page, and doing that three seconds apart on a long page for a reader who never left ALGO would be work with no effect. Both are design 1's — they return immediately on a dynamic page, where `toolbar.js` owns this and reads its own keys.

### `repaintClassicLive`

**The classic consolidated card is derived from program rows (2026-10-01).** The live payload already carries changed positions, but the classic layout previously swapped only the asset header, leaving Balance/Staked/Liquidity/DeFi figures and their Chart.js datasets at page-load values. Classic position fragments now carry stable targets; this repaint sums those rows, updates the card, and refreshes the ratio, asset, and distribution charts without touching the dynamic layout.

### `mainAddress`

**Why `toggle` fires on `<details>` and not on `<summary>`.** It fires for keyboard and programmatic opens too — which a click handler on the header would miss.

**Why `.tdist` is scoped to exclude `.dynamic-page`.** The dynamic designs use the same `.tdist` idiom — dotted at rest, opens in place — but hide their panel with the `hidden` *attribute* and carry `aria-expanded` on a real button, neither of which this handler touches. Bound here as well, the two would fight: `dynamic.js` clears the attribute while this adds the `hidden` class, and the panel stays shut with both designs believing it opened.

**Why `scroll wheel touchmove` all call `noteActivity`.** Scrolling is the interaction the guard exists for, and it is the one mousemove does not report: a wheel or a touch drag moves the page without moving the pointer.

### `noteActivity`

**This no longer resets the refresh clock, which is the whole change.** Bound to mousemove and keypress, restarting the count meant a reader who twitched once a minute was never refreshed at all — the reported "120 second delay", which was really "no refresh, ever, while you are at the keyboard". The due time is now fixed and only the *firing* waits for a quiet moment.

### `timerIncrement`

**Elapsed time, not a count of ticks.** The old version added one per second and compared against 60, which a browser breaks in two ways: it throttles a background tab's interval to roughly once a minute, so the counter advanced sixty times too slowly and a tab left open came back an hour stale; and it cannot notice time the machine spent asleep at all. A timestamp is immune to both, and it is what lets `refreshOnReturn` ask one question instead of keeping its own clock.

**Due, but busy, defers rather than cancels.** A reader who is scrolling gets left alone — a reload mid-scroll throws the page out from under them — but the due time does not move, so the refresh happens the moment they settle rather than being pushed another minute away.

**The clock moved backwards.** An NTP correction, a laptop waking with a corrected time, or the reader setting it by hand. Left alone, a stamp in the future makes `now - then` negative, which reads as "just now" forever: the refresh would defer for as long as the jump was, which can be hours. Start the minute again instead, with the reader counted as idle so a due refresh is not held back by an interaction that now appears not to have happened yet.

**Disarmed: keep the clock with the reader.** Ticking the box does not immediately fire a refresh left over from however long it has been off.

**The subscriber poll owns refreshing this page.** It swaps the figures that changed and leaves scroll position, open sections and filters alone; reloading on top of that would throw away the one thing it exists to preserve. The marker arrives in a non-cached partial after load, so this is asked every tick rather than once at startup.

### `refreshOnReturn`

**Asked as "how long since the last refresh", not "how long was it hidden".** The two agree in the ordinary case and differ in the one that matters — a tab hidden for thirty seconds when the clock already stood at forty-five has been stale for over a minute, and only the first question notices.

### `setCurrency` / `setTotalNoNft`

**Design 1 only.** This writes `innerHTML` — number *and* unit — into every `span.val`, which is right for design 1, where the unit is part of the value's own text. The dynamic designs pair each figure with a separate unit element: a sibling `.u.unit` in an asset header, a nested `<span class="unit">` in a venue subtotal. So this rewrote the header to "253.74 ALGO" beside a sibling still reading "ALGO", and destroyed the nested span in every subtotal — on every load, because it runs unconditionally with the stored currency. It also cannot reach a breakdown figure there at all, which is a `<button>` rather than a span.

`toolbar.js` owns currency on that page and writes only the number.

### `checkOpened`

**The entries are `<details>` children of the section container, so the one to reopen is addressed by id and opened directly — no index into a widget's internal list.**

**`.find()`, not `.children()`.** The rows are wrapped inside the section rather than being its direct children — the section carries a heading above them — so a child walk finds the heading and the wrapper and never reaches an entry. The remembered row then silently fails to reopen after a refresh.

### `reloadPage`

Reloads the page and reopens the same accordions by storing open section ids in localStorage before reload.

### `setTotalNoNft`

**Design 1 only, for the same reason `setCurrency` is.** This writes the headline's `innerHTML` — figure *and* unit — reading the currency from design 1's own global `cur` key. On the dynamic page that meant the total was written by design 1 on load and by nobody afterwards: a reader who had ever chosen USD anywhere got a USD headline in a fresh tab, and pressing USD in that page's own toolbar changed every figure except the one at the top. `toolbar.js` owns the headline there.

### `nftShowTooltip`

**Built as elements rather than an HTML string.** The old call handed `unsafeHTML` a concatenated `<img src='...'>`, so an engine-supplied path containing a quote could close the attribute and inject markup. Setting `.src` cannot do that whatever the value.

### `setTip`

**`data-tip` is the attribute DaisyUI's `.tooltip` reads.** This code wrote `data-tooltip`, which is Materialize's and which nothing on this site has read since the conversion — so the total's tooltip was correct as the server rendered it and then never changed again. Switch to USD and it still quoted the ALGO figure and the old rate.

**`data-position` went the same way:** also Materialize's, also dead. DaisyUI places a tooltip with `tooltip-top`/`tooltip-bottom` classes, and design 1 asks for neither, so the writes are simply gone rather than translated.

**An element that wants its tip *announced* points `aria-describedby` at a visually hidden span**, and this keeps that span in step: a tooltip drawn with `content: attr(data-tip)` is not dependably in the accessibility tree, so the hidden text is what a screen reader actually gets.

**The attribute goes on whatever actually draws the tooltip.** On the site that is a `.tooltip` wrapper around the figure — DaisyUI reveals on `:has(:focus-visible)`, so the focusable element has to be *inside* it — and on the historic widget's page it is the figure itself, which carries the widget's own `.htip`. `closest` covers both without either caller having to know which page it is on.

### `toggleDist`

**Found by a stable attribute rather than by `.parent()`.** The control is the value span, and which element it sits directly inside is a layout decision — wrapping those lines in a block, which is what replacing a column of `<br>` tags means, would silently move the shadow onto the wrapper. Not `.closest(".asar")` either: `asar` is half of what this toggles, so the second click would no longer find the panel.

---

## website/static/js/toolbar.js

### Module

**Why the toolbar exists.** The address page is `cache_page`'d and its entry is shared between every reader on the layout, so the server cannot know what this reader has filtered to and must not render it. The state lives in their browser under `view:<path>`, beside the pins and the saved order.

**One state, three drawings.** The allocation bar, the five category figures and the donuts are three drawings of one set of numbers, and all three are wired to the same `state.cats`. A reader who saw the bar and the figures disagree would have no way to tell which one lied, so they are recomputed together, from the same pass over the same rows, every time anything changes.

**The one figure that never moves.** The headline is what the address is worth. No filter, no search, no category toggle may touch it: a reader who hides a category has not become poorer. Everything below it is a subtotal and is free to respond. This file never writes to `.total`.

**How it shares the page.** Three other scripts already own parts of this page, and the toolbar defers to each rather than duplicating it:
- `pins.js` owns the *order*. Sorting does not reorder the DOM directly; it hands `pins.rebase` a new baseline and lets pinning apply on top, so a pinned row stays pinned through a sort.
- `showmore.js` owned the fold and no longer does here. It reveals a whole tail in one press, which is design 1's rule; these designs show a fixed first batch and add one batch per press, so it stands down on `.dynamic-page` and this file folds instead.
- `dynamic.js` owns the donuts. The toolbar hands it filtered slice data and asks it to redraw.

**Currency is the exception, and deliberately:** `address.js` has `setCurrency`, and it is wrong for this page. It writes `innerHTML` including the unit into every `span.val`, which on this markup destroys the nested `<span class="unit">` inside a venue subtotal and leaves the asset header reading "253.74 ALGO ALGO" — the value cell has a *sibling* unit element. It also cannot reach a breakdown control, which is a `<button>` rather than a span. `address.js` no longer touches `.dynamic-page`; the writer here does, and it writes the number only, leaving every unit element alone.

### `readView`

**Field by field rather than all-or-nothing.** A stored view written by an older build is missing whatever has been added since, and discarding the whole thing would throw away a reader's currency because a sort key appeared. Each field is validated on its own terms, so a value that is no longer offered — a removed sort, a category that stopped existing — falls back without disturbing the rest.

**One try for every read.** A store that refuses one refuses them all — a private window, cleared site data, a browser set to block it — so a second catch further down would be a branch nothing can reach.

**An empty stored array is a reader who switched every category off, and is not the same as no stored array at all.**

### `writeView`

**Removing rather than storing the defaults** keeps a reader who has reset from carrying a key that says nothing, and means "has this reader customised anything" is answerable without comparing objects.

**The reader-level settings are stored under their own keys above;** writing them here too would give one setting two homes that can disagree.

### `fmt`

**Exactly two decimals, always.** A money column has one shape, and every figure in it has to be readable against the one above without counting digits first.

This used to widen anything under half a cent to *six* places, on the reasoning that "0.00" reads as nothing owed rather than as a small debt. The cure was worse: it put a six-decimal figure in a column of two-decimal ones, so a 0.004574 sat under a 1,284.02 and read as the larger number at a glance — and it did it for ordinary dust holdings, which are most of what is down there, not only for borrowings. The server has always rendered these cells with `floatformat:'2g'`, so the widening was also the one thing on the page that changed a figure between the HTML arriving and the first repaint.

A holding worth less than a hundredth of an ALGO *is* "0.00" to a reader deciding anything, and the row still names the amount and the unit beside it. If the near-zero cases ever need distinguishing again, the answer is a "<0.01" treatment, which keeps the column's shape; it is not more digits.

### `evaluate`

**One pass, producing everything the rest of the render needs:** which positions are live, which assets keep any, each asset's filtered value, and the four category totals the band draws. Computing these separately is how a bar and a figure come to disagree.

**A position is live when its category is on *and* it matches the query, or its asset does** — typing an asset's ticker should not require every row inside it to repeat the ticker.

**The category totals ignore the category filter**, and that is not an oversight. Two reasons, and the second is decisive. A figure reading "Liquidity 0.00" the moment it is switched off tells the reader they hold none, when what happened is that they hid it — the honest reading is the real number, dimmed. And a bar segment whose width went to zero would have no box to click, so the only way to switch a category back on would be the figure beside it: the control would disable itself. They respond to the search, which genuinely narrows what the address is being asked about.

### `batchFor`

**Its own function because two callers need it and one of them is the label.** `fold` used to read `data-initial` directly to say "Show N more", while `limit` above preferred the reader's choice — so a reader who set collections to 20 saw twenty rows, pressed a control that said ten, and got twenty. The control was lying about itself in exactly the way the label's own comment says it must not, because the two numbers were derived twice from different places.

### `foldSize`

**Read from the same attribute the CSS reads.** `base.html` stamps it before paint from `localStorage`, the stylesheet acts on it for the gap before this script runs, and this function acts on it afterwards. One value in one place: the alternative is the stylesheet and the script disagreeing about how many rows are shown, which shows up as a control offering to reveal rows already on screen.

`"all"` is `Infinity` rather than a large number, so `Math.min` against the row count does the right thing without a magic constant to outgrow.

### `sortNumber`

**`data-sort-value` is the figure the page was rendered with and does not move.** The live refresh swaps the value *span* out of band on every block and deliberately leaves the row alone — swapping the row would close it, discard the reader's drag order and lose anything open inside. So after a while the two disagree, and sorting by value put the rows in an order that contradicted the column beside it.

The span carries the same quantity — both are the unrounded value — so reading it costs nothing and is right whether the page is a minute or an hour old. `data-sort-value` stays as the fallback for a row whose value cell is missing, and for the three sorts that have no live equivalent.

### `order`

**Not applied to the DOM here.** `pins.js` owns the order: it floats pinned rows above the rest and applies any order the reader dragged, and if this file also called `appendChild` the two would each undo the other depending on which ran last. Instead the sorted list becomes the *baseline* it arranges from, and pinning still wins — which is right, because pinning is the reader saying "this one, whatever else is going on".

Name sorts by the ticker and ties break on it too, so two assets worth exactly the same amount do not swap places between renders.

**The served order is the default sort, so restoring it is what "Reset" hands back** — and `rebase(parent, null)` is the only way to get it, because nothing else keeps a copy.

### `paintAssets`

**Read back from the DOM rather than from `view.live`.** `pins.js` has just reordered, and the fold applies to the first N *as displayed*, which is not the order this function was handed.

### `fold`

**Shared by the two sections because they are the same rule applied to different lists** — and because a second copy is how the assets and the collections come to disagree about what "show more" means.

**From `batchFor`, the same source `limit` folds by.** Reading `data-initial` here instead was how the label came to say ten over a control that revealed twenty.

**Nothing folded means nothing to reveal.** Left in the document rather than removed, because the next keystroke may fold rows again.

### `paintFigures`

**Venue subtotals and asset headers are recomputed from the live positions rather than left at what the server rendered:** a reader who has hidden Liquidity is shown an asset header that still counts it, and the numbers stop adding up down the column — which is the one thing this design promises.

**Asset values use `data-val` when no filter is active, the filtered sum of positions' `data-value` when a filter is active (2026-10-02).** When no filter is on (`!state.q && state.cats.length === CATEGORIES.length`), the asset value span carries the current payload value via `data-val`, set by the OOB swap on every poll regardless of caching. This is the only path that yields correct figures on a cached page: the page cache key is the holdings fingerprint, which excludes values — only asset IDs and position identities are hashed. So a re-price with no position change serves a cached page whose positions' `data-value` attributes are stale. The poll sends only changed positions as fragments, so unchanged positions keep their stale `data-value`. `paintFigures` must not sum them. It reads `data-val` instead, which the OOB swap keeps current. When a filter IS active, `data-val` carries the unfiltered total (the reader did not ask for it), while `view.values[card.id]` correctly sums only the visible positions — and the reader explicitly chose to see only those. The stale-position problem does not bite there because a reader who filtered is looking at positions they can see, which the poll reached and `settlePosition` kept current. Either way a non-number counts as nothing: `num(element, "data-val")` and `num(position, "data-value")` both return 0 for `"n/a"`.

**A subtotal over a single row is that row's own figure said twice, three lines apart, and the two cannot differ.** The template leaves it out for a group served with one position; a filter can take a bigger group down to one, so the same rule applies here.

### `write`

**The reason this file has a currency writer of its own.** Every value cell on this page pairs a number with a unit, and the unit is a separate element — a sibling in the asset header, a child in a venue subtotal. `innerHTML` on the value destroys or duplicates it. Only the number is written, and only into the first text node, so an element that holds `12.34 <span>ALGO</span>` keeps its span.

### `paintTotal`

**The one figure no *filter* may move** — a reader who hides a category has not become poorer — but the currency is not a filter. It is the unit the whole page is denominated in, and a page whose every figure says USD above a total that says ALGO is not showing a total at all. That was the reading this file got wrong.

**"Total without NFTs" moves it legitimately**, because it changes *what is being totalled* rather than how it is displayed. It is design 1's setting and design 1's storage key, so the two pages agree.

`.pricetip`'s own data attributes carry both currencies and both totals, so nothing here recomputes from rendered text.

### `paintReadout`

**"Unfiltered" is read off the state, not off the arithmetic.** It used to be inferred from the two figures differing, which is only the same question while the two agree about the address: `shown` is summed from the rows this page was rendered with, and `whole` comes from whatever the live pass last published. Those are two readers of the same account, and when they disagree — a re-price that valued fewer positions, a reload suppressed by the cooldown, a resync still draining — a page with nothing switched off announced "Showing 29.48 USD of 13.89 USD", which is not a filter and reads as the page having lost track of the money.

Reported from production on 2026-09-18, and the engine side of it is real: the live pass published 304.55 and 143.46 ALGO for the same page within the hour. This element is not the place that surfaces it — it exists to say what the *filters* left out, and it now says nothing when they left out nothing, whatever the two totals think.

### `paintBand`

**Applied here rather than only where it is toggled,** so a reader who hid the collections and came back is not handed them again while the figure still reads "off". Every other part of the state is applied on every render; this one was not, and only a reload showed it.

**The NFT figure keeps its served value:** it is not a subtotal of anything the position filter can reach.

**All three from `view.totals`, in one place,** because they are three drawings of one set of numbers and a reader who sees them disagree has no way to know which one lied.

### `toVenues`

**Moved, never copied:** a copy would put a second element on the page with the same `data-pid`, and a pin names a position by that id. Moving also keeps open breakdowns, bound handlers and the position pins working, because they are the same nodes — `appendChild` on an element already in the document relocates it.

**Where each group came from is remembered on the group itself,** so switching back is exact rather than reconstructed.

**The *index* among its siblings, not the sibling itself.** A remembered `nextElementSibling` is only valid while that sibling is still where it was, and an asset holding four venues has all four moved away — so restoring the first one threw, because the node it was to be inserted before had itself been moved. An index survives its neighbours leaving and coming back.

### `toAssets`

**Sorted by where each group belongs before any of them moves,** so an asset holding four venues gets them back in the order the server ranked them rather than in whatever order the venue cards happened to be built. Appending in ascending index order rebuilds the sequence exactly, because `.program-groups` holds nothing but these.

**The emptied cards, not the list's whole contents.** Wiping the list would take a group that somehow has no remembered home with it — and a position row deleted from the page is the worst thing this file could do, because the reader has no way to tell it was ever there.

### `regroup`

**The section still called itself "Assets 76" over a list of venues.** The served text is kept rather than rebuilt, so switching back restores exactly what the template rendered — including a count that is the server's, not this script's arithmetic.

### `paintReadout`

**"Unfiltered" is read off the state, not off the arithmetic.** It used to be inferred from the two figures differing, which is only the same question while the two agree about the address: `shown` is summed from the rows this page was rendered with, and `whole` comes from whatever the live pass last published. Those are two readers of the same account, and when they disagree — a re-price that valued fewer positions, a reload suppressed by the cooldown, a resync still draining — a page with nothing switched off announced "Showing 29.48 USD of 13.89 USD", which is not a filter and reads as the page having lost track of the money.

Reported from production on 2026-09-18, and the engine side of it is real: the live pass published 304.55 and 143.46 ALGO for the same page within the hour. This element is not the place that surfaces it — it exists to say what the *filters* left out, and it now says nothing when they left out nothing, whatever the two totals think.

### `render`

**Structure first, and that ordering is load-bearing.** Switching to venues *moves* the position rows out of their asset cards, so anything that measured before the move would total an asset at zero and hide every card on the page — which is exactly what "Reset view" did until this ran first.

### `paint`

**The poll ships what the server rendered, and the server does not know what this reader chose.** `lvp` is one payload per page, shared by everyone watching it, so it can only carry ALGO and the full total. The fragments replace the band and every changed figure — so a reader who picked USD watched it revert on the next block, and one who had turned NFTs out of the total watched them come back.

### `repaintAfterSwap`

**Recompute derived figures for the default reader too (2026-10-01).** A live position fragment updates the row's `data-value`, while venue subtotals and the allocation figures are derived DOM values rather than wire fragments. Skipping the repaint only in the default ALGO/full-total state left those values stale beside the refreshed headline; the extra pass is required for correctness, not only for currency conversion.

---

## website/static/js/dynamic.js

### Module

**Why SVG not Chart.js.** Four reasons:
1. **Theming.** The site ships 57 themes. An SVG `fill` can be a `var(--color-...)` and repaints itself when the theme changes; a canvas must be handed literal hex at draw time, which is why design 1's palette is hardcoded and why a theme switch cannot recolour its charts without re-reading computed styles and redrawing.
2. **Interaction.** A slice here is a real element with a `<title>`, so it can be hovered, focused and described. Canvas slices are pixels needing hit-testing and a separate event path — which is exactly why `chartClick` is the function the selector contract lists as known-broken. Under SVG that bug class stops existing rather than being ported.
3. **Size.** Around 200 KB of Chart.js for five slices.

**Live chart repaint (2026-10-01).** The live poll updates DOM position values rather than the JSON blocks used for first draw. The toolbar now supplies current asset totals when it repaints the allocation chart, top-assets chart, or assets-by-value chart, including after a previously closed panel is opened.
4. **Accessibility.** A canvas is opaque to a screen reader.

**The payload is unchanged:** the same six `json_script` blocks design 1 emits, in the same Chart.js-shaped `{labels, datasets: [{data, backgroundColor}]}`. Only the renderer differs, so the JSON API and the website keep one source of truth.

**Nothing is drawn until the reader opens the charts panel.** Six donuts of SVG is a great deal of markup to hand someone who never looks at it.

### `CHARTS` order

`nftfloorchart` is deliberately last: it is the least-asked question on the page, and a reader scanning left to right should meet the allocation and the top assets first.

`total` names what the payload's percentages are a percentage *of*, read off the header's own data attributes in ALGO. Four of the five blocks carry shares rather than amounts — `"46.30882653"` means 46.3% of the assets, not 46.3 ALGO — and the legend was printing those bare, so a reader saw a column of figures in the same shape as every other figure on the page and none of them were money. `distchart` is the exception and says so.

### `colorFor`

**Chart.js accepts `backgroundColor` as either an array — one colour per label — or a single string for the whole dataset, and the payloads use both.** Indexing a string gives *characters*: `"#005a34"[1]` is `"0"`, which is not a colour, and the "Top assets" donut was drawn entirely in invalid fills because of it.

**A stacked payload has one colour per *category*, so no colour of its own for a per-label total.** `palette` is the way out: the assets chart names the same labels and carries a colour for each, so a lookup by name gives the same asset the same colour in both charts. By name and not by index — the two payloads happen to agree on order today, and a lookup that depends on that is a lookup that breaks silently.

### `slices`

**Stacked payloads are summed, not truncated.** `distchart` carries one dataset per allocation category — Balance, Staked, Liquidity, DeFi — and this used to read `datasets[0]` alone, so "Top assets" was really "top *wallet balances*": an asset held entirely in a liquidity pool was drawn as nothing, and the donut did not add up to the section it sat under.

### `palette`

The assets chart is the only payload naming every asset *and* carrying a colour for each, so it is where a stacked payload borrows its colours.

### `headline` / `whole` / `scaleFor`

Reads the same header and attributes `toolbar.js` reads, so the charts and the rows cannot come to different conclusions about what the address is worth.

### `money`

**The rule is `toolbar.js`'s, deliberately.** The two must agree: a chart legend and the asset row it describes are the same figure, and a reader who sees them disagree has no way to tell which one is rounded.

### `arc`

**A full ring cannot be one arc:** SVG collapses a 360-degree arc to nothing, so a single-slice donut would render blank. Two circles wound in opposite directions, punched through with `fill-rule="evenodd"`, is the ring.

### `paint`

**Built with `createElement` and `textContent`.** Labels are asset and collection names that came off the chain, and a unit is whatever its creator typed — the one place on this page where markup could be smuggled in.

**The arcs re-normalise on what is left.** Crossing an asset out is the reader saying "and what does the rest look like" — the same question design 1's chart answers, and the reason its legend is clickable at all. A ring that kept a gap where the crossed slice was would answer a different one.

**The hole is where the figure goes.** Design 1 puts this total in the chart's title block; here the middle of the ring is both empty and exactly where a reader looks, and it is what makes crossing a slice out worth doing — the number moves.

**A real button, because it does something.** It was a `<div>` carrying no affordance at all, which is half of why these charts read as pictures of design 1's rather than as the same control.

### `toggleKey`

**The redraw replaced the button that was pressed, so focus has to be put back on its replacement** or a keyboard reader is returned to the top of the document after every press. Matched by reading the attribute rather than by building a selector from it: a label is an asset name off the chain and may hold a quote.

### `draw`

**The assets chart is the only payload naming every asset *and* carrying a colour for each**, so it is where a stacked payload borrows its colours.

**Which payload a chart was drawn from, so `redrawAllocation` can find the one it is allowed to replace.** Its heading is not the handle: that is copy, and copy changes.

### `redrawAllocation`

**The bar, the five figures and this chart are three drawings of one set of numbers,** so when the toolbar filters a category out all three have to follow. The other charts are of the whole address and are deliberately left alone — the same rule the headline follows: a reader who hides a category has not stopped holding it.

**The category colours come from the stylesheet's `--c-*` custom properties rather than from a table here,** so the donut, the bar and the figures cannot end up painting the same category two different colours.

### `toggleBreakdown`

**The third level of the page:** what the figure in the money column is made of. `address.js` has a handler of the same name for design 1 and it does not work here — it toggles a `hidden` *class*, while this design hides the panel with the `hidden` *attribute*, so the class went on and the panel stayed shut. The control looked exactly right, dotted and inviting, and did nothing; `functional_tests/test_address_dynamic_page.py` is what caught it.

**The control is a real button carrying `aria-expanded`,** so the state is set here too. Design 1's control is a span and has none, which is the other half of why the two cannot share a handler.

### `epochs`

**`.epoch` is design 1's contract and the dynamic section keeps it, but the *filling* could not be kept:** `showTimes` is bound to `.nft.item-header` and looks for `.item-body` siblings, and this design has neither — a collection is a `<details>` with a `.chead` and a `.cbody`. So the section rendered "Last purchase on Rand Gallery" with no indication of when, which reads as a rendering fault rather than as missing data. `functional_tests/test_address_dynamic_nfts.py` is what noticed.

**Filled once on load rather than when a collection opens.** Design 1 defers it because its handler is per-collection; there is no handler here, and formatting sixty-five intervals is not work worth deferring.

**`timeEntry` is `address.js`'s, which this page loads first,** and is used so the two designs word the same fact the same way. The fallback is a plain date rather than nothing: a reader who is told a purchase happened is owed when, and a script that failed to load is not their problem.

### `breakdowns` / `watchSwaps`

**Delegated from the document, so the rows `pins.js` moves — and any that arrive with an htmx partial — need no rebinding.** Guarded on the root element for the same reason `showmore.js` guards there: this file can run twice, and a second set of handlers would open and immediately close.

**`document`, not the swapped region.** `epochs` selects `.dynamic-page .epoch[data-epoch]`, and that ancestor is *above* the swapped region rather than inside it — so a region-scoped query matches nothing. Re-running over the whole page is cheap and recomputes the relative times, which are stale by then anyway.

**`htmx:after:swap` on `document.body` is how the rest of this codebase listens** — `address.js`, `toolbar.js`, `theme.js` and the alerts widget all do. Note the colons: htmx 4 renamed these events, and `htmx:afterSwap` silently never fires.

### `init`

**The charts are drawn on first open rather than on load, and only once.** The payload does not change while the page is open, so redrawing on every toggle would rebuild several hundred nodes to show the same picture.

---

## website/static/js/theme.js

### Module

**Why theme applied inline in head.** The first application happens inline in the document head, before the stylesheet paints, so there is no flash of the default theme; this file only handles the picker itself and the writing.

**The theme is a client-side preference and is never sent to the server.** The list of themes offered comes from `settings.AVAILABLE_THEMES` via the template, so this file never needs to know the names.

**Two controls share this file:** a signed-out reader gets a smaller choice than a signed-in one:
- `[data-theme-toggle]` — a plain light/dark switch, the only appearance control an anonymous reader sees.
- `input[name=theme-dropdown]` — the full list, for signed-in readers.

**The pair the toggle flips between is read from the button's own data attributes** rather than written here, so the brand theme names live in settings and templates only.

### `applyTheme` / `applyTypeface`

**Written to the document element and to localStorage.** Private-browsing quota rules can refuse the write; the theme still applies for this page but will not survive a reload.

### `wireFoldPicker` / `wireFoldReset`

**Written to the same `localStorage` keys the inline head script reads**, and stamped onto the document element here so the choice takes effect on the page the reader is looking at rather than on the next one. The address page's own scripts read the attribute, not the storage, so one value travels: storage across page loads, attribute within one.

**`data-fold-target` on the group names which key its radios write.** One handler for both groups rather than one per section, because "assets" and "collections" differ only in the key.

### `resetFold`

**Not the same as pressing the default's own radio.** Every radio *stores* its value, and an address page reads storage in preference to the site's own setting — so choosing 20 pins 20, where choosing nothing follows `settings.ADDRESS_INITIAL_ASSETS` wherever it goes. Only removing the key returns a reader to the second state, and nothing else in the panel can.

**The attribute goes too,** so the page being looked at changes with the press rather than on the next load — the same reason `applyFold` stamps it.

### `countThemeUse`

**Counting at load time, deliberately.** The alternative is to count on the way out — `beforeunload` or `pagehide` — which is unreliable on mobile, where a tab is often killed without either firing.

Counting at load time also gives the rule this exists for: flipping through swatches on the appearance page fires no page load, so browsing costs nothing, and the theme that survives a navigation is the one that scores. A reader who then visits ten more pages adds nothing further, which is why the count reads as "chosen and kept" rather than "page views".

**Nothing here is sent to the server.** The theme is a client-side preference, so its tally belongs in the same place — a tally that synced while the theme did not would order the menu by a history this browser never had.

### `wireRecentThemes`

**Items are cloned from one the template already rendered,** so the markup for a theme entry exists in exactly one place. A theme promoted into Recent is removed from the list below, because two radios sharing a name and a value are one control rendered twice — they fight over which shows as chosen.

### `selectSchemeTab`

**The tabs are radio inputs with a fixed `checked` in the markup, so without this the page always opens on Dark** — and a reader on a light theme lands on a panel their theme is not in, with no sign that it is one tab away.

### `wireThemePicker`

**Idempotent, so it is safe to call again after an htmx swap replaces the header.** Guarded by a data flag rather than by removing listeners, which would need a reference the caller does not keep.

**The header can be replaced by an htmx swap; re-tick and re-bind after one.**

---

## website/static/js/consolidated.js

### Module

**Why `setTip` copied from `address.js`.** This file is the one the historic widget's page loads, and that page does not load `address.js` at all. Calling across would be a `ReferenceError` on every "without NFTs" toggle — which is exactly how the widget's own currency switch was broken, by a call to a `setTotalCharts` that lived only on the site.

**`data-tip` is what displays the text:** DaisyUI's `.tooltip` on the site, and the widget's own `.htip` on the historic page. This wrote `data-tooltip`, which is Materialize's and which nothing has read since the conversion, so the total's tooltip never changed once the server had rendered it.

**The `aria-describedby` target is what a screen reader gets,** since a tooltip drawn with `content: attr(data-tip)` is not dependably announced.

### `setTotalNoNft`

This page uses `hcur`/`htotalnonft` keys, distinct from the site's `cur`/`totalnonft`, so the two designs keep independent settings.

---

## website/static/js/showmore.js

### Module

**Design 1's address page shows the first `ADDRESS_INITIAL_ASSETS` assets and `ADDRESS_INITIAL_COLLECTIONS` collections,** and each press of the control adds that many again. The section publishes the number as `data-initial`, from the same setting the template rendered the first fold from, so the two cannot disagree about what one press is worth.

**This replaced a magnitude rule** — show the rows accounting for 99.5% of the section's value, then reveal *all* of the rest in one press. Both halves read as arbitrary from the outside: the first showed 33 rows on one address and 8 on the next with nothing on the page to explain the difference, and the second made the control's own label untrue, promising "Show 39 more assets" and then being a one-shot unfold rather than a load-more. The dynamic designs already worked this way (`toolbar.js`), so this is the two designs agreeing.

**There is nothing to fetch,** so there is no loading state, no failure state and no request. The payload is in hand before the page renders, and a round trip to reveal dust would cost more than the markup already does.

**The button owns the state in `aria-expanded`,** and the stylesheet reads it to pick which of the two labels shows. The script writes the *count* inside the "show more" label and nothing else: which label is visible stays a function of the attribute a screen reader already reads, so the two cannot disagree.

### `containerFor`

**The control sits after its container rather than inside it** — it is not one of the rows — so this looks backwards from the wrapper it lives in rather than upwards from the button.

**Falls back to the nearest section,** so a wrapper added between the two degrades to "unfolds the right section" rather than to nothing at all.

### `rows`

**Its `.fitem` children only.** A container may hold other things — a heading arriving later, a note — and counting those would shift the fold by however many of them there are.

### `batchSize`

**Read off the *section* rather than off the folding container,** because that is where the dynamic designs publish it and `toolbar.js` reads it from — one place for the number in both designs, so they cannot drift apart.

**Falls back to "all of them" when no section publishes a batch size,** which is the pre-batching behaviour: a template that forgets the attribute keeps working rather than revealing one row per press.

### `foldSize`

**Read from the same attribute the stylesheet reads.** `base.html` stamps it before paint from `localStorage`, the `html.prefold` rules act on it for the gap before this script runs, and this reads it afterwards. One value in one place: a script and a stylesheet disagreeing about how many rows are shown surfaces as a control offering to reveal rows already on screen.

**Which section it is comes from the section's own class,** the same pair the stylesheet keys on - `.asasec` and `.nftsec` exist in both designs.

### `paint`

**Everything is showing, so the only thing left to offer is putting it back.** A reader who chose to see every row gets a control whose only remaining offer is "Show fewer", and pressing it would reveal the same rows again — the batch is already the whole list. The template renders the control from the *server's* fold, which does not know what the reader chose, so hiding it is this script's job. `toolbar.js` does the same for the dynamic designs.

**The stylesheet's job is over the moment this runs.** `html.prefold` rules position rows by DOM index, which is right until something starts folding by a filtered index instead. This script does not filter, but it does own `.folded` from here on, and leaving both in force would mean two answers to one question. Dropped here rather than at load because, unlike the dynamic designs, nothing paints this page until a press: until then the stylesheet *is* the reader's fold.

### `toggle`

**A press that never travels is a click on the grip, not a drag.**

### `init`

**Design 1 only.** The dynamic designs fold from the toolbar, which also filters and sorts, and two handlers on one control would both act — a batch revealed *and* the batch counted — so the second press would have nothing left to do.

**Delegated from the document so a section arriving later needs no rebinding,** and guarded so a second execution of this file — which the page's htmx partials make possible — does not toggle twice per click.

**Belt as well as braces.** The attribute above stops a second *binding*; this stops a second binding that slipped past it from acting, because the failure mode is silent — two handlers toggle and untoggle, and the button simply looks dead. `defaultPrevented` is the standard way to ask "has something already handled this", and the first handler sets it.

---

## website/static/js/pins.js

### Module

**Why localStorage not server.** The address page is `cache_page`'d and its entry is shared between signed-in readers, so anything per-reader rendered into it would be handed to whoever asked next. The markup therefore ships every control at rest and this file sets the ones belonging to whoever is looking.

**Why DOM not CSS `order`.** `order` would be cheaper and avoid a reflow, but it moves a row visually while leaving it where it was for a screen reader and for keyboard navigation — the precise fault the position component was rebuilt to remove. A row the reader put first has to be first in both senses or it is not first.

### The model

**A section is laid out as pinned entries, then the rest.** Two stores:
- `pins:<path>` — ids in pin order, across both sections
- `order:<path>` — section key -> ids in the reader's order

The server's order is captured once, before anything moves, and every render is rebuilt from it. Rebuilding from the original rather than mutating in place is what lets unpinning put a row back where it belongs instead of wherever it happened to end up, and what keeps an entry that has appeared since the last visit in its served position rather than at an arbitrary end.

**A drag is confined to its own group:** a pinned row reorders among pinned rows, an unpinned row among unpinned. Letting a row cross the boundary would mean either silently pinning it or recording an order that the next render undoes.

### `SERVED_PROP` / `BOUND_ATTR`

**The served order is kept on the container element, not in a module-level Map.** The listeners are bound once per document rather than once per execution. Both are for the same reason: this script can run twice. It is a plain `<script>` today, but the address page already pulls one in through an htmx partial, and a second execution with module-scoped state would bind a second set of delegated handlers — so a single arrow key would move a row twice, and each instance would consult its own idea of the served order.

With the state on the DOM, a second execution is a no-op that re-applies.

### `BASELINE_PROP`

**The toolbar sorts this list.** Sorting and pinning are the same operation applied twice — both decide what order the rows are in — so they cannot each own the DOM independently: whichever ran second would undo the first. Instead the toolbar hands its sorted order here and `layout` treats it as the order the page arrived in, floating pinned rows above it exactly as before.

Kept apart from `SERVED_PROP` rather than overwriting it, because "what the server sent" is still needed: `rebase(parent, null)` restores it, which is what "Reset view" means, and there is no other copy of it anywhere.

### `load` / `save`

**Anything unreadable is treated as nothing stored.** A reader with corrupt state gets the page in the server's order, which is a perfectly good page rather than an error.

**Private browsing and a full quota both throw, and neither is a reason to refuse to rearrange the page.** The reader gets the arrangement they asked for and does not get it back tomorrow.

### `arrange`

**An entry the reader has never moved, or one that has appeared since they last visited, stays where the server put it relative to its neighbours rather than being swept to either end.**

### `baseline` / `rebase`

**The toolbar's sorted order when there is one, the served order otherwise.**

**Only entries the server actually sent are accepted, and every one of them has to appear.** A caller that dropped a row would delete it from the page the next time `layout` ran, because `layout` rebuilds from this list. A sort reorders; it does not filter. Filtering is a class on the row.

### `layout`

**`appendChild` on an element already in the document moves it, so this is a reorder rather than a rebuild.** Open `<details>`, bound handlers and scroll position all survive it.

### `remember`

**Read back from the document rather than computed,** so whatever the reader sees after a move is exactly what is stored. Both groups are written as one list: a row cannot cross the pinned boundary by dragging, so the list stays consistent with the pinned set that `layout` will re-split it by.

### `toggle`

**A newly pinned entry goes to the *end* of the stored list, so it lands at the bottom of the pinned group rather than displacing what is already there.** Pinning a second thing should not move the first.

### `readPositions` / `writePositions`

**Each entry is `{pid, amount}`.** The amount is a *witness*, not part of the identity.

### `resolve`

**Most pids name exactly one row and this is a lookup.** Some do not: where the payload carries nothing that tells two positions of the same program apart — same asset, same type, same venue, same link — they hash to the same pid, and the row is marked `data-pid-ambiguous`.

**For those, the stored amount breaks the tie.** It is not part of the pid on purpose: hashing it in would change the id whenever the amount changed, which is the one property the id exists to have. Amount rather than value because value moves with the price on every load, while amount moves only when the reader actually stakes or unstakes — so the witness is stable in exactly the situation the pin has to survive.

**An exact amount wins outright; otherwise the nearest.** This can still pick the wrong row, but only if two positions of one program cross in magnitude between visits — far narrower than an ordinal, which breaks on *any* reordering — and the row says so via `data-pid-ambiguous`.

### `layoutPositions`

Lays out one asset's positions: pinned first, the rest as served.

### `renderBand`

**The dynamic designs put pinned positions in their own band rather than only floating them within their venue.** A position pinned from an asset the reader has to scroll to and open is otherwise pinned somewhere they cannot see, which is most of the value gone — and in a venue holding one position there is no order for floating to change at all.

**The band holds copies, not the rows themselves.** Moving a position out of its asset would take it away from the money column it is aligned to, and from the venue subtotal it contributes to; both are the reasons the number can be read at all.

**A pin whose position is not on the page any more keeps its card, marked `.stale`.** Dropping it silently would tell the reader nothing about why the thing they pinned vanished — and the position may simply be inside a folded tail rather than gone.

**Built with `createElement` and `textContent`.** Card text is asset and venue names that came off the chain, and `innerHTML` here would be the one place on this page markup could be smuggled in.

### `togglePosition`

**Identified by the control's own row rather than by the pid alone:** two rows can share a pid, and the reader pressed one of them. The amount is captured from that row at pin time, which is what makes it the witness.

### `unpinPosition`

**By pid rather than by row,** because the card in the band may have no row to point at — unpinning a stale card is the main thing this is for.

### `group`

**Its own group, in document order:** pinned rows move among pinned rows and unpinned among unpinned. Crossing the boundary would mean either silently pinning a row or recording an order the next render undoes.

### `move`

**Insert *after* the target when moving down, before it when moving up** — otherwise a one-place move down lands back where it started.

### `announce`

**The grip's own label is rewritten rather than a separate live region:** the control keeps focus across the move, so a screen reader re-reads it, and one element cannot drift out of step with another that does not exist.

### `onKeydown`

**The keyboard path is not a courtesy:** a pointer drag is unusable without sight and awkward with a tremor, and this is the same operation.

### `onPointerDown` / `onPointerMove` / `onPointerUp`

**Pointer Events rather than HTML5 drag-and-drop:** the latter does not fire on touch at all, so half the readers of this page could not use it.

**The row under the pointer is found by its midpoint rather than by `elementFromPoint`,** which would return the dragged row itself.

**Capture keeps the gesture with the grip when the pointer outruns it,** which it will — the row moves only once the pointer passes a neighbour's edge.

### `init`

**Delegated from the document so entries arriving later — a filter redraw, an htmx swap — need no rebinding.**

**Arrange first, so a second execution still picks up entries that arrived since the first** — it just does not bind a second set of handlers.

**Every handler below bails on an already-handled event.** The attribute stops a second *binding*; this stops a second binding that slipped past it from acting twice, because the failure is silent — one arrow key moves a row twice, and every single-test run passes. Same guard `showmore.js` uses, for the same reason.

**Bound before `[data-pin]` below because a card carries neither attribute,** but keeping the order explicit means a future card that carries both cannot toggle two pins with one click.

---

## website/static/js/showmore.js

## website/core/views.py — `_alerts_allowance` and the alerts control (2026-09-27)

The address page's alerts control keys on `alerts_entitled = allowed > 0`, which
`_alerts_allowance` answers from the widget's `rules_allowed`. Nothing here
changed when alerts opened to every authenticated reader — the table moved and the
control followed, which is the point of reading the allowance rather than naming a
tier.

What did change is what the zero branch means. It used to be "below Asastatser",
which was most readers; it is now "a tier that keeps none", which no authenticated
tier is. The branch stays because a future table could land on it and because the
`{% elif user.is_authenticated %}` upgrade link in `_swap_entry.html` is the right
rendering for it — and both suites now reach it by patching
`ALERT_RULES_PER_TIER`, since a reader can no longer be constructed who needs it.

The tier reasoning and the measurements are in the widgets logbook under
`inhouse/alerts/` and in `post-deploy/alerts-tier-analysis.md`.

## website/static/css/input.css — `.alerts-tiernote`, `.alerts-pages`

`.alerts-tiernote` is `flex: 1 0 100%` because it sits between two fields in the
form's `flex-wrap` row; without it the sentence shares a line with the subject
picker and wraps to two words a line. `.alerts-pages` joins the `.alerts-left`
rule rather than getting its own: it is the same kind of line about a second
quantity, and a second colour would imply a second meaning.

## website/static/js/ — the comment compression, and what it broke (2026-09-27)

Seven modules lost ~700 comment lines to the second pass: `address.js`,
`consolidated.js`, `dynamic.js`, `pins.js`, `showmore.js`, `theme.js`,
`toolbar.js`. The pass itself is sound — the material it removed was already filed
here by the first one, which is why this file needed no additions — but it left
four mechanical artefacts, all repaired the same day.

**172 broken parentheticals.** 105 empty ` ()` and 67 `(: x)`: whatever was inside
the parentheses was dropped and the punctuation stayed, giving lines like
`* Toggles visibility; pie charts update data ().` and
`* htmx:after:swap on document.body (: address.js, toolbar.js do same).` Every
sentence read correctly with the parenthesis simply removed, so the repair needed
no knowledge of what was lost.

**26 summaries placed after a tag.** The pass wrote its one-line summaries over the
blank separator lines inside docblocks, and where that blank sat *between* tags the
summary landed there too — so `@param {Object} item` acquired the description
"Toggles visibility; pie charts update data" and the function had none. JSDoc reads
text following a tag as part of that tag. 20 in `consolidated.js`, 6 in
`address.js`.

Three cases were deliberately left alone, and the distinction is worth keeping:
prose after `@file` **is** the file's description and is conventional; a
continuation line (`*   more text`, two spaces or more) belongs to the tag above
it; and `toolbar.js`'s paragraph after `@returns` is byte-identical to HEAD, so it
is this codebase's existing style rather than damage.

**7 docblocks opened at column zero** inside the four modules that wrap themselves
in an IIFE, with their bodies still indented three. HEAD has none, so the pass
dropped the indent on the opening line only.

**One pointer lost outright.** `pins.js` had named
`core/views.py:BaseAddressView.dispatch` as the counter-example to its own rule —
the layout preference *does* live on the server, reaching the page through the
cache key rather than a fetch. That was in neither logbook and is restored to the
module header.

### The check that found all of it

For a comment-only pass, strip every comment and blank line from both versions and
diff what is left; it must be empty.

```sh
git show HEAD:<file> | grep -vE "^\s*(//|\*|/\*)" | grep -v "^\s*$" > /tmp/a
grep -vE "^\s*(//|\*|/\*)" <file> | grep -v "^\s*$" > /tmp/b
diff /tmp/a /tmp/b
```

All seven pass it, before and after the repair — so nothing in this whole change
can have altered behaviour, which the jest suite agrees with at 1,573 passed and
100% coverage on every module. The same check is what caught a duplicated
`showLeft` listener in the widgets pass the day before; a reviewer's eye had not.

## deploy/ — the 2026-09-27 comment pass

Ten Ansible task files and Molecule plays carried their history inline: cross-repo
dependencies, the bugs that shaped a task's ordering, and why a value is what it
is. It moved here, each file keeping a one-line pointer.

The sections below were written in a `deploy/docs/logbook.md` of their own and
folded in on the same day. `deploy/` is not a separate repository — it is a
directory of this one — so a second logbook inside it would have been a second
place to look for the same kind of note, and the rule in `CLAUDE.md` names this
file. Paths are therefore from the repository root, like every other section here.

### 2026-09-27 — the pass's own artefacts, and where this logbook lives

Four things were repaired the same day, in the pass that wrote the sections above.

**Four pointers had landed inside `fail_msg` scalars** in
`deploy/molecule/shared/verify.yml`. Under `fail_msg: >-` everything indented
beneath is text, so a `#` line is part of the message an operator reads when the
assertion fails, not a comment — one of them ended
*"…copied from the address page. # See docs/logbook.md#…"*. They now sit above
their task's `- name:`, where the file's other pointers are.

**That is also how it was caught.** For a YAML pass the check is not "strip the
comments and diff": it is *parse both versions and compare the data*. Nine files
came out identical and the tenth differed in exactly those four strings. A line
diff would have shown four added comment lines and looked correct.

**Five of nine anchors did not resolve.** Three had lost a path component
(`tasks`, `host`) and two were truncated at the underscore in a filename —
`setup_site` to `setup`, `project_scripts` to `project`. A pointer that does not
resolve is worse than none, because the reader concludes the note was never
written. All ten now resolve; the check is to slug every `## ` heading here
(lowercase, keep word characters, spaces and hyphens, drop the rest) and compare
against every `docs/logbook.md#…` in `deploy/`.

**Three comments sat at column zero** inside indented task lists, which is
`yamllint`'s `comments-indentation`. With those indented and the long pointer lines
wrapped, the pass adds no lint violation of any kind: 52 `line-length` against
HEAD's 54, and the same four pre-existing `braces` warnings.

**And this logbook is the frontend's, not a second one under `deploy/`.** The pass
created `deploy/docs/logbook.md`; `deploy/` is a directory of this repository
rather than a repository of its own, `CLAUDE.md` names this file, and a second
logbook inside the same repo is a second place to look for the same kind of note.

## deploy/roles/setuphost/tasks/prepare.yml

### 2026-09-27 — Node.js/npm installation rationale

`projectsetup` runs `build-static.sh`, which minifies this project's own JavaScript through `npx --yes esbuild`. So the deploy needs npx, and npx comes from npm.

It was never installed. The live server has node because somebody put it there by hand, and the task that needs it carried `failed_when: false` until 31d1538 -- so on a host without node the build did nothing and the deploy went green on whatever static/build already held. A freshly provisioned host could not have built these assets at all, and molecule never said so.

Ubuntu's `nodejs` is old (18.x on 24.04) and that is fine: nothing here runs node itself, it only needs npx to fetch and run a pinned esbuild.

## deploy/roles/projectsetup/tasks/project_scripts.yml

### 2026-09-27 — Static build and collectstatic ordering rationale

**Block 1: Why minified assets must be built before collectstatic**

Minify our own JavaScript before collectstatic runs. static/build is placed first in STATICFILES_DIRS in production, so collectstatic prefers the minified copy over the readable source of the same name.

**That preference is why a failed build is worse than no build.** static/build is gitignored and survives between deploys, so a build that does not run leaves the PREVIOUS release's JavaScript in place and collectstatic keeps choosing it, over the source that was just pulled. The site then serves last release's scripts and nothing anywhere reports a problem.

This used to carry `failed_when: false`, which made exactly that outcome invisible: no node, or no route to the npm registry for `npx esbuild`, and the task reported ok while the deploy went green on stale code.

**Block 2: Why stale build output must be removed when no build script exists**

The honest form of "ships readable sources, which is larger but correct": that is only true once the stale build output is gone. Left in place it is not a fallback, it is the bug above.

**Block 3: Why collectstatic must precede gunicorn restart**

collectstatic must precede the gunicorn restart, not follow it: under ManifestStaticFilesStorage `{% static %}` raises for anything missing from staticfiles.json, so a worker serving pages before the manifest is written returns 500s rather than merely unstyled pages.

Deliberately no `--clear`: old hashed files should accumulate, so a reader holding a page rendered by the previous release can still fetch its assets.

This reported `changed` on every run too, and it was not its own fault: collectstatic copies whatever is newer than its target, and the build above used to rewrite all 17 minified files with fresh mtimes even when their content was identical. Fixing the build to leave unchanged files alone is what makes this task idempotent as well.

## deploy/roles/nginx/tasks/setup_site.yml

### 2026-09-27 — ACME webroot and snippets shared with backend

NOTE: the ACME webroot and the /etc/nginx/snippets (esp. ssl.conf) written below are shared: the backend's api.asastats.com site reuses them. Do not remove them even if www stops needing them.

## deploy/roles/websockets/tasks/main.yml

### 2026-09-27 — Django Channels/Daphne/Supervisor architecture

Django Channels via Daphne under Supervisor (the monorepo's approach, modernized for contemporary Ansible + ansible-lint). Daphne serves ASGI on tcp://127.0.0.1:8001; the nginx www block proxies websocket traffic to it.

## deploy/roles/websockets/handlers/main.yml

### 2026-09-27 — Supervisor restart behavior

Restarting the supervisor service rereads conf.d and (re)starts Daphne — covers both first-time adds and config changes. Supervisor manages only Daphne here.

## deploy/roles/hardening/tasks/audit/usersrestrict.yml

### 2026-09-27 — umask value for testing vs production

NOTE set to 022 for testing purposes, 027 for production. Default umask is 022.

## deploy/roles/nginx/tasks/setup_openresty.yml

### 2026-09-27 — OpenResty/Lua runtime rationale

OpenResty on top of nginx: provides the Lua runtime for the global-bundle feature. The nginx systemd service is overridden to run the OpenResty binary, so the rest of the role (and other repos) keep using the `nginx` service.

## deploy/roles/hardening/tasks/audit/tiger.yml

### 2026-09-27 — yaml-language-server schema directive

yaml-language-server: $schema=none

This directive tells the YAML language server not to validate this file against any schema, as Tiger's config format doesn't match standard Ansible schemas.

## deploy/molecule/shared/verify.yml

### 2026-09-27 — Cross-repo coupling and verification rationale

**Block 1: Cross-repo nginx coupling (lines 102-115)**

Cross-repo coupling: the api.asastats.com drop-in must be includable. The verify step checks that nginx.conf includes the sites-enabled drop-in directory so the backend's api.asastats.com server block is picked up.

**Block 2: Request timings logged (lines 129-138)**

The timed log format is defined and used so the access log carries request duration — worker contention cannot be measured from it otherwise.

**Block 3: Logged line carries timings (lines 149-165)**

The regex_search returns matched text, and ansible-core 2.19 refuses a conditional that did not evaluate to a boolean. A truthiness test would be wrong since a regex can match empty string. This asks whether it matched at all.

**Block 4: Live poll served by ASGI not gunicorn (lines 167-176)**

The live poll routes to the ASGI upstream. /widgets/liverefresh/ has no location of its own, so the poll falls through to /widgets/ and back onto gunicorn's blocking workers — 4.9% of all traffic, growing with readers rather than clicks.

**Block 5: Poll not rate limited (lines 185-194)**

The live poll's location carries no limit_req. zone=main is 4r/m and the poll runs every ~3s, so a limiter from that zone refuses it continuously — and error_page 503 would answer an htmx fragment with an HTML page. The first draft had exactly that, copied from the address page.

**Block 6: Poll reaches ASGI upstream (lines 196-203)**

The poll's location must proxy to channels-backend, not gunicorn's blocking workers.

**Block 7: Unauthenticated-API throttle (lines 205-228)**

Three things must hold: the zone exists, the limit is keyed so a credential exempts it, and it's scoped so browser's wallet and schema paths are never caught. The throttle must be scoped to address-shaped API paths only (^/api/v2/[A-Z2-7]{58}(/|$)). Applied to all of /api/, it throttles the browser's wallet login flow (/api/v2/wallet/nonce/, /verify/, /wallets/), which sends a session cookie and no Authorization header.

## deploy/molecule/shared/converge.yml

### 2026-09-27 — .env parsing quirks and dotenv handling rationale

**Block 1: Shared .env.molecule is required (lines 31-46)**

A host's real `.env.testing` / `.env.production` is legitimately absent here -- that is why the slurp above skips what is not there. But the shared defaults file is what makes provisioning possible at all, and a silent skip of THAT one surfaces 77 tasks later, as `migrate.sh` dying on a Django system check about SIMPLE_JWT_KEY being empty. Say it here, with the list of what did load, so the next reader is not diagnosing a Django error message to find a missing file.

**Block 2: dotenv parsing differences (lines 61-84)**

A dotenv file is not YAML, and two of the differences broke provisioning.

**An inline comment is not part of the value.** `website/.env.example` writes `SIMPLE_JWT_KEY=                     # ROTATED -- never reuse ...` and parsed as `key: rest-of-line` that hands Django a signing key made of comment text.

**An empty value means "not supplied", not "supplied as empty".** The example file leaves every secret blank on purpose and is loaded last, so with `combine()` taking the last definition of a key, its blanks won against `.env-example`'s real DATABASE_USER and against the values `.env.molecule` exists to provide. That is how the ci scenario came to run `psql -c "CREATE USER  WITH PASSWORD '' CREATEDB;"` So a blank fills a key nothing has defined yet, but never overrides one that is already set -- which is what makes the "first, so a real env file below overrides it" ordering above actually hold. Keys blank in every file are still defined, blank: `projectsetup`'s environment_file writes `KEY=` for them, and `get_env_variable` raises for an ABSENT key where it returns "" for an empty one.

## The marker's gate was not the poll's gate (2026-09-28)

File: `website/core/views.py`, `SwapEntryView.get_context_data`.

Reported as three separate things by a reader on a new free account, all one
defect:

1. no allowance badge,
2. the sixty-second reload stopped working too,
3. `asgi.log` filling with tracebacks — **263 of them, 9,468 of the file's 9,973
   lines, 95%**, every one a `PermissionDenied` on
   `GET /widgets/liverefresh/OGRUN…`.

### The chain

`SwapEntryView` rendered the `#id-liverefresh` marker on two conditions: the tier
allows it and the reader asked for it. `LiveRefreshView.test_func` applies a
**third** — the free band is `linked_only`, so `is_linked_to_user` must hold for
every address on the page.

`address.js:1395` stands its own sixty-second reload down whenever the marker is
present, on the grounds that "the subscriber poll owns refreshing this page". So
for a free reader on an address they had not connected:

* the marker was rendered, so the reload stood down,
* the poll was refused 403 on every tick, so nothing replaced it,
* the page had **no refresh at all**, which is worse than either mechanism alone,
* and each refusal wrote a 35-line traceback.

The reader saw a page that had quietly stopped updating and no explanation. The
allowance badge was the symptom they noticed, and it was never the problem:
`showLeft` is driven by the poll's `HX-Trigger`, so a refused poll means no badge
by construction.

### The fix

`_can_poll_liverefresh` asks the question the poll asks, and the marker is
withheld when the answer is no — so the sixty-second reload stays in place and
nothing is refused. Failing that way round is deliberate: a skew between the two
repos costs the reader real-time refresh and leaves the reload, rather than taking
both.

Imported inside the function for `_alerts_allowance`'s reason; a module-level
`from widgets...` in `core.views` took the whole site down on 2026-09-20.

**Only the free band is `linked_only`.** Intro is metered too but keyed on the
*reader* rather than the address, so it needs no connected address and its marker
is unchanged — I got that wrong first and a subtest caught it. Asastatser and up
are unmetered and unaffected.

### What this does not fix, on purpose

* **The poll still hammers a permanent refusal.** 767 requests in 85 minutes
  against a 403 that cannot change. `stop()` exists and is called for the spent
  allowance and the hidden tab; nothing handles an error status. After this change
  a free reader on an unlinked address never starts a poll at all, so the flood is
  gone — but a tier lapsing mid-session would still produce it.

  **Correction, same day: closed.** `liverefresh.js` now stands down on a 4xx —
  see "A refused poll stands down (2026-09-28)" in the widgets logbook.
* **Nothing tells the reader** that real-time refresh wants a connected address.
  The settings page says it, conditionally on the same `linked_only` flag; the
  address page says nothing. That is copy and a possible UI change.

### Two more findings from the same logs, recorded here because they are related

**The Cluster subscriber's "Internal server error" tab title** was nginx's, not
Django's: `website/templates/500.html` is titled exactly *"Internal server error"*
and `site_server_block.conf:29` maps `error_page 500 502 504` to it. So a 502 or
504 from a dead or slow upstream produces that page and leaves **no trace in any
Django log** — which is why there are zero 5xx in `asgi.log` and zero "Internal
server error" in `website_log.txt` for that day. Gone on F5 because the upstream
came back. Two candidates already measured: the three `asastats.com.socket failed`
at 08:27:36, and a 504 from the `created_apps` stalls, one of which is already
known to have killed a worker.

**`asgi.log` was a year in one unrotated file** (25/Sep/2025 → 28/Sep/2026, 8 MB)
until it was rotated on 2026-09-28. That is why month-old exceptions in it read as
current in an earlier check; dating every line before reporting it is the lesson,
and the file being 95% one reader's refusals is what rotation alone does not fix.

## Two rows that did not line up (2026-09-28)

Files: `website/templates/address.html`, `website/static/css/input.css`.

Both reported from screenshots of the deployed classic layout. They look like one
problem and are two, with nothing in common but the symptom.

### The action row: a margin the reset forgot

`input.css` already knew about this shape:

```css
#id-dustsweep-slot { display: contents; }
#id-dustsweep-slot > .dustsweep-toolbar { margin: 0; }
```

`display: contents` takes the slot span out of the box tree, so **both** widget
toolbars inside it become direct flex items of the action row. Both carry
`margin: 0 0 0.5rem` from the shared `.dustsweep-toolbar, .alerts-toolbar` rule —
and the reset named only one of them.

`items-center` centres a flex item's **margin box**, not its border box, so a
0.5rem bottom margin lifts the button 0.25rem above everything beside it. That is
the Alerts button sitting high. `placeToolbar` appends `#id-alerts` into the same
slot, so it inherited the trap the sweep's own rule was written to escape.

### The toolbar: three blocks, three different line boxes

`.totalnonft`, `.refresh` and `.switch` are plain `<div>`s holding an
`inline-flex` label. A block's line box is taller than an inline-flex label
inside it, and *how much* taller depends on what the label holds — a
`checkbox-sm` and text, or a `toggle-sm` and text, or (since the badge moved
here) a badge as well. Each label sat at the top of its own line box, the row
centred the blocks, and the labels then disagreed with each other.

Measured in the browser, midpoints:

| | before | after |
|---|---|---|
| Total without NFTs | 1379 | 1374 |
| Auto-refresh | 1379 | 1374 |
| allowance badge | **1385** | 1374 |
| ALGO/USD | **1382** | 1374 |

So it was the badge 6px low and the switch 3px low, against two labels that
agreed with each other by coincidence — both hold a `checkbox-sm`.

The wrappers are `flex items-center` now, which removes the line-box slack
entirely rather than nudging anything. `.refresh` also takes `gap-2`, because
`showLeft` inserts the badge as a sibling of the label and a flex gap is what
spaces them. The class names stay first in the attribute: `address.js` reads
`.refresh`, `.switch` and `.totalnonft` as hooks.

**The badge was mine**, added earlier the same day; the misalignment of the other
three was not, and predates it.

### A test that could not fail, again

The first version of the action-row test compared the Alerts button's centre to a
peer button's. It passed with the defect still in place, because that page renders
no other action button and there was nothing to compare against — the second time
in one day I wrote an assertion whose premise the fixture did not supply (see the
alerts picker, where containment passed for both shapes).

It now reads `getComputedStyle(...).marginBottom` and asserts `0px`: the rule
rather than the rendering. Measuring boxes needed a second element, and the slot
is `display: contents` so it has no box to measure against either. The toolbar
test *can* be geometric, because it has four elements that must agree — it
asserts their centres span at most 1px, and fails `[1371, 1371, 1377, 1374]`
without the fix.

## website/templates/snippets/asas/program.html — no `ppv-` id for an ambiguous position (2026-10-02)

Two positions on one asset that describe themselves identically share a `pid`
(`api/position_id.py`): in the reference bundle these are two Cometa stakes on
ASASTATS, two Gora.fi delegations, and three Lofty AMM amounts. The engine never
publishes those (`_asset_positions` drops them), and the dynamic layout already
renders them without an id (`pambig`). Classic still gave each one
`id="ppv-<pid>"`, so the page had duplicate ids. The values involved were
cents, so this was not the cause of the consolidated view drifting from the
total. That cause was the engine diffing against a per-process copy, plus tabs
missing payloads: see the engine and widgets logbooks, same date. The ids now
check `pid_ambiguous` as well. The `data-cat`/`data-val` that
`repaintClassicLive` sums are unchanged.

## website/core/helpers.py — `may_view_bundle`: who may open a bundle of more than 5 addresses (2026-10-03)

Reported 2026-10-03: a logged-out reader opened the 13-address bundle
`E8C829B8...` and the page even kept reloading. The free limit is 5
(`MAX_BUNDLE_SIZE`), but it was only ever applied when a bundle is *made*: a
typed bundle is cut to 5 in `addresses_from_raw`, and a saved bundle name is
capped per tier by `Profile.bundle_size_limit`. Any bundle hash already in the
cache resolved and rendered for whoever asked.

Rule, inferred from how bundles come to exist (a bundle over 5 addresses can
only be a saved bundle name): it opens for the name's owner, for anyone when a
**public** name points at it (public names are globally unique, made to be
shared), and for staff. The hash is recomputed from the resolved addresses
(`bundle_from_addresses`), so an old bookmarked hash is judged by the bundle
it names. Only bundles over 5 cost a query.

Applied where nothing else gates the data: the address page
(`BaseAddressView.dispatch`, before its cache), the export (`ExportView.dispatch`,
which the export POST passes through too), and the NFT collection fragment
(`NftCollectionItemsView`, 404). Left alone on purpose: `SwapEntryView` and
`SwapSourceRedirectView` already require login and act only on addresses linked
to the reader; widgets pass `WidgetAccessMixin`'s per-tier size bands; the API
has its own tiers. A refused page goes to the index with
`BUNDLE_NOT_VIEWABLE_ERROR`.

## website/core/sessions.py — sessions in the database as well as the cache (2026-10-03)

Reported 2026-10-03: a reader found themselves logged out after a deploy (see
`consolidated/LOGOUT-CHECK.md` in the workspace). Sessions lived only in Redis
(`django.contrib.sessions.backends.cache`). That engine treats a failed or
missed cache read as "no session", and `SessionMiddleware` then deletes the
cookie, so one Redis hiccup on one request logs the reader out for good.
Redis was ruled out as full (`noeviction`, 0 evicted, 20 MB), so the exact
moment stays unknown; the fragility does not.

Now `cached_db` (`SESSION_ENGINE = "core.sessions"` in production): reads come
from the cache, and on a miss or a failed read from `django_session`; saves go to
both. Django 5.2's `cached_db` already logs and carries on when the cache write
fails. Two overrides, each with a test that fails without it:

- `cache_key_prefix` is the cache-only engine's (`django.contrib.sessions.cache`),
  so every session that existed before the switch is still found; with
  `cached_db`'s own prefix the deploy would log everyone out once.
- `save` creates the database row when an update finds none: a session from the
  cache-only days has no row, and the plain engine raises `UpdateError`, which
  the middleware turns into a 400.

Made safe to do by the widgets' 2026-10-03 change that moved the live-refresh
per-tab state out of the session: a poll no longer saves the session, so this
is not a database write every 3 s per tab. The weekly `clearsessions` cron now
has rows to clear.

## website/utils/charts.py, static/js/{dynamic,toolbar,address}.js — chart slices keyed by asset id (2026-10-03)

Found going through the screenshot CSVs of 2026-10-03: the dynamic layout's
"Top assets" and "Assets by value" charts summed to 419,868 ALGO where the
assets (total without NFTs) were 451,973, about 32,100 short on every capture.
Unit names are not unique. On bundle `E8C829B8...` the current TINY
(2200000000, ~30,400 ALGO, mostly locked in governance) and the old Tinyman v1
TINY (378382099, 0.07 ALGO) share "TINY", and two assets share "UNIT"
(thousands of ALGO against ~4). The live redraw looked values up by lower-cased
unit (`toolbar.js` `redrawCharts`, `dynamic.js` `redrawLive`), so the small
asset overwrote the big one: the chart showed TINY at 0.08 and UNIT at 4.11.

The classic layout's `repaintClassicLive` keyed values the same way
(`readAssetValues`, `readProgramValues`), so its slices were wrong too. It never
showed in a total because classic computes a pie's title from the page total
(`totalChart`), not from its slices.

Now `_base_chart_data_from_serialized_data` and
`_distribution_chart_data_from_serialized_data` send `ids` beside `labels` (the
asset id per slice, null for "others"; collection names on the NFT chart).
`slices` carries them, `redrawLive` takes a by-id map, which `toolbar.js` builds
from the card ids (`f<asset id>`), and classic adds `readAssetValuesById` /
`readProgramValuesById` with `sliceValue` choosing by id when the payload has
ids. A payload without ids (a page cached before this) uses the unit lookup as
before.

## website/static/js/dynamic.js — the NFT floor chart read its total from the wrong element (2026-10-03)

The dynamic layout's "NFT floor value" chart showed 0.00 for every collection
and in total, while the classic page showed ~297,000 ALGO for the same bundle.
`address_dynamic.html` puts `data-totalnftfloor` on the h1, because the live
refresh replaces `.pricetip` whole every block. `whole("nftfloor")` still read
it off `.pricetip`, so it got 0, and every slice (a percentage times that
total) came out 0. It now reads `.dynamic-page [data-totalnftfloor]`, the rule
`address.js` already uses. The test helper had put the attribute on `.pricetip`,
matching the code instead of the template, so it could not catch this; it now
mounts the h1 as the template renders it.

## deploy/roles/nginx/templates/site_http_block.conf, site_server_block.conf

### 2026-10-03: a page limit that actually applies to address and bundle pages

On 2026-10-03, 01:13–01:27 local, one client (85.137.253.193, Chrome/72) fetched
760 address pages, peaking at 54 in one second (01:26:14). Its own responses
queued to ~3 s, it abandoned 62, the site made 1,537 internal API calls for it
in two minutes, and seven of the engine's `/widgets/alerts/repriced`
notifications timed out at their 2 s limit (the day's other 23,866: p50 12 ms).

The address location already carried `limit_req zone=main burst=5` (4r/m), but
it never ran: the slug location `^/([A-Za-z0-9._-]+)/?$` sits above it and also
matches `/<address>` and `/<hash>`, and nginx uses the first matching regex. It
hands them to `@fallback`, which has no limit. Not one address or hash page got a
503 that day.

The new zone `pages` is keyed by `$page_limit_key`: the client address for a
58-character address or 40-character hash path, empty for everything else, and
an empty key is exempt from `limit_req`. The slug location also serves the
service worker, `/home`, `/profile` and bundle slugs; a plain limit there would
throttle normal browsing. A slug that resolves to a hash is internally redirected
by Lua; nginx applies `limit_req` once per request, so it is not counted twice.

Sizing: a Cluster subscriber may follow 20 addresses, one per tab. Opening or
restoring 20 tabs is 20 page loads in a second or two, so `burst=30 nodelay`;
20 tabs on the plain 60-second reload are 20 a minute, so `rate=30r/m`. The live
poll goes to `/widgets/liverefresh/` and API callers to `/api/v2/...`, neither
of which this zone touches. Visitors sharing one IP (office, VPN, carrier NAT)
share the limit, which is a further reason it is generous. Against the scraper it
would have refused everything after the first 30 pages and then allowed one page
every 2 s.

The old `zone=main` line on the address location is left in place; it is
unreachable for these paths today.

## deploy/molecule/shared/verify.yml

### 2026-10-03: page limit checks

The page-limit assertions check that the `pages` zone and its URI-keyed map
exist, that the limit sits in the slug location (the one that actually serves
addresses; see the nginx templates entry of the same date), that 35 rapid
requests for one address get at least one 503, and that 35 rapid requests for
`/home` get none.

## deploy/roles/nginx/templates/site_http_block.conf, site_server_block.conf

### 2026-10-03 (later): two page zones, by session cookie

Split the page limit by whether the request carries a `sessionid` cookie
(Django's default name; `SESSION_COOKIE_NAME` is not set):

- without one, `pages_anon`: 6r/m, burst 10, nodelay. Enough for a logged-out
  reader's once-a-minute reload plus some clicking; a scraper is refused after
  about 10 pages.
- with one, `pages`: 30r/m, burst 30, nodelay, unchanged from the entry above
  (20 Cluster tabs at once; up to 20 saved bundles is the ceiling of every tier,
  `engine/utils/constants/users.py`).

nginx cannot tell a real session from a made-up cookie or a free account from a
subscriber; a scraper sending any `sessionid` gets the generous zone, which is
still a ceiling. Tier rules, such as the free reader's one bundle a minute, can
only be enforced in Django, where the user is known.

`$page_path` marks address and hash paths; two maps over
`"$page_path:$cookie_sessionid"` give each zone the client address only in its
own case, so each request is counted in exactly one zone. Live refresh is not
affected: polls go to `/widgets/liverefresh/`, and its `HX-Refresh` reload
happens once per change of a page's asset set.

### 2026-10-03 (later still): one zone, lower, for everyone

**Correction to the entry above:** the session-cookie split is withdrawn. Anyone
who has just logged in has a session, so the generous zone protected nothing;
and refreshing many pages is live refresh's job, not repeated page loads.

Now one zone, `pages`, per client IP whoever is logged in: 6r/m (one page every
10 s), burst 20, nodelay. The burst lets a Cluster reader open their 20 addresses
in tabs at once; after that, loads come back one every 10 s. A free reader's
once-a-minute reload is well inside it; live refresh polls are not counted, and
its `HX-Refresh` reload happens only when a page's asset set changes. Against the
01:25 scraper this refuses everything after the 21st page.

### 2026-10-03 (final): the original limit, made to apply

**Correction to the three entries above:** the `pages` zone and its numbers are
withdrawn. The original rule stands, `zone=main`, 4r/m per IP, burst 5 without
`nodelay` (extra requests queue at 15 s intervals; beyond 5 queued they get the
503 page). The defect was only where it sat: on the address location, which no
`/<address>` or `/<hash>` request reaches, because the slug location above it
matches them first. It applied only to longer paths that begin with an address.

Now `zone=main` is keyed by `$main_limit_key`, the client address when `$uri`
matches the address location's own pattern and empty otherwise, and the slug
location carries `limit_req zone=main burst=5` too. The address location behaves
as before (its paths always match the key); the slug location limits only
address and hash pages, so the service worker, `/home`, `/profile` and bundle
slugs stay unlimited. One shared zone, so a page counts once whichever location
serves it.

Accepted cost: a reader opening many address tabs at once gets the first, five
more over ~75 s, and the 503 page for the rest. Keeping pages current is live
refresh's job (polls go to `/widgets/liverefresh/`, not counted).

## deploy/molecule/shared/verify.yml

### 2026-10-03 (final): address-page limit checks

The `pages` checks above are replaced by: `zone=main` keyed by `$main_limit_key`,
the slug location carrying `zone=main`, and 12 rapid requests for `/home` never
refused. No timed check of the address limit itself: without `nodelay` each
queued request waits 15 s, so proving a refusal takes over a minute.

### 2026-10-03: a zone's key cannot change on a reload

Applied by hand on the liveserver, the change above did nothing after
`systemctl reload openresty`: nginx refuses to reuse the shared-memory zone
`main` with a different key (`$binary_remote_addr` -> `$main_limit_key`), so the
master rejects the new configuration and keeps the old one, while the reload
command still reports success (`nginx -t` passes; the refusal is only in
error.log). A restart applies it. The role's handler restarts, so Ansible is not
affected; any manual change of a `limit_req_zone` key needs a restart.

## deploy/roles/nginx/templates/site_server_block.conf

### 2026-10-04: `nodelay` on the address-page limit

Without `nodelay`, a request over 4r/m waits in nginx for the next slot (~15 s)
before reaching Django. In the 14 hours after the limit started applying
(2026-10-03 21:26 → 2026-10-04 11:25) that hurt readers, not scrapers: phone
browsers often send a page twice and abandon the first after ~0.4 s, so the
reader's real request waited ~15 s (99.186.37.203 at 21:55:12 local, 14.8 s;
174.172.46.39 at 03:24 and 03:54; 105.119.10.100 gave up four times at 22:15–22:16
and was served after 28 s and 38 s). A Google Sheet fetching ~10 addresses kept
hitting Google's ~29 s timeout. 63 address-page requests were abandoned while
queued (upstream `-`).

`burst=5 nodelay` keeps the same rate and the same burst: requests within the
burst are served at once, anything over gets the 503 page immediately. Scrapers
are unaffected either way (85.137.253.193 got 2 of 2,434 at 23:44–23:54).

A reload applies it; only a change of a zone's key needs a restart (entry of
2026-10-03 above).

## deploy/molecule/shared/verify.yml

### 2026-10-04: address-page limit, behaviour

With `nodelay` a refusal is immediate, so the limit is now tested by behaviour as
well: 8 rapid loads of one address page must include a 503, and none may take
5 s (a queued request would take ~15 s).

## website/config/settings/production.py

### 2026-10-04: `widgets.inhouse.liverefresh` logger removed

The entry was declared because the root logger is WARNING and would drop the live
widget's INFO/DEBUG lines: one line per reload decision, carrying both holdings
fingerprints that disagreed, added when a reader reported a page reloading seconds
after it was opened and nothing recorded what the comparison saw. Re-enabled at
INFO for the 2026-10-03 deploy; in the 20 hours to 2026-10-04 11:26 it wrote
nothing, and its warnings reach the root logger without it. To diagnose reloads
again, add it back with `"level": "DEBUG"` and `"propagate": False`.

## website/templates/snippets/show_more.html (and its four call sites)

### 2026-10-04: a short section with a small reader fold had no way to its tail

Reported on XFO53HG2F4DHBHMYVN7D2RGFWOZFUZQ3V6KNIDBQAMLEX7RSD5OFPVGIUE in the
dynamic layout: the asset list stopped at BONK, ten rows, and six assets were
unreachable (A200, PHEZZIES, $Poof, INUMOO, xMcRib and the negative ALGO row,
-519.91: a 330.54 balance against an 850.50 Al Goanna borrow). It looked like a
negative-value bug; it was the fold. The reader's stored fold size was 10
(`<html data-fold-assets="10">`), so `toolbar.js` folded after ten, but the
templates rendered "Show more" only when a section held more rows than the
server's fold (`ADDRESS_INITIAL_ASSETS` = 20). With 16 assets there was no
control at all. Same in the classic layout (where `html.prefold` folds by the
reader's size before any script runs) and in both NFT sections.

Now the control is rendered whenever a section has rows, with its wrapper
`hidden` when the server's fold leaves nothing folded
(`length_is_at_most`). `toolbar.js` already set the wrapper's `hidden` from its
own fold on every render. `showmore.js` now paints at load when the reader has a
fold size, so the control appears when that fold hides rows, and hides the
control when the list is no longer than one batch.

## website/static/js/showmore.js

### 2026-10-04: paints at load when the reader chose a fold size

See the `show_more.html` entry of the same date. Without a stored fold size it
still paints nothing until a press, so `html.prefold` stays in force exactly as
before.

---

## website/templates/snippets/nfts/item.html

### 2026-10-04: purchase market links right-aligned, inline rather than flex

The "Last purchase" and "Max purchase" market links sat at the left edge of a
right-aligned column while the "Floor price" link sat under its amount. The
cause was the row they live in: a `flex flex-wrap` container, and flex items
ignore `text-align`, so the column's `md:text-right` never reached them. The
row is now a plain block like the floor's, so it inherits the alignment.
`showTimes` already ends the epoch text with `" ago on "`, so the template's
whitespace is all the gap the link needs.

`md:justify-end` on the flex row was the other fix and was not taken: the class
is not in the committed `static/css/style.tw.css`, and a fresh build of that
file did not reproduce the committed one byte for byte, so adding a class would
have meant shipping an unexplained stylesheet diff with a two-line template fix.

---

## website/utils/explorers.py — engine markers resolved per viewer (2026-10-04)

### `parse_marker`, `marker_link`, `is_escrow_marker`

The engine sends some links as `"{entity}={value}"` markers instead of URLs so
the reader's chosen explorer can be applied here: `application=` and `address=`
(deprecated programs, and since this date abandoned NFT markets' escrows),
`asset=`, `transaction=` and `group=` (NFT purchases). Before this only
`application=` and `address=` were understood, by `program_url` alone.

`group` is in the `EXPLORERS` table only for Allo (`tx/group/{quoted}`) and Pera
(`tx-group/{value}/`). Lora and Algo Surf address a group page by block round as
well as id, which the engine's purchase record does not carry, so `marker_link`
sends their readers to the default explorer for that one entity rather than to
a page that cannot load. Allo answers 404 for a raw group id containing `/` and
200 for the URL-encoded one (checked 2026-10-04); Pera is behind a Cloudflare
challenge from here, so its raw form follows the links Pera itself publishes.
That difference is why templates may use `{quoted}` as well as `{value}`.

The module docstring's claim that the table is duplicated in the engine was not
true on this date: the engine has no copy, which is why it sends markers.

## website/api/main.py

### `resolved_nft_links` (2026-10-04)

The address page renders the engine payload directly and resolves markers per
viewer in the templates. The JSON API returns the same payload, and its NFT
`link` fields were full URLs before markers existed, so the API view resolves
them against the default explorer to keep that contract. It copies only what it
changes, because the payload may be a cached object shared with other requests.
ASA program URLs are not touched: those were already sent to API callers as
`application=` markers before this, and changing them is a separate decision.

## website/templates/snippets/nfts/item.html, website/templates/snippets/dynamic/nft.html

### 2026-10-04: listing, floor and purchase links through `program_url`

"Escrowed by" used to be decided by `'AB2' in market.name`. It is now decided by
the link itself (`is_escrow_link`), so any market added to the engine's
`ABANDONED_NFT_MARKETS` is labelled without a template change. The purchase
links' tooltip said "Show purchase in Allo"; it no longer names an explorer.

## website/utils/explorers.py

### Module docstring corrected (2026-10-04)

It said the explorer table was duplicated in the engine so the engine could
build explorer URLs itself. The engine has no copy and sends markers instead
(see `parse_marker` above), so the docstring now says that. Recorded here
because the earlier entry on this date calls the old wording out as untrue.

## website/templates/snippets/dynamic/nft.html

### 2026-10-04: an escrowed listing's price is "escrowed at", not "asking"

The price stays on the page because the escrow is a contract anyone can still
fill without the market's website, so it is what the owner is exposed to and
the reason they might cancel. "Asking" implied a working market, so the
qualifier changes for escrow links only. Hiding the price was considered and
rejected for that reason; a tooltip saying so was judged unnecessary. The
classic layout already reads "Escrowed by <market>: <price>".

### 2026-10-05: `&nbsp;` between the listing chip and its link

The chip read "ESCROWEDescrowed by Algogems" in production and looked right in
development. `CustomMinifyHtmlMiddleware` (production only; development removes
it) runs `minify-html`, which deletes whitespace between two tags - the
template's newline, a typed space and `&#32;` alike - while keeping a space that
touches text, which is why the classic layout's "Escrowed by <a>" is unharmed.
`&nbsp;` survives as U+00A0. The "listed" chip had the same missing gap before
escrows existed. `core/tests/test_nft_item_links.py` runs the middleware's own
arguments over the rendered snippet so a plain space cannot come back unnoticed.

## website/static/js/toolbar.js

### 2026-10-05: the search reads the page's text, as design 1's does

**What changed.** The dynamic layout matched a hand-picked `data-search` label
per row: name and unit for an asset, type/name/code/unit for a position, the
name alone for a collection. Design 1's `#filter` (`address.js`,
`getNodesThatContain`) matches any text in a row, so the dynamic page could not
find an asset id, a venue named only in a group heading, a provider, or any NFT
inside a collection. Measured on three accounts that day: the labels came to
1.7-2.4 KB per page against 23-219 KB of text on it (WXIVD: 89 collections, 640
NFTs, all rendered because it is under `ADDRESS_DEFER_ITEMS_ABOVE_COLLECTIONS`).

**How it reads.** `haystack` walks an element's text once, joins text nodes
with spaces so a word cannot run into the next, keeps `data-search` too (it
carries a program's type and code, which are not always shown), skips
`script`/`style`/`template`, and caches the lowercased string in a `WeakMap`.
`repaintAfterSwap` replaces the map, because every htmx swap - a collection's
items arriving, the live pass re-rendering an asset's program groups - goes
through it; an element swapped in is a new key and would miss anyway. Typing
then costs one `indexOf` per term per row over strings already built.

**The asset/position rule is kept.** A card's own text excludes its groups and
positions; a position is searched as card text + its group heading + its own
text. So "USDC" still shows every USDC position, and "USDC Tinyman" shows only
the Tinyman one. Collections work the same way over their `.nft-body` items:
a collection whose own text matches keeps every item, otherwise only matching
items show and the collection goes if none do - the behaviour design 1 has
through `showMatchedNodes`.

**Query parsing copied from design 1**, with one fix. Words split on spaces, or
on commas when there are more commas than spaces, and every word must match.
Design 1 kept a trailing comma on a space-split word, so "tinyman, ccc" looked
for "tinyman," and found nothing; commas are stripped from terms here.

**Known and shared with design 1:** label words that appear on every row
("ALGO", "estimated", "floor", "asking") match every row. Above 100 collections
the items are not rendered until opened, so neither layout can find an NFT
inside an unopened collection.

### 2026-10-05: "All collections" - searching items the page did not render

Past `ADDRESS_DEFER_ITEMS_ABOVE_COLLECTIONS` (100) a collection's items arrive
only when it is opened, so the text search above cannot see them. Loading every
collection's markup was rejected: that is the page the threshold exists to
prevent. Embedding the items' text in every such page was rejected too: about
40 bytes per NFT, ~280 KB for a 7,002-NFT account, paid by every reader whether
they search or not.

Instead `#tb-allnft`, rendered only when `defer_items` is true, fetches
`core.views.NftSearchIndexView` on its first press: per collection card id, the
lowercased names, units, titles and ids of its items. It reads the same light
payload the page was built from, which the engine keeps in Redis under its own
key (`InternalAccountBatchedView`), so the press costs a cache read rather than
an evaluation. The text is appended to a collection's own for the
collection-level decision only - it never unhides a rendered item that does not
match. Not stored with the view: a reload starts it off, because a remembered
"on" would refetch on every page load. "Reset view" turns it off. A failed fetch
(503 from the view when the engine is down) leaves it off, with a title saying
the press can be repeated.

The key must equal the card's `id="f{{ coll.name|slugify }}"`; the view uses
the same `slugify` filter function, and `core/tests/test_nft_search_index.py`
renders the template to hold the two together, a `None` name included.
`functional_tests/test_address_dynamic_nfts.py` drives it on a payload of 105
collections.

## website/templates/snippets/asas/program.html, website/templates/snippets/dynamic/position.html

### 2026-10-05: a farm link shows the share of the LP token held there

The engine now sends `share` (percentage, 2 places) and `amount` (this asset's
part) on each LP farm's linked entry; see the engine logbook under
`core/interpretation.py`. Both layouts show "Alpha Arcade stake 91.44%
(0.1078 USDC)". `share_repr` (`core/templatetags/core_extras.py`) prints
"<0.01%" for a share that rounded to 0.00, so a real stake never reads as 0%.

Classic already printed a linked `amount` in the asset's unit; it only gained
the share. The dynamic layout prints the amount **only together with a share**,
because the consensus participation "Expiry" entry also carries an `amount` that
is not a holding, and the dynamic layout never printed linked amounts before.

The share changes only when the user stakes or unstakes, so the live refresh,
which swaps values by `pid` and doesn't re-render linked lines, doesn't need to
carry it. The next full fetch does.

### 2026-10-05: linked links go through `program_url`

dualSTAKE positions (engine `37fd030`) send linked lines for the platforms that
hold the token. A CompX staking or CompX CDP line links to `application=<id>`,
the same explorer marker the position's own program URL uses. Both layouts now
pass `ld.link` through `{% program_url %}`, which resolves a marker against the
viewer's explorer and returns any other link unchanged. Before this, linked
links were printed raw, which was fine only because none of them was a marker.

## website/functional_tests/test_swap_widget.py

### 2026-10-06: `_open_swap_toggle` — clicking Swap before swap.js has bound

`SwapModalBundlePageTest.test_the_modal_spends_from_the_connected_account`
failed about half the time, alone or in the full suite, with ADDRESS where
OTHER was expected.

**It was never the account logic.** A `sessionStorage` log that survives
reloads showed the page unloading 30–110 ms after the test's click, with no
htmx request in between. `performance.timeOrigin` changed across the click, and
on the new page `window.asastatsSwap` was gone (`activeAddress()` null), so the
controller correctly fell back to the server's guess. The cause: htmx delivers
the marker, the modal and `swap.js` together, and the test clicked as soon as
the marker appeared. When `swap.js` had not run yet, there was no delegated
listener to `preventDefault`, so the click followed the toggle's no-JS `href`
and navigated away, losing the wallet stub `_connect` had published.

Suspected first and ruled out: live refresh's `HX-Refresh` (no Redis is
reachable in this environment, and no htmx request preceded the unload) and
`address.js`'s reload timer (60 s against a 12 s test).

The fix is in the test, and both modal helpers share it. A capture-phase
listener cancels the toggle's default action, which only matters before
`swap.js` binds since its handler cancels it anyway. Then the click repeats
until the `<dialog>` reports `open`. A click that arrives early is now a no-op
instead of a navigation. 8/8 passes of the test alone after the change, against
roughly half before; the module passed twice in full.

## website/static/js/address.js

### 2026-10-07: `filterChange` hides the load-more controls and clears inline display on reset

Reported: in the classic layout, a filter that left one NFT collection on screen
still offered "Show 10 more collections", and pressing it seemed to work while
showing nothing until the filter was erased.

Measured in headless Chrome on the 55-collection sample (fold of 10):

- With the filter active, every press moved ten more rows out of `.folded`
  (45 → 35 → 25 → 15 folded) and the label stayed "Show 10 more". The filter
  had hidden those rows with inline `display: none`, so nothing appeared.
  `showmore.js` folds by DOM index and knows nothing about the filter.
- Erasing the filter showed **all 55** collections with 15 still `.folded`.
  `$(".fitem").show()` writes an inline `display` whenever the computed value is
  `none`, which is the case for every folded row. The inline style beats the
  `[data-folding] .fitem.folded` rule, so the fold was gone, the control still
  read "Show 10 more", and "Show fewer" could not put anything back.

Now the control wrappers (`[data-show-more]`'s parent) are hidden while a filter
is active, and the reset clears the inline `display` on `.fitem`,
`.section-list` and `.nfticon` instead of calling `.show()`. That hands each row
back to the stylesheet, so a folded row stays folded and the control's state is
exactly what it was before filtering. A filter still finds and shows a match in
the folded tail, because the inline `display` it sets outranks `.folded`, as it
did before. Nothing hides `.nfticon` or `.section-list` by default (no
stylesheet rule, no inline style in any template), so clearing their inline
display is the same as showing them.

Hiding was chosen over making `showmore.js` count filtered rows: during a
filter every match is already visible, so the control has nothing to offer.
The dynamic layouts are untouched; `toolbar.js` folds by filtered index there.

### 2026-10-07: `wireFetchedItems` fills the purchase times; `fillEpochs` split out of `showTimes`

`showTimes` runs on the summary click, and the items a collection fetches on
open arrive later with empty `span.epoch`, so the classic layout showed "Last
purchase … Rand" with no time at all. Measured: all three epoch spans of an
opened card were `""` after the swap. The swap handler now fills the spans
inside the swapped target, except on a `.dynamic-page`, where `dynamic.js`
(`watchSwaps`) fills them in its own format.

## website/templates/snippets/nfts/collection.html, website/templates/snippets/dynamic/collection.html, website/templates/_nft_collection_items.html, website/templates/snippets/nfts/item.html, website/templates/snippets/dynamic/nft.html

### 2026-10-07: opening a collection morphs its items in; fetched items carry their art in `src`

Reported: in both layouts, opening a collection for the first time made that
section glitch, "like a sudden refresh".

Below `ADDRESS_DEFER_ITEMS_ABOVE_COLLECTIONS` every collection's items are
already on the page, and `deferImages` has promoted their `data-src` at load.
Opening the card fires `hx-get` and the response replaced the body with
`innerHTML`. Measured with a MutationObserver: every item and every `<img>` was
a new node, each inserted with `src=".../static/nft.png"` and switched back to
the art by `deferImages` in the after-swap handler. In between, each image
showed the placeholder: a 256×256 icon in the dynamic layout's square box, and
an unsized image in the classic layout, so the card also changed height.

Two changes, each needed:

- `hx-swap="innerMorph"` (built into htmx 4) instead of `innerHTML`. Items are
  matched by their `id` (the NFT id), so the ones already on screen are kept and
  only the listing and purchase lines the light payload lacks are added.
- `_nft_collection_items.html` includes the item template with `fetched=True`,
  and both item templates then render `src` as the art itself. Deferring exists
  to keep the full images out of the initial page load, and a fragment fetched
  after load has nothing to defer. Without this, morph would faithfully copy the
  placeholder `src` onto the kept `<img>`. `data-src` stays: `deferImages` and
  the selector contract (`img.nft[data-src]`) still rely on it.

After: both layouts keep every item and `<img>` node, `src` never leaves the
art, and the purchase line appears in place. Above the threshold the body is
"Loading items…", which morph replaces like `innerHTML` did, but the art now
arrives in `src`.

Not fixed here, observed while measuring: under a SQLite stand-in for the test
database (the local Postgres credentials in `website/.env` were rejected), the
first authenticated page load deleted the session cookie, so the fragment and
any reload rendered for an anonymous reader. The three "survives a reload"
dynamic tests fail the same way on unchanged code under that setup, so this was
not confirmed on Postgres and is probably an artifact of the stand-in.

## website/core/templatetags/core_extras.py, website/templates/snippets/nfts/item.html, website/templates/snippets/dynamic/nft.html

### `is_claim_link` - an NFT waiting to be claimed (2026-10-07)

The engine now lists an NFT that waits in the owner's Downbad offer wallet
(an accepted offer, not yet claimed) among the owner's listings, with the
link `https://www.downbad.farm/me?tab=offers`. `is_claim_link` recognises that
exact URL (`CLAIM_LINKS`, kept in step with the engine's `DOWNBAD_CLAIM_URL`),
and both NFT templates render it as "Claim on Downbad" with no price: there is
no ask, and the price the engine sends is 0. A listing has no field saying
what kind it is (`NftListing` is price, market, link, currency), which is why
the link carries it, as it does for escrow markers.

## website/templates/snippets/dynamic/livelog.html - live log deduplication key (2026-10-09)

The livelog template renders each row with `data-key="{{ event.round }}|{{ event.kind }}|{{ event.asset }}|{{ event.name }}"`.
This key identifies a row uniquely on a page and is used to deduplicate rows that
arrive from multiple sources on page reload: server-rendered backlog, saved
sessionStorage rows, and the first poll. Gap rows (unread updates counter) have no
key and are never deduplicated. The key is saved with each row in sessionStorage
and restored on page load to prevent duplicates.

**Correction, 2026-10-09.** The key above (`round|kind|asset|name`) did not
identify a row uniquely. Two same-named positions opened in one round got the
same key, and so did floor moves, which carry `collection`, not `asset`. Since
2026-10-09 `data-key` is the event's `id`, `<seq>.<index>`, assigned in the
widget's `_events_of`. See the widgets logbook,
`inhouse/liverefresh - the log cursor, ids and the event-kind filter`.

## website/templates/_swap_entry.html - `data-log-seq` on the live log shell (2026-10-09)

The shell carries the newest backlog `seq` its rows were rendered from.
`liverefresh.js` reads it and sends it as `logsince` on polls until the first
`since`. Without it, the first poll could not tell which events the page already
had. See the widgets logbook for why the newest payload is now rendered and not
left to the first poll.

## website/templates/snippets/dynamic/livelog.html - the `transfer` row (2026-10-09)

The partial loads `core_extras` for `amount_repr` and `abs_value`. The sign is
in the verb (Sent / Received), so the amount is shown unsigned. The ALGO worth
keeps its sign. The address and the USD figure share the `livelog-held` second
line, so the row needed no new CSS. See the widgets logbook, `inhouse/liverefresh
- the transfer row`.

## website/templates/snippets/dynamic/livelog.html - time cell, figures in both currencies, asset price row (2026-10-10)

- Every row starts with `<time class="livelog-time">`, and the grid is now
  time | what | figure (`input.css`). The second line spans from the second
  column.
- `livelogfigure` renders a figure in ALGO, plus in USD when the event
  carries `usd`, as `livelog-algo` / `livelog-usd` twins. The page's currency
  decides which one shows (see the widgets logbook). A `with` variable missing
  from the event arrives as `""`, not `None`, so the partial tests
  `usd or usd == 0`. With `is not None`, a row from before USD figures
  rendered an empty " USD" span.
- `asset_price` rows carry `data-basis`. Prices use `floatformat:'-8g'`, the
  ASA section's own format for a price.
- `_swap_entry.html`: the CSV copy button. `style.tw.css` is rebuilt from
  `input.css`; a rebuild of the previous `input.css` reproduced the committed
  file exactly, so the rebuilt file differs only by these rules.

## website/templates/snippets/dynamic/livelog.html - exchange, liquidity and named positions (2026-10-10)

- `exchange`: "Exchanged A for B", or "Received A, B" / "Sent A, B" when
  everything went one way. The engine splits the legs into `outs` and `ins`,
  so the template needs no filtering to place the commas. The figure is the
  net, signed.
- `liquidity`: "Removed liquidity, <pool>: A, B". The figure is unsigned: it
  is the worth that moved, and the verb says which way.
- `livelogleg`: one leg, with the amount unsigned. Without a name or
  decimals it reads "an asset", as the transfer row does.
- Position rows name the pool when there is one ("Closed Liquidity, Tinyman2 LP
  TALGO-TINY"), and say "×2" when one row stands for several instances.

## website/static/css/input.css - `.total-sub .state-chip` (2026-10-10)

- The "Online" chip in the dynamic page's header sat about 3px above the address
  pills next to it. `.total-sub` is a flex row, which stretches every item to
  the tallest pill. The chip's word is smaller than the pills', so it rode at
  the top of its stretched box. `align-self: center` sizes the chip to its word
  and centres it. The browser test
  `test_the_online_chip_sits_level_with_the_addresses` measures the word's
  middle against the neighbouring pill's middle.

## website/static/css/input.css - `.alerts-form`, `.alerts-full`, `.alerts-list` (2026-10-10)

- The alerts panel now opens with the form (widgets logbook,
  `inhouse/alerts/templates/alerts/_panel.html`). The form's dividing rule moved
  from its top to its bottom, and `.alerts-full`, which stands in for the form
  at the limit, takes the same rule.

## website/static/css/input.css - `.alerts-enable-count` (2026-10-10)

- The account's browser count, on its own line under the enable button. The
  button now speaks only for this browser (widgets logbook, `alerts.js`
  `checkBrowser`). The browser test `AlertsThisBrowserTest` overrides the VAPID
  settings, because without them the enable block is not rendered.

## deploy/roles/nginx - redirected domains and a :443 catch-all (2026-10-11)

- **What prompted it.** Django logged `DisallowedHost` for `asastats.link` and
  `www.asastats.link` about ten times a day. Every one was a scanner: a
  single `GET /` from a cloud range, a fake or ancient browser string, and
  nothing fetched after it. The domain is ours (NameSilo, paid to 2027-01-04),
  and its DNS still points at the liveserver. The `:443` `default_server` was
  the real `www` block, so any name, and any bare-IP request, reached Django.
- **`site_alias_domains`** (empty in `group_vars/all`, `[asastats.link]` in
  `group_vars/production`) gets a block each in `nginx.ssl.conf`: apex and
  `www`, its own certificate, `301` to `https://www.<site_name>`. Not added to
  `ALLOWED_HOSTS`: a second copy of the site would split sign-in cookies,
  break the OAuth and wallet-signing origins, and duplicate every page for
  search engines.
- **Certificates** come from `setup_certs.yml`, through the webroot the `:80`
  `default_server` already serves for every host. `--cert-name <domain>`
  puts each in `/etc/letsencrypt/live/<domain>/`, and the existing daily
  `certbot renew` cron renews it with the others. The block is rendered only for
  a domain whose certificate exists (`nginx_alias_domains`), so a failed
  issuance leaves a debug line instead of an nginx that will not start.
- **The `:443` `default_server`** is now a block with `ssl_reject_handshake on`.
  An unknown name or a bare IP gets no TLS handshake at all, so it never reaches
  Django. `ipv6only=on` moved with it, because it may appear on only one listen
  per socket. Checked before changing it: the server's own HTTPS calls
  (the engine's alerts webhook, about 60,000 a day, and the website's API calls)
  name a host. The webhook gets 200 with redirects off, which rules out `:80`
  (always a 301) and a bare-IP HTTPS URL (its certificate would not verify).
- `:80` is unchanged. Unknown names still get the 301 to `www`, and that block
  is what answers the ACME challenge for the redirected domains.

## website/static/css/input.css - the live log goes above the charts again (2026-10-11)

From 1024px the log had been placed beside the charts in a two-column row. It
now sits above the charts at every width: one column, with the log first. The
reader asked for this, having decided the side-by-side layout was the wrong
call. The `.charts-row` wrapper stays, because the browser tests and the
"move once" guard in `liverefresh.js` both depend on it. Its 1024px rule is
gone, along with the `.livelog { margin-top: 0 }` that went with it. The row's
gap now spaces the two panels. `style.tw.css` was rebuilt with
`build-tailwind.sh`. A rebuild of the previous `input.css` matched the
committed file exactly.

## website/utils/cache.py - `cached_live_holdings` is empty unless the engine is publishing the page (2026-10-11)

The reader reported it: a bookmarked page, opened with Auto-refresh on, loaded
and then reloaded whole a few seconds later, almost every time.

The asgi log showed what happened. Every case was a tab that lived 3-4 s.
The next tab's fingerprint differed in the asset digest, and the counter was
unchanged, so no transaction caused it. For 4LTJKG+13 on 2026-10-11 at 11:58
UTC, the engine's first read of the bundle came at 11:58:33, after the page
was opened. The page had rendered with the `lvh` fingerprint left over from
the bundle's previous watch, hours old. `lvh` has no expiry, by design
(engine `mupdate_live_holdings`). Assets had come and gone since then, so the
first fresh read published a different asset digest, and
`_reload_response` ordered a reload.

The reload changed nothing. The address page is rendered from the API and
cached for 60 s, so its rows were already current. Only the fingerprint it
carried was old.

`cached_live_holdings` now returns "" unless `lvp:{page}` exists. The engine
refreshes that key on every publish and it expires 120 s after the last one.
A page the engine is not watching renders with an empty fingerprint. The
widget then adopts the first published one (`liverefresh:holdings`, widgets
logbook, same date). A transaction landing between the render and the
engine's first read, a window of a few seconds, waits for the next one to
reload.

### Correction, same day: below the charts, not above

The request was for the log *below* the charts; "before" was a typo. On the
dynamic layout the charts are now the row's first child and the log the
second, in one column at every width. The classic layout is unchanged: the
log is still the right-aligned card under the consolidated box, sized to its
content.

## deploy/roles/websockets/templates/daphne-supervisor.conf - `PYTHONUNBUFFERED=1` (2026-10-12)

Daphne writes its access log to stdout, and supervisord collects it through a
pipe. Python block-buffers a pipe, so each of the four `asgi` processes wrote
asgi.log in chunks of about 8 KB, only when its buffer filled or the process
stopped.

The 10-12 sync showed the effect:
- The file's tail stopped at 16:53 UTC on 10-11.
- Its newest line (17:20 UTC) sat in the middle of the file.
- The last 60,000 lines jumped backwards in time by more than a minute 268
  times.
- Nothing served after the 19:37 local restart had arrived, although nginx
  logged daphne answering live-refresh polls at 19:38 and 20:11.

A quiet process could therefore hold a traceback for hours, or lose it if it
was killed.

`PYTHONUNBUFFERED=1` makes every line go out as it is written. The handler
restarts supervisor when the template changes. On a server managed by hand,
`supervisorctl reread && supervisorctl update` restarts the `asgi` group with
the new environment.

## deploy/group_vars/all/vars.yml, deploy/roles/redis/tasks/main.yml - sharing a host with the engine too (2026-10-12)

The backend's deploy can now put its engine on this same host. Its inventory's
cacheserver and liveserver share one address. Nothing in this repository has
to change for that, for three reasons:

- The website reaches the engine only through `ASASTATS_API_URL`.
- It uses Redis only on its own 6380.
- The engine moves its code, venv and scripts to `/var/www/engine.<site>`, so
  they no longer collide with `source/`, `venv/` and `scripts/` here.

What this repository has to keep true on a shared host:

- **It owns the base.** The backend's engine play skips its own `setuphost`
  and `hardening` when colocated, as its api play always has. The two copies
  differ in `/etc/hosts` 127.0.x lines, postfix `mydestination` and fail2ban
  jails. If both ran, each would rewrite the other on every run, and the
  engine's SSH-only jail would drop the nginx jails here.
- **It runs first.** The backend's plays assume the webapp user, nginx and
  PostgreSQL exist.
- **The web-cache port stays 6380.** The guard now refuses 6381 as well as
  6379: 6379 is the backend's read-only replica, and 6381 is its master when
  the engine runs here.

The engine writes `data/` and `static/thumbnails`, `static/icons` under this
site's tree as the same webapp user. Until now lsyncd pushed them there from
cacheserver; on one host the engine writes them directly. The `static`
directory is created by both repositories with identical owner, group and
mode, so neither run changes the other's.

The design and its measurements are in the workspace's
`benchmark/COLOCATION-PLAN.md`.

## website/templates/snippets/dynamic/livelog.html - ALGO price row to four decimals (2026-10-13)

The `price` row rendered both prices with `floatformat:"3"`. ALGO trades near
0.12 USD, so a move the engine reports (it crossed the threshold) could read
"0.121 to 0.121 USD -0.6%": the third decimal is a step of almost 1%. Four
decimals show the move the percentage describes. The `asset_price` row is
unchanged; it already uses `-8g`.

## website/integration_tests/test_api_integration.py - bundle addresses compared sorted (2026-10-13)

`test_integration_api_v2_bundle2_functionality` failed with the same four
addresses in a different order. The engine sorts a bundle's addresses
(`engine/core/helpers.py:_normalize`); the frontend's `create_bundle` caches them
in the order posted and never overwrites. `test_api_views_integration.py` posts
bundle 2 as ADDRESS1, NFD1, ADDRESS2, NFD2, and the key has no expiry, so after
that suite ran once the cached order never matched again. The API promises which
addresses, not their order, so `_test_all` now compares against the sorted cache
value. Normalising `create_bundle` was considered and left for later.

## website/static/css/input.css - classic live log header on one line (2026-10-13)

On classic the summary wrapped to three lines ("Live / log", hint over two)
with plenty of room beside the card. Two causes: the hint's quiet style
(400 weight, 0.72rem, 55% colour) was scoped to `.dynamic-page .charts-hint`,
so on classic it rendered at the summary's 600 weight and 0.78rem; and the card
was capped at 28rem. The hint style now also applies under `.livelog`, "Live
log" got `.livelog-title` with `white-space: nowrap`, and the classic card is
32rem wide (max 100%, so it still narrows and wraps on a phone). The header
measures roughly 27rem with the quiet hint, so 32rem leaves room for the unread
badge. Still sized to what is needed rather than full width, per the 2026-10-11
decision. `test_the_live_log_sits_right_aligned_below_the_consolidated_header`
asserts both spans are a single line box at 1280px.

## website/config/settings/base.py — `INHOUSE_WIDGETS` gains `pnl` (2026-10-13)

The profit and loss widget (`website/widgets/inhouse/pnl/`). This list drives
the widget's static and template paths; `widgets/constants.py` mounts its URLs.
Both lists have to change together.

## website/templates/address.html, address_dynamic.html — "Profit and loss" button (2026-10-13)

Next to "Historic data", gated by the `pnl_access` filter (the P&L manifest
bands) inside the same deployment-capability block. Below Asastatser the
widget also requires a linked address, which the filter cannot see. A free
reader on someone else's address therefore gets the button and, on clicking,
the explanation and the subscriptions page. That is deliberate.
`static/css/style.tw.css` was rebuilt for the widget's new classes.

## website/static/css/input.css — profit and loss hooks (2026-10-13)

The P&L widget's styling moved here from the widget's own stylesheet, per the
one-directional rule in this file. A section at the end styles the `pnl-*`
hooks with theme variables only. `style.tw.css` was rebuilt.

## website/static/css/input.css — pnl on narrow screens (2026-10-14)

Below 640px each `pnl-table` row is a card: the asset name heads it and every
cell is a line labelled from its `data-label`. Text cells (`pnl-text`) align
left in the wide table.

## website/static/css/input.css — P&L table cards below 1024px (2026-10-14)

The P&L table has up to twelve unwrapped columns and needs about 1,100px.
Cards started at 640px, so mid-size screens got a clipped, sideways-scrolling
table. Cards now start below 1024px and sit in an `auto-fill` grid
(minimum 19rem), so a 900px screen shows two across. Checked by screenshotting
a saved OGRUN page in headless Chromium at 900 and 1200px. Above 1024px the
wrapper still scrolls if a Cluster table with long pool names does not fit.

## core/models.py, core/forms.py, core/views.py, utils/fiat.py, static/js/fiat.js — the reader's fiat (2026-10-15)

Phase F2 of `p-l/FIAT-PLAN.md` (workspace root). `Profile.fiat` (default "USD")
holds the fiat a signed-in reader sees instead of USD. It is chosen in a new
"Currency" section of the settings page that every authenticated reader may
use, with no tier check (user decision, 2026-10-14). The model field has no
`choices`: `settings.FIAT_CURRENCIES` feeds the form, so adding a currency needs
no migration. `Profile.currency` (default "ALGO", read nowhere) is left as it is,
by the user's decision.

The engine converts USD with ECB daily rates (engine `pricer/fiat.py`) and
publishes the latest rate per code to this site's Redis as `fxrt`.
`utils.fiat.latest_rates` reads that key at most every five minutes per process.
A failed read keeps the last good rates. `fiat_for_user` answers USD for
anonymous readers, for unknown codes and whenever the rate is missing, so a
figure is never labelled EUR while still in USD.

**No per-reader fiat in `base.html`.** The plan said to stamp `data-fiat` on
`<body>`. `BaseStaticPageView` and the address page are `cache_page`d for 90
minutes and shared between readers, so the first reader's fiat would be served
to everyone. The attributes go only on markup that is rendered per reader or
whose cache key carries the fiat (the address page's key gets a `fiat-<code>`
part in F3). `fiat.js` reads the first `[data-fiat]` element and answers USD
when there is none. It loads from `base.html` before the `otherfooter` page
scripts.

The `cur` localStorage key keeps "ALGO" or a fiat code. `Fiat.isFiatSide` reads
anything but "ALGO" as the fiat side, so a stored "USD" keeps working for a
reader who later picks EUR, with no migration of browser state.

## core/views.py, templates/address*.html, static/js/address.js, toolbar.js, dynamic.js — the address page in the reader's fiat (2026-10-15)

Fiat F3 (`p-l/FIAT-PLAN.md`). The engine still sends ALGO figures, the ALGO per
USD price (`priceusdc`, the `data-price` attribute) and USD totals. The page
converts them to the reader's fiat with the rate on a hidden
`[data-fiat][data-fiat-rate]` span at the top of the page's content.

**Cache key.** `BaseAddressView.dispatch` resolves `fiat_for_user` next to the
layout and adds `-fiat-<code>-` to the `cache_page` key prefix. Readers on one
fiat still share an entry. The rate inside an entry can be up to `CACHE_TTL`
(90 minutes) old, which is immaterial for a daily ECB rate. Every USD reader's
key changed with this, so each address page misses once after the deploy.

**`{% fiat_figure amount fiat "2g" %}`, not a filter.** Django renders a missing
filter *input* as `string_if_invalid`, but raises `VariableDoesNotExist` for a
missing filter *argument* and the page becomes a 500. The live-refresh fragments
render the same partials from an engine payload that may lack `pricealgo` (older
engine), and other include paths may have no `fiat`. So neither value may be a
filter argument. A `simple_tag` resolves its arguments leniently, so both may be
missing: no `fiat` gives USD, no amount gives "". This was found when
`liverefresh`'s older-engine test failed on `{{ fiat|in_fiat:band.pricealgo }}`.
The `in_fiat` filter stays, for an input that is always present.

**JS.** Everything that divided an ALGO figure by `price` to get USD now calls
`algoToFiat` (address.js), and `rate()` in toolbar.js is fiat per ALGO.
`dataset.total * price` (USD to ALGO) is left alone. Units come from `Fiat.code()`.
A stored `cur` of "USD" is the fiat side for an EUR reader (`Fiat.isFiatSide`).
The switch stores the reader's code. `test_helpers.js` loads `fiat.js`
globally, as `base.html` does.

## static/js/consolidated.js — the historic snapshot's fiat (2026-10-15)

`consolidated.js` serves the historic widget's consolidated view (key `hcur`).
Its figures belong to the snapshot shown, so it converts at the snapshot's own
date's rate (`data-snapshot-rate` on `.pricetip`, widgets logbook) rather than
`Fiat.rate()`, which is today's. Without that attribute, or without `fiat.js`,
it shows USD.

## templates/snippets/dynamic/livelog.html, core/views.py — the live log in the reader's fiat (2026-10-15)

Fiat F6 (`p-l/FIAT-PLAN.md`). The engine sends each live-log event's `usd`
figure, worked out at that block's ALGO price. The log shows it in the reader's
fiat through `{% fiat_figure usd fiat "2g" %}` at the latest ECB rate, labelled
with `fiat.code`. That covers ALGO price moves and USD-basis asset price moves
(decision Q6): within a day the EUR move equals the USD move, and only the
16:00 CET rate update separates them. The class names `livelog-usd` and
`livelog-algo` and the shell's `data-cur="USD"` are kept: the CSS and
`liverefresh.js` bind to them, and "USD" there means "the fiat side". Rows
restored on load render in `_swap_entry.html`, which is per reader and never
cached, so `SwapEntryView` puts `fiat` in its context. Live rows get it from the
liverefresh fragment view.

## website/core/views.py — P&L state on the address page (2026-10-16)

Requested: tell readers on the address page when their profit and loss report
is done, the way a built CSV export turns its button primary. `BaseAddressView`
asks `check_pnl_state` for the bundle hash the P&L widget keys by
(`bundle_and_addresses_from_path(url_value)`, so an address maps to its
one-address bundle). That reads the engine's `pnl/<bundle>/state/` with the
website key (engine `docs/logbook.md`, 2026-10-16), and an engine failure
gives `{}`. The view resolves the bundle and passes it in, because `core.helpers`
importing `api.widgets` is a cycle (`api.widgets` → `api.helpers` →
`core.helpers`).

- `processing_pnl`: "Your profit and loss report is being processed." (design
  1 as an info alert under the header, design 2 as a `band-note` beside the tax
  note).
- `pnl_ready` (priced, and no table shown since): the P&L button turns
  `btn-primary` and reads "Profit and loss ready".

Like the tax state, this is a property of the addresses, not of the reader, so
it may sit in the shared page cache. `CACHE_TTL_ADDRESS` is 60 s, so a change
shows within a minute.

`conftest.py` stubs `core.helpers.pnl_state` for every test. Dozens of tests
render the address page with only `check_export_status` mocked, functional
tests included, and without the stub each would call the real engine and pass
on the fallback without anyone noticing.

### Correction, same day: the P&L state lives on the gated button

The band and alert above were wrong. They showed "Your profit and loss report
is being processed." to everyone, logged-out visitors included, and in the
classic design as a full-width alert. The state now changes only the P&L
button, which is already behind `pnl_access`: outlined "Profit and loss:
processing" while it runs, and filled "Profit and loss ready" until a table is
seen. Both notices are gone.

The same report exposed a cache leak: `_entitlement_key` folded in the export
and historic gates but not `pnl_access`, so whoever filled an entry decided
whether others sharing it saw the P&L button. The key is now
`e{export}h{historic}p{pnl}`. Under today's P&L bands every signed-in reader
gets one address, so the bit only ever varies together with the export gate,
and it separates nobody yet. It is there so the key keeps matching the markup
when the bands change.

## website/static/css/input.css - P&L Settings tab (2026-10-16)

`.pnl-tabs` and `.pnl-settings` for the P&L widget's new Settings tab (widgets
`docs/logbook.md`, `inhouse/pnl/templates/pnl/index.html`, 2026-10-16). The
tabs reuse `.pnl-currency`'s pill links. `style.tw.css` was rebuilt with
`build-tailwind.sh`; a rebuild of the previous `input.css` first matched the
committed file exactly.

## website/core/views.py - an invalid address in the URL; the 500 page's link (2026-10-17)

`/IEDY3UI3X7SK7HCDRDRCRSULHWOT4Y6BNEGZGBJ3OD33LEBIYZS35Q6ZQQ` (58 characters,
bad checksum) raised a 500 from `api.helpers.validate_address`. The root form
rejects the same value with "Invalid Algorand address!", but
`BaseAddressView.dispatch` took any 58-character value as an address and only
checked it against the forbidden list. Since 2026-10-16 the page's P&L state
call (`bundle_and_addresses_from_path`, commit `c5d9565`) validates the value,
and its `ValidationError` was not caught. Before that the invalid value went
on to the engine.

`dispatch` now checks a single address with `is_valid_address` first, before
the forbidden list, the cache and anything else, and renders `index.html` with
`AddressForm` bound to the URL value, so the reader sees the form's own error,
as `NameServiceView` does for a name it cannot resolve (status 200, like that
view). A 40-character bundle hash keeps its redirect to the index when unknown.

The 500 page's "Go to the home page" link and logo pointed at `href=""`:
`custom_server_error` rendered `500.html` with no context, so `{{ WEBSITE_URL }}`
was empty. It now passes `WEBSITE_URL` from settings explicitly. Context
processors are deliberately not used there: the handler also serves Redis
outages (`BusyLoadingError`, `ConnectionError`), and a processor that needs
Redis or the database would fail again while rendering the error page. The
other error pages (404, 401, 403_csrf) go through Django's handlers with a
request context and were fine; `500r.html` uses no variables.

## website/static/css/input.css - P&L pricing progress bar (2026-10-17)

`.pnl-pricing` lays out the pricing fragment's label and `<progress>` bar
(widgets `docs/logbook.md`, `_pricing.html`, 2026-10-17). `style.tw.css` rebuilt
with `build-tailwind.sh`; a rebuild of the previous `input.css` first matched
the committed file.

## website/widgethost/enforcement.py - an invalid address or unknown bundle in a widget URL (2026-10-17)

Same bug as the address page's (entry above, `core/views.py`), in the widgets:
`/widgets/historic/<invalid address>`, `/widgets/pnl/…`, and an unknown 40-character
bundle hash raised a 500. Each widget's `test_func` calls
`bundle_and_addresses_from_path`, whose `validate_bundle`/`validate_address` raise
DRF's `ValidationError` (`api/helpers.py` imports it from `rest_framework`), and
nothing between the mixin and Django caught it.

`WidgetAccessMixin.get_test_func` now wraps the view's `test_func`: a Django or DRF
`ValidationError` makes the check fail and is kept as `invalid_path`;
`handle_no_permission` sends such a request to the index with that message
("Invalid Algorand address!", "Bundle doesn't exist!") before any other refusal,
signed in or not. Historic's and P&L's own `handle_no_permission` call `super()`
first, so they need no change; the swap and alerts views get it too. Checked
through the test client on both widgets' URLs.

## website/templates/subscriptions.html - Profit and loss widget lines (2026-10-17)

The P&L widget was missing from the subscriptions page. One line per paid tier,
after the historic widget's line, as agreed with the user on 2026-10-17
(`p-l/PLAN.md` §4): Intro single address; Asastatser single address, periods,
ALGO view, drill-down; Professional up to 5 addresses, MVE, chart, LP
analytics; Cluster up to 20 addresses, CSV export, FIFO. The Free card lists no
features, so its linked-address P&L is not mentioned there. Same classes as the
neighbouring lines: no Tailwind rebuild needed.

## website/static/css/input.css — P&L "Show more" cell and hide button (2026-10-18)

`.pnl-more-cell` (left-aligned, against the table's right-aligned cells) holds
the P&L table's "Show N more" buttons and the "X is hidden … Undo" row.
`.pnl-hide` sets the size of the Hide / Show again button. Widget side: widgets
logbook, R4 (same date).

## website/static/css/input.css — P&L update banner (2026-10-18)

`.pnl-updating` is the banner over the last P&L table while an update runs;
`.pnl-processed` the "Transactions processed … Update" line. Widget side:
widgets logbook (same date).

## website/static/css/input.css — P&L PDF report block (2026-10-18)

`.pnl-report` holds "Prepare PDF report", its checkbox and then the download
link, below the P&L table's CSV button.

## website/core/helpers.py, website/api/client.py — export options sent to the engine (2026-10-18)

`start_export` dropped the export form's options, so the engine never received
MVE or the non-zero choice and both were always off. `core.helpers.start_export`
now passes `provider`, `use_mve` and `non_zero` (and nothing else from the form)
to `api.client.start_export`, which posts them as `options`. The engine side is
`core/views.py:ExportView` in the engine logbook.

## website/static/css/input.css — P&L settings and summary (2026-10-18)

`.pnl-settings form` is a column now, with `.pnl-setting` and
`.pnl-setting-save` rows (the widget's settings form). `.pnl-total small +
small` puts a dot between the two percentages in the summary card. Rebuilt
with `./build-tailwind.sh`.

## website/core/helpers.py:start_export, utils/fiat.py:fiat_code_for_user — the tax CSV in the reader's fiat (2026-10-18)

The export now posts `fiat` with its options when the reader's profile fiat is
not USD; the engine converts the CSV's worth amounts at ECB daily rates (engine
logbook, same date). `fiat_code_for_user` is `fiat_for_user` without the rate
lookup: the conversion uses the engine's stored daily rates, so a missing
latest rate in Redis must not turn the export back to USD. The form says which
currency the CSV uses (`export_fiat`).

## website/api/main.py:values_price — `?fiat=` on the public API (2026-10-18)

`p-l/FIAT-PLAN.md` §11. Every endpoint that took `usd=true` also takes
`fiat=<code>` from `settings.FIAT_CURRENCIES`; `fiat` wins over `usd`, and
`usd=true` stays as the older spelling of `fiat=USD`. Values are converted as
`usd=true` always did, from ALGO at the account's `pricealgo`, which for EUR is
first multiplied by the latest ECB rate the engine publishes (`utils.fiat.latest_rates`).
`account_info.values_in` reports the code. An unknown code is a 400, and so is
EUR while no rate is published, rather than silently answering in USD. The
schema documents `fiat` beside `usd` in the three parameter lists.

## website/templates/features.html — currencies (2026-10-18)

The tracker line now says ALGO, USD or EUR, chosen in the profile, and lists
what follows the choice; the API line says the same of its values.

## website/templates/methodology.html — the public P&L methodology page (2026-10-18)

R5 (`p-l/PLAN.md` §18; public per §20). `/methodology/` (`MethodologyView`,
in the sitemap and the footer's Product list). The rules are the PDF's
(`engine/pnl/templates/pnl/_methodology.html`), reworded for any reader, and
both templates say to change them together. Added here: which tiers have the
other cost methods and the NFT choice, the protocols decoded and the known
gaps. The protocol list names only providers seen in classified output (the
local raw reports' descriptions) or checked by name in the classifier
(`storage/process/amm.py`, `nftlistings.py`, `nftpurchases.py`); it is not
exhaustive. The P&L widget links it from its coverage notes.

## website/functional_tests, website/integration_tests — today's website work covered (2026-10-18)

The user's rule from today: every new page or feature gets functional tests,
and integration tests when it calls the engine.

Functional (run here, Chrome headless):
- `test_methodology_page.py`: reached from the footer, section anchors, real
  lists, the tax-advice line.
- `test_export_page.py`: the form names USD or EUR by the reader's profile, and
  pressing Process starts the export with `fiat` EUR (or without it for USD).
  `_start_export` and `check_export_status` are patched; the test waits for the
  start rather than for the page, because the click returns before the POST
  arrives (the first version passed for USD and failed for EUR on timing).
- `test_pnl_widget.py`: the NFT choice by tier and saving it, the appraised
  badge and value note, `nfts: false` in every evaluate request once a reader
  left NFTs out, and the methodology link. It found the Settings-tab bug fixed
  in the widgets repo (widgets logbook, same date).

Integration (start the engine from `~/dev/backend/engine`; not run here, the
user runs them after syncing):
- `test_pnl_integration.py`: the first P&L integration file. Every scope is
  called for a bundle nothing processed: events `{}`, evaluate, report, chart
  and asset `show_update`, updating `{"updating": None, "rows_at": 0}`, reset
  204, `nfts` false accepted and `"no"` refused, process refused for addresses
  of another bundle (so nothing is queued). `pnl` joined
  `test_widget_scopes_integration.py`'s widgets, its scopes excused as covered
  here; the guard's engine-free checks pass with `--noconftest`.
- `test_api_integration.py`, `TestIntegrationFiatApiV2`: `fiat=USD` equals
  `usd=true`; EUR values are USD values times the published rate (skipped
  while no rate is published); `values_in`; 400 for an unknown code.
- `test_export_options_integration.py`: the engine refuses an unknown fiat, a
  lower-case one and an unknown provider before queueing anything.
- `test_export_integration.py` (skipped module, heavy hardware): the page names
  the CSV currency, and a full EUR export has EUR worth amounts.

## website/templates/snippets/nfts/collection.html, dynamic/collection.html, api/serializers.py — collection ids (2026-10-18)

Each NFT collection row carries `data-collection-id` and
`data-collection-name` when the engine sent an id; the alerts modal builds its
collection list for the `nft_floor` subject from them (widgets logbook, same
date). The site's own API serializer and struct carry `id` too, null for a
payload from an engine that does not send it. Tests: unit (api), functional
(`test_alerts_page.py`, the sample account given ids), integration
(`test_api_integration.py` checks the live API's collections, needs the
engine; `test_alerts_integration.py` fires a floor rule, Redis only).

## website/functional_tests/test_pnl_overrides.py; website/integration_tests/test_pnl_integration.py (PnlOverridesTest); website/templates/methodology.html (#own-figures); website/static/css/input.css (.pnl-override) — R3 (2026-10-18)

Functional tests drive the reader's own figures through the browser with the
engine patched: a value for an unpriced asset, a deposit's cost set and
removed in the drill-down, a server-side error shown in the form (the number
input is turned into text to get past the browser's own check), and no forms
for Intro. The integration tests send overrides to every engine endpoint that
takes them for an unprocessed bundle (all answer as without them) and check
that a negative figure is refused with 400; they need the dev engine, so they
did not run here. The methodology page and the engine's `_methodology.html`
gained a "Your own figures" section together, as their note asks.

## website/functional_tests/test_pnl_overrides.py (PnlWalletsTest); integration own wallets; methodology; .pnl-wallets — R3 step two (2026-10-18)

`PnlWalletsTest` reuses the override tests' setup (it subclasses them and
blanks their tests): a wallet added in Settings is stored and sent as `own`,
removed again, a bad address explained, no section for Intro. The integration
payload gained an `own` address. The methodology's "Your own figures" section
explains other wallets, and that both transfers still count as money out and
in.

## deploy/roles/projectsetup/tasks/environment.yml — API flags (2026-10-19)

`API_TIER_ENFORCED`, `API_TIER_EXEMPT_USER_IDS`, `API_LIVE_ENABLED` and
`API_LIVE_SHARED_TOKEN_USER_IDS` join the rendered keys. Production set
`API_LIVE_*` by hand, and the deploy rewrites the whole `.env`, so they were
deleted on every run (found by comparing renders with the server,
workspace `p-l/envcheck/`).

## deploy/roles/websockets/handlers/main.yml — Daphne restarts with new code (2026-10-19)

A code or `.env` change notified "Reload web server": gunicorn and OpenResty
reloaded, while the Daphne processes (supervisor group `asgi`) kept running
the old code until someone restarted them. They now restart on the same
notification.

Not changed: `templates/asgi-logrotate` sends HUP to `daphne-<env>:*`, a group
that doesn't exist (the program is `asgi`), and `|| true` hides the error.

## deploy/roles/redis/tasks/web_cache.yml — never a replica (2026-10-19)

`redis_6380.conf` starts as a copy of `/etc/redis/redis.conf` (`force: false`).
On the liveserver that file is the backend's 6379 read-only replica. If the
backend's api play ran before the first frontend run, the web cache would
inherit `replicaof` and refuse writes. Any `replicaof`/`slaveof` line is now
removed. Production's file was made long before, so this only guards fresh and
merged hosts.

## deploy/roles/websockets — rolling Daphne restart, asgir and sasgi (2026-10-19)

**Correction to the entry above** (Daphne restarts with new code): it used
`supervisorctl restart asgi:`, which stops all four workers at once. The
user asked for the rolling restart they run by hand on the liveserver
(`asgir` in their `~/.bashrc`).

- `templates/asgir.sh` → `/usr/local/bin/asgir`. It restarts `asgi:asgi0…N-1`
  one at a time and waits for each before the next. A worker counts as back
  when it is RUNNING and its unix socket is newer than the restart; a leftover
  socket file doesn't count. It stops the rollout if a worker isn't back
  within `daphne_restart_timeout` (30 s).
- It re-runs itself with sudo. `N` comes from `daphne_numprocs`, which is
  also the nginx upstream's count.
- `templates/asgi-profile.sh` → `/etc/profile.d/asgi.sh`: the `sasgi` alias.
- Handlers: a code or `.env` change ("Reload web server") runs `asgir`.
- A supervisor config change ("Reload daphne") runs
  `supervisorctl update asgi` instead of restarting the supervisor service.
  That is the only hard restart left, and it restarts only this group.
  `asgir` is skipped when `update` has just restarted the group.

Tested in a container under supervisor with four stand-in workers:
- the rollout never had fewer than 3 of 4 RUNNING;
- a worker that never opens its socket stops the rollout with exit 1;
- `update` prints nothing when nothing changed (so `changed_when` holds), and
  "stopped / updated process group" after a change.

## deploy/roles/projectsetup/tasks/project_scripts.yml — stat with become (2026-10-19)

`Check whether the static build script is present` failed in the user's
production dry run. Every other task under `site_path/source` uses `become`;
this stat ran as the admin user, who can't enter the web user's 0750 tree.

## deploy/roles/nginx/tasks/certbot.yml — a packaged certbot stays (2026-10-19)

The production dry run (`--check`) failed at `Create symbolic link for
Certbot`. On the liveserver `/usr/bin/certbot` is a regular file from Debian's
`certbot` package (`dpkg -S`, February 2024), and `file: state=link` refuses to
turn a file into a link. A real run would have failed there too. That package
renews the certificates: `certbot.timer` runs it, and so does root's 05:22
cron line that `setup_renewal.yml` writes. `/opt/certbot` (pip, January 2025)
exists beside it but nothing calls it.

Every certbot call in both deploy repositories is `certonly -a webroot` or
`renew`, and the packaged certbot handles both. So the link is now made only
when `/usr/bin/certbot` is missing or already a link (a fresh host, where the
pip venv is the only certbot). The packaged binary is left alone rather than
replaced, because replacing it would change which certbot renews production's
certificates.

## website/config/settings/base.py:CHANNEL_LAYERS — `socket_timeout` 30 (2026-10-20)

Reported 2026-10-20: the historic bar chart redrew every few seconds on an
idle page, and a zoom was undone the same way. The asgi log of 2026-10-10
shows why. Every historic socket lived 5–7 s (`WSCONNECT` … `WSDISCONNECT`), and
each one ended with `Exception inside application: Timeout reading from
127.0.0.1:6380` raised from `channels.utils.await_many_dispatch` (16 times, about
one per session). htmx 4's `hx-ws` reconnects on that close (code 1011) after
about 0.5 s and resets its backoff on every open. Each new `connect()` sent the
full-range charts, so the chart redrew and the zoom was lost.

Cause: redis-py 8 gives each connection a 5 s `socket_timeout`
(`DEFAULT_SOCKET_TIMEOUT`, the traceback's `read_response` lines 782/783 are
8.x's). channels_redis 4.3 waits for channel messages with `BZPOPMIN … 5`
(`brpop_timeout`), so an idle wait and the read timeout expire together, and
the read loses. Reproduced on the dev Redis (database 15): an idle
`RedisChannelLayer.receive` raised `TimeoutError` after 5.0 s with the old
`hosts`, and stayed up 14 s with `{"address": …, "socket_timeout": 30}`.
`channels_redis.utils.create_pool` passes the dict's other keys to
`ConnectionPool.from_url`. 30 only has to stay well above `brpop_timeout`.
The address moved into `CHANNEL_LAYER_ADDRESS` to fit 90 columns. Test:
`config/tests/test_settings.py`.

---

## core/appclient.py, core/middleware.py, core/context_processors.py, config/settings/base.py — the ASA Stats app client (2026-10-24)

The new ASA Stats app (`asastats/mobile`, Capacitor) is a native shell that
loads this website. The plan is `capacitor/HANDOFF.md` in the workspace. The
app appends `ASAStatsApp/<major>.<minor>.<patch> (<ios|android>)` to the
WebView's user agent (`mobile/capacitor.config.ts`). `core.appclient` is the
**only** place that parses it: `AppClientMiddleware` sets `request.app_client`
(`AppClient(platform, version)` or None), and the `app_client` context processor
publishes it to templates as `APP_CLIENT`. Nothing else reads the UA.

The regex is strict: exactly three numeric parts, lower-case platform. A token
that does not match is a browser. Failing closed means a malformed app build
gets the plain website, which works, rather than half an app mode.

The per-platform switches are settings rather than constants, so App Review
can be answered without shipping a binary:

- `APP_HIDE_PURCHASE` (default `ios,android`): `purchase_hidden(request)`
  drives the purchase/upgrade calls to action (F10).
- `APP_HIDDEN_WIDGETS_IOS`, `APP_HIDDEN_WIDGETS_ANDROID` (default empty):
  `widget_hidden(request, name)`, for the swap widgets should a reviewer read
  them as an exchange under Apple 3.1.5(iii) (F11).
- `APP_UNSUPPORTED_WALLETS` (default `kibisis,lute`):
  `wallet_supported(request, wallet_id)`. Kibisis is a browser extension and Lute
  a web popup or extension, so neither works inside an app WebView (F7).

An empty variable means an empty list, so `APP_HIDE_PURCHASE=` shows purchase
links in the app.

`IOS_APP` read the `ANDROID_APP` variable (copy-paste slip). It was harmless
while neither was set; fixed here.

### Cache keys: the app gets its own entries (2026-10-24)

`base.html` renders differently for the app, and two views share rendered pages
through `cache_page`: `BaseStaticPageView` (about, FAQ, features, ...) and the
address page's `dispatch`. Neither key carried the client, so the first visitor
would decide for everyone until the entry expired: a browser could get the app
page (no store links, `app.js`) or the app the browser page.

`Vary: User-Agent` was rejected for the reason the address page's `dispatch`
already gives for `Vary: Cookie`: `cache_page` learns its key before the outer
middleware adds headers. And keyed on the whole UA string, every browser build
would get its own entry. Instead `app_cache_prefix(request)` returns
`app-ios`/`app-android` for the app and **None for a browser**. The browser key
is therefore exactly what it was before, and the app adds at most two entries
per page. The address page puts it in front of its existing prefix only when
set.

`BaseStaticPageView` had `cache_page` and `csrf_protect` as class decorators.
They moved into `dispatch` in the same order (cache outside, CSRF inside),
because the prefix needs the request. Inverting them would change which
responses get cached together with a fresh CSRF cookie.

Tests: `core/tests/test_appclient.py` (FAQ, browser after app and app after
browser), `core/tests/test_address_layout.py::TestCacheIsKeyedOnTheAppClient`.

## templates/base.html — app mode (2026-10-24)

With `APP_CLIENT`:

- `<html class="in-app" data-app-platform="ios|android">`, for CSS and for
  `app.js`. The pre-paint script adds `prefold` to the same `class`, which is
  why it uses `classList.add` rather than setting the attribute.
- `viewport-fit=cover` on the viewport meta, plus `body` padding by
  `env(safe-area-inset-*)`. Android 16 with target SDK 36 is edge-to-edge.
  Capacitor 8's SystemBars plugin (`insetsHandling: css`, the default) either
  pads the WebView natively and reports zero insets (WebView < 140, or no
  `cover`), or passes the real insets through to `env()` (WebView ≥ 140 with
  `cover`). `env()` is right in both cases and on iOS. The
  `--safe-area-inset-*` variables the plugin also sets are written by
  `evaluateJavascript` onto `document.documentElement`, which a full page
  navigation discards, so they are not used. Padding `body` rather than
  `header` covers the pages that blank the header (`index`). Fixed-position
  toasts and dialogs are not padded; that is a beta checklist line.
- The App Store / Play Store footer links are not rendered: they would offer
  the app inside itself.
- `js/app.js` loads as a module after `bundle.js`.

**Why the safe-area CSS is an inline `<style>` and not in `style.tw.css`.** A
rebuild with today's `fetch-tailwind.sh` toolchain (Tailwind 4.3.3, latest
daisyUI) does not reproduce the committed stylesheet from an unchanged
`input.css`: daisyUI's output has changed. Committing a rebuild would ship
a daisyUI upgrade to every page as a side effect of the app. The rule is one
line, is sent only to the app, and the CSP's `style-src` already allows
`'unsafe-inline'`. Move it into `input.css` with the next deliberate
stylesheet rebuild.

Tests: `core/tests/test_appclient.py::TestCoreAppClientBaseTemplate`, and
`functional_tests/test_app_client.py` (Chrome with the token via
`--user-agent`, and without).

## wallet/vite.config.ts, wallet/src/app/ — the `app` entry (2026-10-24)

A second Rollup input, `app: src/app/main.ts`, built to `js/app.js` beside
`js/bundle.js` (`entryFileNames` picks by chunk name). It is committed like
`bundle.js`. Building both entries reproduces the committed `bundle.js`
byte for byte, so the entry adds a file and changes nothing in the wallet
bundle. For now it only publishes `window.ASAStatsApp = {isApp: true}`;
splash, links, downloads, back button, push and sign-in come with F3.
Separate from `bundle.js` so browsers never download the Capacitor plugin
code.

**Correction 2026-10-24** to the `wallet/vite.config.ts` entry above: the
second Rollup input did not survive F3. Once `app.js` imported a module that
the wallet bundle also uses (`notify.ts`), Rolldown moved it into a shared
chunk, which rewrote `bundle.js` and re-hashed every lazy chunk. `app.js` is
now built by its own pass, `vite.app.config.ts`, run after the wallet build
by `npm run build`. Two separate builds cannot share chunks, and
`vite.config.ts` is back to what it was before the app. The app's lazy
chunks are the Capacitor plugins' web fallbacks (`dist/app-web-*.js`), which
the native app never loads.

## wallet/src/app/ — `app.js`, the app's native behaviour (F3, 2026-10-24)

One module per behaviour, each with its own Jest file. `main.ts` publishes
`window.ASAStatsApp` (`isApp`, `download(url)`) and wires the modules only when
`Capacitor.isNativePlatform()`. The user-agent token alone puts a page in app
mode; without the bridge (an old shell, a browser sending the token, or spike
check S1 failing) the plugins would only reject.

- `splash.ts`: hides the splash on DOMContentLoaded. The shell auto-hides it
  after 3 s anyway (`mobile/capacitor.config.ts`), so a page that never runs
  this still clears it.
- `links.ts`: a link to another origin opens in the in-app browser sheet
  (`Browser.open`), so the app's page is never replaced by someone else's
  site. A same-origin `target="_blank"` link (Historic data, P&L on the
  address page) opens in place, because the app has no tabs. Other schemes
  (`mailto:`, `tel:`, `perawallet-wc:`) are left to the WebView, which hands
  them to the OS. How wallet hand-offs behave is spike check S3. The listener
  is in the bubble phase and skips clicks that a page script already
  prevented. `window.open` calls are not covered.
- `downloads.ts`: `a[data-app-download]`, and a form or submit button carrying
  the attribute, are fetched with the session cookie. A response with
  `Content-Disposition: attachment` is written to the app's cache directory
  (`Filesystem`, base64) and handed to the share sheet. Anything else (a
  validation error, a "still processing" redirect) is shown the ordinary
  way: a link navigates to where the fetch ended up, a form is submitted
  again natively. The tax form marks its **Download button**, not the form:
  Refresh would otherwise be POSTed twice. The file name is cut down to a
  base name with safe characters, so the server cannot pick a path inside the
  cache. The whole file is held in memory as a blob and then as base64. The
  tax zip can be several MB, so memory on a low-end Android is a beta
  checklist line.
- `backButton.ts` (Android): closes the topmost `<dialog open>`, then an open
  `details.dropdown` (the header menu), then goes back, and on the first page
  calls `App.minimizeApp()` rather than exiting.
- `deepLinks.ts`: an App Link / Universal Link to this site navigates there.
  The `com.asastats.app:/auth` return belongs to F4 and is ignored here.
- `statusBar.ts`: picks light or dark status bar icons from the luminance of
  `<body>`'s computed background, on load and whenever theme.js changes
  `data-theme`. 0.179 is the luminance at which white and black text have
  equal contrast. Only `setStyle` is called. Overlay and inset handling are
  left to Capacitor 8's SystemBars plugin and the safe-area padding in
  base.html; `setOverlaysWebView` would fight them.
- `haptics.ts`: a light impact on `.copy` (site.js's copy-to-clipboard
  buttons, about ten templates) and on anything marked `data-app-haptic`
  (F8's "alert saved").

Not yet: resume after a long background (spike check S7 decides what has to
reconnect), push (F8), sign-in (F4).

Versions: the `@capacitor/*` packages are pinned exactly to the versions in
`mobile/package.json`. The JS half speaks to the native half of the same
plugin, so bump both together.

## core/views_app.py, config/urls.py, nginx site_server_block.conf — Universal Links and App Links (F9, 2026-10-24)

`/.well-known/apple-app-site-association` (no `.json` suffix, served as
`application/json`, never redirected) and `/.well-known/assetlinks.json` are
views rather than static files, because the Apple team id
(`APPLE_APP_ID_PREFIX`, default `DF2V3954Z7`) and the Android signing
fingerprints (`ANDROID_CERT_SHA256`, comma list) are deployment settings. Both
are routed ahead of the `core.urls` catch-all. nginx has `location =` blocks
for them that go straight to Django. `location /` would also have reached
Django through `try_files` and `@fallback`; the exact match says it on
purpose.

AASA components: the excludes come first, because Apple applies the first
component that matches, then `/*`. Excluded: `/accounts/*` (the OAuth
callbacks must stay in the sign-in browser sheet; see F4), `/api/*`,
`/app/auth/*`, `/static/*`, `/admin/*`, `/captcha/*`. The Android manifest
lists page prefixes instead, because `pathPattern` cannot exclude
(mobile `docs/logbook.md`).

`assetlinks.json` is `[]` until `ANDROID_CERT_SHA256` is set. It must carry the
**Play App Signing** key's SHA-256 (Play Console → App signing), which is
what store installs are signed with. Add the upload key's for builds installed
outside Play.

Only `www.asastats.com`: the apex `asastats.com` redirects to www on both
ports (`nginx.ssl.conf`), so it is not a host the app can claim (Apple fetches
the AASA without following redirects).

Tests: `core/tests/test_views_app.py`.

## core/appclient.py:purchase_hidden, core/context_processors.py, templates — no purchase calls to action in the app (F10, 2026-10-24)

Decision D4: inside the ASA Stats app there is no link or call to action
towards buying a tier or the token (Apple 3.1.1/3.1.3 and 3.1.1(a); Play
payments policy). `purchase_hidden(request)` is true for the app on the
platforms in `APP_HIDE_PURCHASE` (both by default). The `app_client` context
processor publishes it as `PURCHASE_HIDDEN`, together with the neutral
`PURCHASE_HIDDEN_TEXT` ("Not included in your current plan.").

Inventory, 2026-10-24, and what the app gets:

- Header (signed out): the Subscriptions entry is dropped (`main_navigation`).
- Footer: Subscriptions, Buy ASASTATS, Pact liquidity and Tinyman liquidity
  are not rendered. Tokenomics stays: it describes the token, it does not
  sell it.
- FAQ: "Where can I buy ASASTATS?" and "Can I upgrade or cancel my
  subscription?" are not rendered, nor is the "View Subscription Plans"
  link. "How are subscriptions handled?" stays as information.
- `/subscriptions/`: the plans, features and prices stay as information.
  "How to Subscribe" and the four Subtopia SUBSCRIBE buttons are not
  rendered. The page stays reachable because the permission mixins still
  redirect there.
- Profile settings (explorer, live refresh, layouts, row folding): the
  locked-feature hint keeps its tier sentence but is not a link, and "Tap to
  upgrade." / "Subscribe to remove the limit." are not rendered. Profile
  appearance: the locked Fonts tab is a non-link `<span>`. Profile account:
  "See what each tier includes" is not rendered.
- `_swap_entry.html`: "Subscribe for unlimited" is not rendered.
- Sitemap: the subscriptions entry is not rendered.
- `ADJUST_BUNDLE_NAMES_SIZE_ERROR_APP` (`core.permissions`): the message
  without its link.
- Widgets (alerts, historic, P&L): see the widgets logbook.

Judgment calls, flagged to the user: the token buy and liquidity links are
hidden too, because buying ASASTATS is how a tier is bought. The OpenAPI
description (`utils/constants/apiv2.py`) still links "are subscribed" to
`/subscriptions/`. It is a static schema string, and in the app that page
shows no purchase steps.

Cache: FAQ, subscriptions and the address page are `cache_page`d. App
entries are keyed per platform (`app_cache_prefix`, F2), so per-platform
values of `APP_HIDE_PURCHASE` cannot leak into each other. After changing
the setting, existing entries are served until they expire (`CACHE_TTL`).

Tests: `core/tests/test_appclient.py` (`TestCoreAppClientPurchaseHidden*`),
`core/tests/test_permissions.py::TestCorePermissionsInApp`,
`functional_tests/test_app_client.py::AppPurchaseLinksTest`.

## core/tests/test_template_nesting.py — nested arms (2026-10-24)

`_primary_branch` dropped `{% else %}` / `{% elif %}` arms with regexes that
stopped at the **first** following `{% endif %}`. An `{% if %}` nested inside
an else arm therefore cut that arm short, and its remaining markup was checked
as if it were the primary branch. F10's guards (an `{% if PURCHASE_HIDDEN %}`
inside existing else arms in `profile_settings.html` and the alerts
`_toolbar.html` / `modal.html`) tripped it. It is now a walker over the block
tags that keeps text only while every enclosing `if`/`for` is in its first
arm.

Correction to the module's earlier premise: `password_reset_from_key.html`
and `program.html` were not straddling branches. They were this artifact. Both
balance on their primary branch, and `BRANCH_STRADDLING` is empty.

## config/tests/test_urls.py — eleven root patterns (2026-10-24)

The guard moves from 9 to 11 for the two `.well-known` routes (F9), which sit
ahead of the `core.urls` catch-all on purpose.

## core/middleware.py:AppClientMiddleware, core/appclient.py:hidden_widgets, core/views.py (swap entry), templates — per-platform widget switch (F11, 2026-10-24)

Decision D5: swap widgets are shown in the app, but can be switched off per
platform without a new app build, should App Review read a DEX swap signed
in the user's own wallet as an "exchange" (Apple 3.1.5(iii)). The mechanism is
general: `APP_HIDDEN_WIDGETS_IOS` / `APP_HIDDEN_WIDGETS_ANDROID` take any widget
names from `INHOUSE_WIDGETS`. Both are empty by default.

- **Gate:** `AppClientMiddleware` raises `Http404` for `/widgets/<name>/…`
  when `<name>` is hidden on the app's platform. Every view of a widget,
  including htmx fragments and swap endpoints, is mounted under its name
  (`widgets/urls.py`), so one check covers all of them. Websocket routes
  (Channels) are not HTTP and are not gated. They are only opened by the
  widget's own page, which is gated.
- **Entry points** read `HIDDEN_WIDGETS` (context processor; empty in a
  browser): the historic and P&L buttons on the address pages, home and
  index; the per-asset Swap link in the address accordion (`swapcore`); the
  alerts toolbar in `_swap_entry.html`. The address pages are cached per
  platform for the app (`app_cache_prefix`), so a hidden button cannot leak
  between iOS and Android, or into a browser.
- **The per-reader swap entry** (`SwapEntryView` context) leaves out the swap
  marker when `swapcore` *or the reader's preferred router* is hidden, the
  dust sweep when `dustsweep` is, and the live-refresh marker when
  `liverefresh` is. Swap and sweep are now gated separately (both still on
  linkage), so hiding one keeps the other; `swap_addresses` is computed from
  `linked` itself rather than borrowed from the sweep's context.

To hide swaps on iOS: `APP_HIDDEN_WIDGETS_IOS=swapcore` (the routers then have
no entry point). The profile settings page still offers every router as the
preferred one; a hidden router simply produces no swap entry.

Tests: `core/tests/test_appclient.py::TestCoreAppClientHiddenWidgets`,
`core/tests/test_views.py::SwapEntryHiddenWidgetsTest`,
`functional_tests/test_app_client.py::AppHiddenWidgetsTest`.

**Correction 2026-10-24** to the F11 entry above: the templates do not read a
`HIDDEN_WIDGETS` context variable any more. `{% if 'pnl' not in HIDDEN_WIDGETS %}`
failed **closed**: a render without context processors (`render_to_string`
without a request, as the address template tests do) leaves the variable
undefined. The `in` test then errors inside `{% if %}`, which Django
evaluates as false, so the buttons vanished. A filter taking the variable as
its argument fails the same way. The templates now use
`request|widget_shown:'pnl'` (`core_extras.widget_shown`), keyed on the
request itself: a missing request resolves to None, which is a browser, which
hides nothing. `HIDDEN_WIDGETS` was removed from the context processor.

## core/forms.py:DeactivateProfileForm, core/signals.py:user_deactivated, utils/userhelpers.py:delete_deactivated, templates — account deletion in the app (F6, 2026-10-24)

Apple 5.1.1(v) and Google Play require that an account can be deleted from
inside the app, and Play also needs a public web page for it. Deletion already
existed (D9). "Deactivate" sets `is_active = False`, and the weekly cron
`deletedeactivated` (Wednesdays 23:20) hard-deletes inactive users, so an
account is gone **within 7 days** at most. Apple accepts deletion that
completes later if the user is told when.

- Wording: the profile account page, `deactivate_profile.html` and allauth's
  `account_inactive.html` now say "Delete account" and "permanently deleted
  within 7 days … cannot be restored". The URL name `deactivate_profile`, the
  form id `deactivate_profile` and the link id `id_deactivate` are
  unchanged, because tests and scripts bind to them.
- `/account-deletion/` (`AccountDeletionView`, public, cached like the other
  static pages, in the sitemap): how to delete, when, what goes, what stays
  (public chain data, routine server logs), and a contact. The contact renders
  `info@{{ WEBSITE_DOMAIN }}`, the same as `asm-privacy.html`, which comes out
  as `info@www.asastats.com`. Flagged to the user to confirm the mailbox.
- `user_deactivated` (a `core.signals` Signal) is sent when the account is
  closed. Receivers stop what must not wait a week: the alerts widget deletes
  push subscriptions, and F8's native devices will follow. A signal, so that
  `core` imports no widget model.
- Data audit, 2026-10-24. Every relation to the user or the profile is
  `CASCADE`: Profile; BundleName and walletauth LinkedAddress (via the
  profile); WalletNonce; alerts AlertRule and PushSubscription; pnl PnlBundle,
  PnlSettings, PnlHiddenAsset, PnlOverride; allauth EmailAddress and
  SocialAccount (allauth's own cascade). The one row no cascade reaches is
  `LiveAllowanceBucket`, keyed by the string `u:<pk>`, which
  `delete_deactivated` now deletes. Redis live-refresh spend keys expire on
  their own (`SPEND_TTL`). `WalletLoginNonce` is bound to an address, not a
  user, and expires in 5 minutes. Sessions on the user's other devices stay
  in the session store until they expire, but they point at a user that no
  longer exists and carry nothing else. The test creates one of each row for a
  closed account and for a kept one, and asserts the closed account's rows are
  all gone and the kept account's are not.

Tests: `utils/tests/test_userhelpers.py::TestUserHelpersDeleteDeactivatedLeavesNothing`,
`core/tests/test_forms.py` (signal), `core/tests/test_views.py::AccountDeletionPageTest`,
`functional_tests/test_static_pages.py::test_account_deletion_page_is_public_and_says_when`,
`functional_tests/test_profile_account.py` (new wording).

## templates/asm-privacy.html — the app's privacy policy (F12, 2026-10-24)

The URL stays: both store listings already point at `/asm-privacy/`. The page
described the Flutter "ASA Stats Mobile" app, which collected nothing because
it had no accounts. The 1.1 app is the website, so the policy now lists what
the website collects for an account: email and username, optional name,
social sign-in details, linked wallet addresses, saved bundles, alerts and
P&L figures, push tokens (F8), and server logs. It also names the third
parties (FCM/APNs, sign-in providers, wallets and WalletConnect, the stores),
retention, deletion (linking `/account-deletion/`), security, children and the
earlier versions.

Facts it relies on, so a change to them is a change to this page: nginx
access logs follow the distribution's logrotate (14 daily files, so "about
two weeks"); `clearsessions` runs weekly; account deletion completes within
7 days (`deletedeactivated`, F6); the app has no analytics, advertising or
crash-reporting SDK. The App Store privacy labels and the Play Data safety
answers in the workspace's `capacitor/STORE-LISTING.md` are drafted from the
same list.

The website's own policy (`static/auth_privacy.html`) is separate and still
says the site "does not log any data" and names a DEACTIVATE button. Both
are out of date; flagged to the user rather than rewritten here. The contact
line renders `info@{{ WEBSITE_DOMAIN }}` (`info@www.asastats.com`), as on the
deletion page; the mailbox is waiting on the user's confirmation.

## config/settings/base.py (APPLE_*), templates/socialaccount/snippets/apple_button.html, nginx ssl.conf — Sign in with Apple (F5, 2026-10-24)

Apple 4.8: an app whose primary account can be created with a third-party
login (Google, X, …) must also offer an equivalent that limits data to name and
email and lets the user hide the email. allauth's `apple` provider is installed
for the whole site; inside the app it will go through the system-browser
flow (F4) like every other provider.

- Settings, all empty by default: `APPLE_CLIENT_ID` (the **Services ID**, e.g.
  `com.asastats.web`), `APPLE_KEY_ID`, `APPLE_TEAM_ID`, `APPLE_PRIVATE_KEY_FILE`
  (a path to the `.p8`, read with `utils.helpers.read_optional_file`).
  allauth names them oddly: `client_id` = Services ID, `secret` = key id,
  `key` = team id, `settings.certificate_key` = the key itself. It signs the
  client secret (ES256 JWT) from them for each token exchange.
- `APPLE_SIGN_IN_ENABLED` is true only when all four are present. The button
  (`apple_button.html`, in the login modal's social tab and in
  `account/base_auth.html`, first in the list) and the Apple entry in
  `socialaccount/snippets/provider_list.html` render only then. Production
  therefore shows nothing until the keys exist.
- Styling: Apple's guidelines ask for the logo and "Sign in with Apple" on a
  black (or white) button, at least as prominent as the others. The colours
  are an inline `style`: the committed stylesheet has no `bg-black`, and a
  rebuild currently drags in a daisyUI upgrade (see the F2 entry).
- CSP `form-action` gains `https://appleid.apple.com`. The flow starts with a
  POST from allauth's confirmation page that redirects there, and
  `form-action` also governs where a form submission may redirect.
- Apple returns to `/accounts/apple/login/callback/` with a **cross-site
  `form_post`**, which carries no `SameSite=Lax` session cookie. allauth
  stores that response in its own short-lived cookie and redirects to a normal
  GET callback (`apple_post_callback`). It still has to be proven by a real
  round trip on staging, a user action.

**Not done: token revocation on account deletion.** Apple's account deletion
guidance asks apps that offer Sign in with Apple to revoke the user's tokens
through its REST API when the account is deleted. allauth neither revokes nor
keeps provider tokens unless `SOCIALACCOUNT_STORE_TOKENS` is on, and that
setting would store every provider's tokens. Options were put to the user.

Tests: `core/tests/test_sign_in_with_apple.py`,
`core/tests/test_allauth_providers.py` (Apple added: host, redirect_uri, the
POST-only callback), `utils/tests/test_helpers.py::TestUtilsHelpersReadOptionalFile`,
`functional_tests/test_auth_pages.py::SignInWithAppleTest`.

## core/apple.py, core/models.py:AppleSignInToken, core/signals.py — revoking Sign in with Apple tokens (F5, 2026-10-24)

Apple's account deletion guidance asks an app that offers Sign in with Apple
to revoke the user's tokens through its REST API when the account is deleted.
The user chose (2026-10-24) to keep **Apple's refresh token only**, rather than
turn on `SOCIALACCOUNT_STORE_TOKENS`, which would store every provider's
tokens.

- `AppleSignInToken` (one row per user, `CASCADE`, migration `0011`) holds
  that refresh token and nothing else. It is written by
  `keep_apple_token` from three allauth signals that each carry the
  `sociallogin`: `user_signed_up` (new account), `social_account_updated`
  (returning login) and `social_account_added` (Apple connected to an existing
  account). allauth's Apple adapter puts the refresh token in
  `token.token_secret`.
- On `user_deactivated` (the account is closed), `revoke_for_user` POSTs it to
  `https://appleid.apple.com/auth/revoke` with an ES256 client secret
  (`apple_client_secret`: iss = team id, sub = Services ID, kid = key id,
  5 minutes). On success the row is deleted. If Apple refuses or cannot be
  reached, it is kept, and `delete_deactivated` tries again before the
  account is hard-deleted; the cascade removes it either way. Without the
  Apple keys configured nothing is sent (logged).
- The app privacy policy says this in one clause (Sign in with Apple
  bullet).

Tests: `core/tests/test_sign_in_with_apple.py` (secret claims verified against a
generated P-256 key; revoke success, refusal, network failure, unconfigured;
capture from each signal; the deactivation and deletion paths), and the F6
audit test now includes the table.

**Correction 2026-10-24** to the F12 and F6 entries above: the contact address
is `info@asastats.com`, rendered as `info@{{ WEBSITE_BASE_DOMAIN }}` (the user
confirmed the mailbox). `WEBSITE_BASE_DOMAIN` was added to `global_constants`.

## wallet/src/app/push.ts, config/settings/base.py (FCM_*), requirements/base.txt — alerts as native notifications (F8, 2026-10-25)

The app's WebView has no Web Push, so the alerts widget reaches phones through
Firebase Cloud Messaging (widgets `docs/logbook.md`, "native push to the ASA
Stats app", has the server side). This is the app half.

- **The plugin is reached with `registerPlugin("FirebaseMessaging")`, not by
  importing `@capacitor-firebase/messaging`.** That package's web
  implementation imports `firebase/messaging` (checked in 8.5.2,
  `dist/esm/web.js`). Vite would have to resolve it: either the build fails
  or the Firebase web SDK ends up in `dist/`. `app.js` only runs on the native
  platform, where `registerPlugin` proxies to the native plugin the shell
  registers (`mobile/` pins the package). So the package is **not** a
  dependency of `frontend/wallet`; `push.ts` declares the few methods it
  calls. If the plugin's API changes in `mobile/`, update those declarations.
- **The contract with widgets `alerts.js`:** `window.ASAStatsApp.enablePush(urls)`
  resolves `{ok, message}` (never rejects in practice; alerts.js catches
  anyway), `checkPush(urls)` resolves a boolean and never prompts,
  `disablePush()` never throws. `urls` are the modal's
  `data-device-register-url` / `data-device-unregister-url`.
- **The urls are kept in localStorage (`asastats.push`)** once a device is on,
  because a refreshed token (`tokenReceived`) and a logout happen on pages
  that do not carry the alerts modal. Its presence also means "this device
  was turned on", so nothing is registered for a reader who never asked.
- **Logout unregisters first.** `ACCOUNT_LOGOUT_ON_GET` is on, so a tap on any
  link to `/accounts/logout/` logs out at once; the click is taken over,
  `disablePush()` runs, then the link is followed. The confirmation page's POST
  form is handled the same way. Matched by path rather than by a data
  attribute so no template had to change. Offline, the unregister fails and
  the logout still goes ahead; the server's re-home rule (`update_or_create`
  on the token) moves the phone to whoever signs in next.
- **A tapped notification opens `data.url` only when it is same-origin.** Every
  page of the site can call the plugins (HANDOFF §3), so a URL from a
  notification payload is treated as untrusted.
- `register()` sends `Capacitor.getPlatform()` and `App.getInfo().version` as
  `platform` / `app_version`.
- Built with `npm run build`: `bundle.js` and the `dist/app-web-*` chunks were
  byte-identical; only `js/app.js` changed. No new chunk appeared, which is
  the check that no Firebase web code was pulled in.

Settings: `FCM_PROJECT_ID`, `FCM_CREDENTIALS_FILE` (both empty by default = off),
in the Ansible env list. `google-auth` is in `requirements/base.txt` so the
project role installs it; the sender imports it lazily, so a server without it
still starts. Values and the key file: `capacitor/ENV-VARS.md` in the workspace.

Data audit (addendum to the F6 entry above, 2026-10-25): `NativePushDevice`
(widgets alerts) is `CASCADE` on the user, deleted at once by a
`user_deactivated` receiver, and is one of the rows in
`TestUserHelpersDeleteDeactivatedLeavesNothing`.

Tests: `wallet/src/app/push.test.ts`, `wallet/src/app/main.test.ts`,
`utils/tests/test_userhelpers.py::TestUserHelpersDeleteDeactivatedLeavesNothing`,
`integration_tests/test_alerts_integration.py::AlertsMigrationsTest`.

## website/static/img/social/{discord,github,google,reddit,twitter}.png — cropped to square (2026-10-25)

The five icons were 64×96 PNGs with a 64×64 logo and 16 px of transparent
padding above and below. Shown as `h-5 w-5` in the social sign-in buttons they
were squashed to the wrong ratio. Cropped to their 64×64 content so the
templates need no change. The `*24.png` files were already square.

## templates/socialaccount/snippets/apple_button.html — outlined like the others (2026-10-25)

Correction to the F5 entry above ("Styling"): the button is no longer black.
At the user's request it is `btn btn-outline` like the other providers, with
no inline colours, and the Apple logo uses `currentColor`, so it follows the
theme's text colour. Apple's guidelines also allow a white button with a black
outline, which is what light themes now show. On dark themes the logo and
text are light on dark; if App Review objects, the black button is the
earlier version of this file.

## core/views_appauth.py, core/models.py:AppLoginTicket, core/urls_appauth.py, core/views_app.py (webcredentials), templates/appauth/ — the app's system-browser sign-in (F4, 2026-10-26)

Google refuses OAuth inside an embedded WebView and Apple wants the system
sheet, so in the app the social buttons sign in through the system browser,
whose session is separate from the WebView's. The browser hands the app a
one-time ticket and the WebView trades it for its own session. The design,
its threat table and the user's answers are in `capacitor/F4-DESIGN.md`
(§9 supersedes §3, §5 and §6 where it says so).

- **`start` logs the browser out first.** On Android the Auth Tab shares
  Chrome's cookies, and a session already in Chrome (somebody else's, or one
  planted for login CSRF) must not reach the app. It also keeps
  `session["app_auth"]` alive through allauth's `login()`: Django flushes the
  session when a *different* user logs in and only cycles the key from an
  anonymous one.
- **`start` renders an auto-submitted POST** to `/accounts/<provider>/login/`:
  allauth refuses a GET there (`SOCIALACCOUNT_LOGIN_ON_GET` stays off). The
  button still works with JavaScript off.
- **The callback is https, never a custom scheme** (user's Q5 = a). A custom
  scheme returns to whichever app opened the sheet, so a malicious app could
  start the flow with its own challenge and catch a ticket for the victim
  (a provider may sign the victim in without typing). `/app/auth/return/` is
  matched by the OS instead: iOS 17.4+ delivers it only to an app named in
  the AASA `webcredentials`, Chrome's Auth Tab (137+) only to an app the
  asset links name. Devices without either get no social sign-in in the app.
  The `complete` redirect is relative so it stays on the host the OS checks.
- **Any attempt spends a known ticket**, a wrong verifier included, so a
  stolen ticket cannot be retried against guesses. Every refusal answers the
  same 400 page; the reason goes to the INFO log only.
- **Throttle**: a `SimpleRateThrottle` keyed by IP whether or not the client
  is signed in (`AnonRateThrottle` skips signed-in users), rate
  `app-auth-redeem` in `REST_FRAMEWORK`. Reusing DRF's class in a plain view
  replaced the planned cache helper: same cache, already tested.
- **Old tickets** are deleted on every new one (older than ten minutes), so
  no cron job exists for them. The F6 deletion audit includes the model.
- Assumed, to confirm on a device: Chrome's Auth Tab verification reads the
  `handle_all_urls` relation `assetlinks.json` already serves.

## templates/socialaccount/snippets/provider_list.html — no Google connect in the app (2026-10-26)

The profile's connections page connects inside the WebView, which Google
refuses. In app mode its button is replaced by a note to connect on the
website (user's answer to F4 Q3). The check is `APP_CLIENT`, which is falsy
when the template renders without the context processor, so it fails open.

## website/tailwind-toolchain.sh, fetch-tailwind.sh, build-tailwind.sh, core/tests/test_stylesheet_build.py — a pinned toolchain (2026-10-26)

`fetch-tailwind.sh` used to download the *latest* Tailwind binary and daisyUI
plugins. The user's machine and this one ended up with different daisyUI
releases, the two built different bytes from the same templates, and
`test_the_committed_stylesheet_is_not_behind_the_templates` failed here with
"the same classes are defined either way" although nobody was behind on a
rebuild. It went green each time the user rebuilt on this machine and red
again when a stylesheet built elsewhere was synced in.

Now `tailwind-toolchain.sh` pins Tailwind v4.3.3 and daisyUI v5.7.50 with the
SHA-256 of every release asset (Tailwind's from its release `sha256sums.txt`;
the four platforms the fetch script knows). `fetch-tailwind.sh` downloads
exactly those and refuses a mismatch, `build-tailwind.sh` refuses to build
with anything else, and the test skips with the mismatch named instead of
reporting a stale build. The pins are the files this machine already had on
2026-10-26 (both daisyUI files byte-identical to the v5.7.50 release, the
binary to v4.3.3's `linux-arm64`), so the stylesheet the user rebuilt here
is what the pinned toolchain builds.

Upgrading is deliberate: change both versions and every checksum, rebuild,
and commit the stylesheet in the same commit; every machine then runs
`fetch-tailwind.sh` once.

## wallet/src/app/resume.ts — wake the wallet sockets on resume (S3, 2026-10-26)

Spike S3 on Android (Redmi 9, Android 11, MIUI): Pera and Defly connect,
the wallet approves, the app comes back on the same page and nothing
happens; in Chrome and Firefox on the same phone it finishes. Still so on the
store build (Internal app sharing), 2026-10-26.

Pera Connect 1.6 and Defly Connect 1.2 wait for the wallet's answer on a
WalletConnect v1 socket (`@walletconnect/socket-transport` 1.8, bundled in
`static/dist/index-*.js`). That transport reconnects only when the socket
fires `close` or the window fires `online`, and on every reconnect it
re-subscribes, whereupon the bridge delivers what it queued meanwhile (the
approval). When Android freezes the app's process in the background, the
socket can die without a `close` ever arriving, and the page waits on it
forever. Chrome is not frozen that way, which fits it working there.

`installResume` fires `online` on the window on every Capacitor `resume`.
The transport opens a fresh socket, closes the old one and re-subscribes.
Nothing else on the site listens for `online` (checked 2026-10-26), and a
spare reconnect when the socket was healthy costs one socket. This is the
hypothesis-driven fix; whether it is the cause is settled on the phone. If it
is not, the WebView console is the next step (`SPIKE-CHECKLIST.md`).

### Correction, 2026-10-26 (evening): the socket was never the problem

Measured on the Redmi with the WebView debugger: the approval arrives on the
bridge socket while the app is still hidden behind Pera, and the WalletConnect,
Pera and use-wallet stores are all written within 0.1 s. The page simply
never redraws: `main.ts` had unsubscribed the wallet cards on `beforeunload`,
which the WebView fires for the `wc:` hand-off. See "wallet/src/main.ts —
wallet cards stop listening at the wallet hand-off" below. The `online` nudge
here did not matter for S3; it does no harm (one spare socket per resume, more
when earlier Connect attempts left connectors behind) and is left in place
for now.

## website/package.json (jest), website/static/js/fiat.js — the website's Jest run at 100 % and enforced (2026-10-26)

The user asked for every line of the website's JavaScript under Jest. Two
files were short of 100 %:

- **`static/js/app.js`** (0 %) is not source: it is the Vite build of
  `wallet/src/app/` (`vite.app.config.ts`), tested there at 100 % with its
  own threshold, exactly like `bundle.js`, which this config already left out.
  Measuring the minified build here only produced a 0 % row, so it is
  excluded the same way.
- **`static/js/fiat.js`** had three arms no test could reach: a
  `typeof document === "undefined"` guard (a browser always has one),
  `publishedRate`'s `element ?` check (both callers only reach it with an
  element), and the `typeof module` export guard with its `this` fallback,
  whose false arms cannot run under Jest. It now publishes `window.Fiat` only,
  as `dynamic.js` does for the same reason; the three website tests that
  loaded it read `window.Fiat`. The widget suites stub `Fiat` themselves and
  were not affected.

`coverageThreshold` is now 100 % on all four counters, as in
`wallet/jest.config.cjs`, so frontend's `build.yml` (`npm run test:coverage`)
fails on a gap instead of reporting it. The one skipped test is
`site.helpers.test.js`'s cookie-consent block, for `initializeCookieConsent`,
which is commented out in `site.js`; it switches itself on if that returns.

### `website/functional_tests/test_dustsweep_page.py`: `test_the_modal_closes_again` waits for the plan (2026-10-26)

It failed in GitHub's workflow and passed locally (the close click left the
dialog `open`). Believed cause, not proven: the `<dialog>` is centred
vertically, and when `/widgets/dustsweep/plan` answers (a 502 in CI, where no
engine runs) the error notice appears and the dialog grows, so the close
button moves up. On the slower runner that answer can land between Selenium
computing the click point and dispatching the click, and the click misses the
button. The test now waits until the CTA leaves "Reading your holdings…"
before clicking, as the signature tests already do.

### `wallet/src/app/returnPage.ts`: back to the page after the browser sheet (2026-10-26)

Reported on the Redmi 9 (Internal app sharing build): tap a link to another
site on an address page (a listed NFT), close the browser sheet with its X or
with Back, and the app shows the site's root instead of the address page.
Nothing on the site sends a reader to `/` (`address.js`'s refresh reloads the
same page). Capacitor does not keep the WebView's page: when Android destroys
the activity (or the process, or the WebView's renderer) while the Custom Tab
is in front, the app starts again at `server.url`. A low-memory phone with
Chrome in front makes that likely. This is believed, not proven: no logcat yet.

The fix is on the web side, so it ships with a deploy and no new app build.
`links.ts` stores `{url, at}` under localStorage `asastats.return` just before
`Browser.open`. A normal return (App `resume`, Browser `browserFinished`)
deletes it. On load, `installReturn` (first in `start()`) reads and deletes
it, and when this load is the root with no query and the record is under 30
minutes old and same-site, it does `location.replace` to the stored page.
The 30 minutes keep a later cold start from the icon on the root. Rejected:
saving the URL natively in `MainActivity.onSaveInstanceState`. It would cover
every way out of the app, but it needs a new build and nothing here can run
it, and it does not help when the renderer crashes. Revisit if the same thing
shows up after wallet hand-offs.

## wallet/src/main.ts — wallet cards stop listening at the wallet hand-off (S3, 2026-10-26)

The cause of spike S3 in the app (Pera and Defly connect, approve, and the
site's Sign in never appears until the app is restarted).

`App.init` unsubscribed every `WalletComponent` on `beforeunload`. Connect
opens the wallet with a `wc:` URL; the WebView fires `beforeunload` at the
start of that navigation, hands the URL to Android and keeps the page. From
then on the cards no longer heard the use-wallet store. The approval did
arrive (on the bridge socket, while the page was hidden), and use-wallet
stored the connected account, but nothing redrew the card, so it kept showing
Connect. A reload or restart rendered the stored session, which is why "kill
the app and reopen it" showed Sign in.

Evidence (Redmi 9, Android 11, debug build, 2026-10-26): the store's atom had
7 subscribers after a load (the manager's 3, one per bound card) and 3 after
the hand-off; a no-op `setState` on the live page then saved state and
changed nothing on the card. The same drop follows any external-scheme
navigation (`market://`). Why Chrome on the same phone finishes was not
established.

The teardown now runs on `pagehide` and only when `!event.persisted`: a real
unload, never a hand-off, and a page kept in the back/forward cache keeps its
listeners. Checked on the phone before deploying, by serving the new
`bundle.js` through the debugger: 7 subscribers before and after the
hand-off, and a real Pera Connect showed Sign in and signed in.

A second, separate failure seen once in four tries: MIUI killed the app's
process 12 s after Pera came to the front (`has died: prev LAST`), which loses
the pending Connect entirely. Not addressed; WalletConnect v1 keeps no
pending session to resume.


### `wallet/src/app/walletHandoff.ts`: saying so when the app died behind the wallet (2026-10-27)

The "one in four" above became three in three on the Play build on
2026-10-27. Evidence (adb, `capacitor/SPIKE-RESULTS.md`): about 2 s after Pera
or Defly starts, `MiuiMemoryService` kills the WebView renderer (adj 700,
"service"), and WebView then takes the app down because nothing handles
`onRenderProcessGone`. Locking the app in Recents did not stop it. The
pending WalletConnect request lives only in the renderer's memory, so the
step is lost whatever the shell does. This module is the cheap fallback the
user chose first. Keeping the step across a restart needs a design, and it
would have to cover the signature trip as well as the connect.

How it works: a capture-phase click on `#connect-button-<id>` or
`#auth-button-<id>` (walletComponent.ts ids) writes `{id, name, url, at}` to
localStorage; App `resume` (same process) drops it. On load, `handoffTarget`
reads it once. sessionStorage tells a restart from a page change: it is
empty in a new WebView process and kept across navigations in the same one.
Both facts were checked on the Redmi with the debug build (am kill while in
the background, then relaunch: localStorage kept, sessionStorage null; a
`location.assign` kept it). A restart within 10 minutes goes back to the
page the wallet was opened from and shows an info `data-notice` in that
wallet's card, or at the top of `<main>` when the card is hidden (the login
modal). It runs before `installReturn` and clears the browser sheet's
remembered page, so the wallet's page wins. The card names were read on the
live login page: Pera, Defly, Lute, Kibisis, Exodus.

Not checked end to end: the live site's `app.js` is the old one, and a
debugger cannot attach to a restarted process before its page loads. After
the deploy: Connect in Pera, kill the app from adb while Pera is in front,
relaunch, and the notice should show on the login page.

### `wallet/src/walletResume.ts`: finishing a wallet step after the app was closed (2026-10-27)

Built to `capacitor/WALLET-RESUME-DESIGN.md` and the audit
`WALLET-RESUME-SECURITY.md` (planning repo; rules R1-R9 are cited in the
code). Pera's bridges keep a message for a subscriber who comes later, even
after the first subscriber died without a close frame (checked 4/4 that day),
which is what makes this possible.

- **Saving.** `walletComponent.connect()` and `auth()` wrap the wallet call in
  `watchStep`: in the app only, for Pera and Defly only, the step is written
  to `asastats.walletResume` on `beforeunload` (fired for the `wc:` hand-off)
  and when the page is hidden, from the connector's public `session` getter.
  The flow ending in this page (success or error) removes it. One step at a
  time.
- **Resuming.** `App.init` calls `resumeStep` before `createWalletManager`.
  A step for this exact URL, at most 5 minutes old (the login nonce's TTL),
  naming an allowed bridge (`wallet-connect-[a-z].perawallet.app`), is taken
  out of storage first. A socket subscribes to the step's `clientId` for up
  to 20 s. A message is used only if its HMAC verifies under the step's key
  (WebCrypto, before decrypting), and only if it is the approval of this
  handshake or a single signed 0-ALGO self-payment from the step's address
  with exactly the step's note, no close-out, no rekey.
- **Connect** is stored where the libraries read it back: `walletconnect`
  (the session), `PeraWallet.Wallet` / `DeflyWallet.Wallet`, and use-wallet's
  `@txnlab/use-wallet:v5`. use-wallet's normal `resumeSessions()` then
  reconnects. `walletResume.contract.test.ts` proves it against the real
  libraries. Note that `@txnlab/use-wallet-pera` loads its own nested
  `@perawallet/connect` 1.6.0 (with `@perawallet/walletconnect` 1.0.0), not
  the top-level 1.6.1; the test loads that copy. Jest now transforms
  `@perawallet/walletconnect` and `@noble` for it, and the test stubs lottie
  (no canvas in jsdom).
- **Sign** is never stored: the collected proof goes to a "Finish signing
  in?" notice in the card, and posts to `<apiBase>/verify/` only on that tap.
- Versions of use-wallet (core, Pera, Defly), `@perawallet/connect` and
  `@blockshake/defly-connect` are now exact in `package.json`, so an upgrade
  is a deliberate change that reruns the contract test.
- Logout (a form posting to `/accounts/logout/`) drops a pending step.

R2 for the signature matches by content rather than by JSON-RPC id: the id is
made inside each library at send time and is not exposed, while the content
check (sender, note, shape) is what the server verifies anyway, so it is the
stricter test.

Not yet checked on the phone at the time of writing: the Redmi was off adb.

### `website/walletauth/verifiers.py` `_shape_ok`: no close-out, rekey or group in a proof (2026-10-27)

Finding E3 of the wallet-resume security audit
(`capacitor/WALLET-RESUME-SECURITY.md`). The sign-in/authorize proof is a
real, submittable mainnet transaction. The shape check required a 0-amount
self-payment but would have accepted one carrying `close_remainder_to` or
`rekey_to`, which, if anyone submitted it, would close or rekey the account.
Our own pages never set them; the check now refuses them, and a grouped
transaction too. A lease stays allowed (harmless, and a wallet may add one).
Tests: `test_algorand_verifier_close_or_rekey_returns_none`,
`test_algorand_verifier_grouped_proof_returns_none`. The 23 EVM tests fail
in this Pi's Python only for want of `eth_account`, before and after.

### `website/walletauth/login_views.py`, `models.py` (`WalletLoginNonce.binding`), `wallet/src/walletComponent.ts`: login nonce bound to the page (2026-10-27)

Finding E2 of the wallet-resume audit (`capacitor/WALLET-RESUME-SECURITY.md`).
A login nonce was bound to the address but not to whoever asked for it, so a
signed proof seen by anyone within its 5 minutes logged in as that account
from anywhere (the proof is also a submittable transaction, so it could even
become public on-chain).

Now `auth()` makes a fresh 32-byte secret per attempt and sends it with the
nonce request; the server stores only its SHA-256 (`binding`, migration
0002). The verify refuses a bound nonce unless the same secret comes back,
with the "Invalid or used nonce" answer and without consuming the nonce. The
resume record carries the secret, so a sign-in finished after a restart still
works.

Rejected: binding to the Django session cookie. Android's WebView writes
cookies to disk on a timer, and the app is killed within seconds of the
wallet opening, so a session cookie set by the nonce request can be lost and
the resumed verify would then fail. localStorage, which the resume already
relies on, did survive that kill on the Redmi.

Kept optional per nonce so a page still running the previous `bundle.js`
during a deploy can sign in; such a nonce has an empty `binding`. EVM sign-in
(`evmWalletComponent.ts`) does not send one yet.

### `deploy/roles/nginx/templates/ssl.conf` CSP, `static/js/preferences.js`, `static/js/appauth-start.js`, `api/urls.py`: no `'unsafe-inline'` in `script-src` (2026-10-27)

Finding E1 of the wallet-resume audit (`capacitor/WALLET-RESUME-SECURITY.md`):
with `'unsafe-inline'`, any HTML injection runs as script, and script on
this origin can read the stored WalletConnect sessions and drive the
reader's wallet. Inventory: no inline event handlers were left (an earlier
`csp-safe-handlers.js` removed them); every other inline `<script>` is a
JSON-LD or JSON data block, which the CSP does not apply to. Three ran code:

- `base.html`'s head script stamping theme, typeface and folds before paint
  is now `js/preferences.js`, loaded synchronously in the same place, so
  there is still no flash (functional `test_appearance.py` passes).
- `appauth/start.html`'s auto-submit is now `js/appauth-start.js`.
- drf-spectacular's Swagger page inlined its config; `SpectacularSwaggerSplitView`
  serves it at `?script` instead (Redoc has no inline script without
  `REDOC_UI_SETTINGS`).

`core/tests/test_csp_inline_scripts.py` fails on any template (site and
widgets, test pages excluded) that gains an executable inline script or an
inline handler, and checks the Swagger page. htmx and jQuery re-run
`<script>` tags in HTML they insert; those come from the same templates, so
the scan covers them. `style-src` keeps `'unsafe-inline'` (the app's
safe-area `<style>`, see above). Not checked against the live site before
the deploy: open a few pages, the swap, the wallet sign-in and the API docs
with the console open and look for CSP reports.

### `wallet/src/walletResume.ts` on the Redmi: connect resumed (2026-10-27)

First run on the phone (debug app, bundle served through the debugger, the
WebView then kept it in its cache across the restart): Connect in Pera, the
step was saved at the hand-off (kind, wallet, page, `wallet-connect-h`
bridge, clientId, handshake), the app was stopped while Pera was in front
(`am kill` and `am crash` refused a "previous" app; `am force-stop` did it),
the user approved in Pera and reopened. The page collected the approval from
the bridge: `walletconnect` connected with the reader's account, use-wallet's
active wallet Pera, and the card showed Disconnect and Sign in.

One bug: the notice kept "Checking Pera's answer…", because `explain()` ran
after `await resumeSessions()`, which had not returned on that page more
than a minute later. Which wallet's resume holds it was not established
(Pera's webview check times out after 2 s; Lute and Defly return at once
without a session). The notice now comes before `resumeSessions()`. If that
call really never returns in the app, the `pagehide` teardown registered
after it is never installed either; worth a look.

### `wallet/src/walletResume.ts` `acceptSignature`: Defly answers with byte lists (2026-10-27)

The sign half failed on the Redmi for Pera and for Defly ("did not answer in
time"), while connect resumed for both. Listening on the relay beside the
running page caught Defly's answer: `result` is `[[int, int, …]]`, the signed
transaction as a list of byte values, not base64 text. The check took only
strings, so it treated the real signature as "not yet" until the 20 s ran
out. Pera Connect's own code accepts both forms (`"string"==typeof n[0] ?
base64 : Uint8Array.from`), so Pera most likely answers the same way. Both are
taken now; the bytes are turned into base64 for the verify call. The real
Defly answer passed the fixed check offline (and failed it with a changed
note), then was deleted.

Side observations from the same session: the relay closes an idle socket
after a minute or two (the 20 s wait is well inside that); and with two
subscribers on one topic the running page did not finish its own sign-in
while the listener held the answer, so the relay seems to hand a message to
one subscriber only.

### `wallet/src/walletResume.ts` on the Redmi: sign-in resumed with Defly (2026-10-27)

After the byte-list fix, with the fixed bundle attached to the restarted
process by the debugger: Defly Sign in, the app killed two seconds after
Defly came to the front, the reader approved, reopened, and the card asked
"Defly signed before your phone closed ASA Stats. Finish signing in?". On
Finish, the live server verified the proof and answered 401 "No account is
linked to this wallet" for that address: the signature, note and nonce all
passed, and only the account lookup failed (an address/account setting, not
the resume). Connect resumed earlier for Pera and Defly.

Test-rig lesson: the WebView keeps a served bundle in its memory cache only;
after a restart it loads the disk copy, which kept an older swapped build.
Two earlier "did not answer in time" rounds ran that older (pre-fix) code.
Attaching the swap to the new process before the login page loads avoids it.
Also: `am kill` and `am crash` do not stop a "previous" app; `am force-stop`
does.

### `wallet/src/walletResume.ts`: Pera's sign-in does not resume (2026-10-27)

With the fixed bundle attached to the restarted process, Pera's sign step
still ended "did not answer in time". Listening on the session's `clientId`
beside a running page, Pera's answer arrives at once as `["<base64>"]`, a
format the check always took. In four rounds where the app was closed
before the reader approved (one with a listener subscribed about a second
after the kill, reconnecting when the relay dropped it), nothing ever
arrived. Defly's answer does arrive after the kill, and connect resumes for
both. Best explanation, not proven: Pera's wallet or its relay notices the
requesting page went offline and does not deliver the signature. The sign
half stays for Pera (it costs nothing and falls back to the notice); for
Pera the reader taps Sign in again after a restart, with the card already
connected.

### `deploy/roles/nginx/templates/ssl.conf` CSP after the deploy, on the Redmi (2026-10-27)

E1 checked on the live site in the debug app (CDP: console plus a
`securitypolicyviolation` listener): home, an address page, `swap-entry`,
`accounts/login/` with the wallet cards, Swagger (29 operations rendered)
and Redoc. The only report: Redoc's `https://cdn.redoc.ly/redoc/logo-mini.svg`
blocked by `img-src`. A CSP source without a trailing slash matches that
exact path only; the entry was `https://cdn.redoc.ly/redoc` since the June
playbook, not from E1. Now `https://cdn.redoc.ly/redoc/` (needs the nginx
role again).

### `wallet/src/walletResume.ts` on the Play build (2026-10-27)

Deployed bundle, Play app on the Redmi, no debugger: Connect in Pera
(14:18:34), app force-stopped 3 s later while Pera was in front (stands in
for MIUI's kill, which did not happen on its own after Recents was cleared),
approved in Pera, app reopened from home as a new process (14:19:12): the
connect resumed. Same result as the debug app with the swapped bundle.

### `wallet/src/walletComponent.ts`: a new step clears the card's notices (2026-10-27)

User report from the Play build: after a resumed Pera connect, "Pera is
connected. Tap Sign in to finish." stayed in the card after Disconnect.
`say()` and `showHandoffNotice()` add a `[data-notice]` to the card and
nothing removed it. Now any tap on the card's Connect, Disconnect, Set active
or Sign in button removes the card's notices before the step runs, which also
covers the hand-off notice, "did not answer in time" and the "Finish signing
in?" offer. Notices the step itself raises afterwards (errors through
`notify.ts`) are added after the clear.

### `wallet/src/walletResume.ts` on the Play build: Defly sign-in (2026-10-27)

Same rig as the Pera connect above: Sign in in Defly (14:22:08), app
force-stopped 3 s later, approved, reopened from home: the app asked
"Finish signing in?".

### `wallet/src/evmWalletComponent.ts`, `wallet/src/binding.ts`: EVM sign-in bound to the page too (2026-10-27)

Correction to the E2 entry above ("EVM sign-in does not send one yet"): it
does now. `newBinding()` moved to `binding.ts` so both cards share it;
`evmWalletComponent.ts` must not import `walletAdapters.ts`, which loads
every Algorand wallet library. The EVM card sends the secret with the nonce
and the verify, a new one per attempt. The server side was already
chain-agnostic; `test_login_verify_evm_bound_nonce_needs_its_secret` runs it
with a real EIP-191 signature. The link API (`/wallet/link/`) receives the
field too and ignores it: linking already needs a signed-in session.

`TestPerformLogin::test_perform_login_falls_back_to_login_redirect_url`
fails locally ("'allauth' is not a package": it stubs `allauth` in
`sys.modules` and something then imports `allauth.urls`), also when run
alone; not from this change.

### `website/static/auth_privacy.html`: the website's privacy policy rewritten (B5, 2026-10-27)

Flagged in the F12 entry above; the user chose to rewrite it. It said the
site logs nothing, collects only an email, and named a DEACTIVATE button at
`/profile/deactivate/`. It now follows `asm-privacy.html` (same facts, same
retention and deletion wording) with what only the website has: EVM wallet
sign-in, browser push subscriptions (`alerts.PushSubscription`, delivered by
the browser's push service), the cookies (`csrftoken` always, `sessionid`
when signed in, 28 days; messages use the session, there is no language
cookie) and local storage (theme, typeface, folds, wallet sessions), and the
swap widgets' browser calls to Folks Router, Haystack, LiquiHog and Nodely
(the CSP's `connect-src`). It links the app policy at `/asm-privacy/`.

Plain HTML with no template tags: it is served raw at `/static/` and through
`html_file` at `/auth_privacy.html`. `functional_tests/test_configuration.py`
asserts its `<h1>Privacy policy</h1>`. A new swap source or third-party call
from the browser is a change to this page too.

### `wallet/src/entry.ts`, `wallet/src/app/entry.ts`, `vite.config.ts`, `vite.app.config.ts`: the wallet bundle ran twice in production (2026-10-27)

Found while trying EVM sign-in (WalletConnect → Trust Wallet) in the app on
the Redmi; the user saw the same failure on the website. One tap created two
WalletConnect pairings (two `display_uri`, "Core ... Init() was called 2
times"), the wallet approved one, and the page answered "No matching key.
proposal" / "Pending session not found": nothing signed in.

Cause: lazy chunks imported shared code from the entry as `../js/bundle.js`,
but production serves the entry through `ManifestStaticFilesStorage` as
`bundle.<hash>.js`. Two URLs are two modules, so the first lazy chunk (the EVM
connectors load on every page with the EVM section) ran `main.ts` a second
time: a second `App`, second Algorand wallet cards, a second `initEvm` and a
second click handler on `#evm-wallet-connect`. Development serves one
unhashed file, so it never showed locally. `app.js` had the same shape (its
`app-web-*` chunks import `../js/app.js`).

Fix: each entry is now a loader that only `import()`s `main.ts`, so the app
code lives in a Vite-hashed chunk (`dist/main-*.js`, `dist/app-main-*.js`)
that everything imports by the same URL. Vite 8 still puts its preload
helper in the entry and chunks import it from `../js/bundle.js`; that reruns
only the loader, whose `import()` of the same chunk URL the browser runs
once. `modulePreload: false` does not move the helper (tried). Rejected:
Django's `support_js_module_import_aggregation` (rewrites every chunk's
imports at collectstatic; experimental) and a WalletConnect upgrade to 2.26.0
(tried on the phone, same failure; the duplicate pairing was ours).

Worth re-checking with this fixed: open item 2, use-wallet's
`resumeSessions()` never returning on the resumed login page in the app,
since two `App` instances shared one use-wallet store there too.

`dist/` now holds exactly the 93 chunks the build emits (checked by
following imports from both entries); 55 stale ones removed.

### `deploy/roles/nginx/templates/ssl.conf`: `img-src` allows `blob:` (2026-10-27)

The WalletConnect window (AppKit) draws wallet icons from `blob:` URLs; the
CSP blocked them, so the list showed no icons. A `blob:` URL holds only data
the page itself created.

### `wallet/src/main.ts`: `App.init` no longer waits for `DOMContentLoaded` (2026-10-27)

Correction to the loader entry above: it broke the Algorand wallet cards in
production (user: Connect under Pera opened nothing, no console error). The
constructor only listened for `DOMContentLoaded`, and `entry.ts` now imports
`main.ts` after that event has usually fired, so `init` never ran and the
cards had no click handlers. The EVM, manage and swap bootstraps already
checked `document.readyState`; `App` is now started the same way. Nothing
else in the bundle waits for a page event, and `alerts.js` reads
`window.ASAStatsApp` only when its dialog opens, so `app.js` arriving a
moment later is harmless. Missed because the unit tests call `init()`
directly and nothing ran the built bundle in a browser before the deploy.

### `wallet/vite.config.ts`, `wallet/vite.app.config.ts`: Vite's preload helper in its own chunk (2026-10-27)

Correction to the loader entry above ("reruns only the loader, ... harmless"):
wrong. After the deploy the app still made two WalletConnect pairings. Its
WebView had an old `/static/js/bundle.js` (the full pre-loader bundle) in its
disk cache: nginx serves unhashed static names with `expires 10d`, and chunks
had been importing that URL for the helper all along. So any browser that
ever loaded a lazy chunk could run a stale full bundle beside the current
one, until its cache expired. The headless check passed only because it ran
on a fresh profile.

Now `manualChunks` puts the preload helper in `dist/preload-helper-*.js`
(`app-preload-helper-*.js` for app.js), so no emitted chunk imports
`js/bundle.js` or `js/app.js`, and nothing requests those mutable URLs again;
stale copies are simply never used. Checked: none of the 95 emitted chunks
names an entry; headless Chromium requested only hashed URLs; on the Redmi
(local build served in, stale cache still present) WalletConnect → Trust
Wallet signed the user in, `/home/`, with one Core init and no "No matching
key". Rejected: renaming the entries (touches base.html, test pages and
tests) and `Cache-Control: no-cache` on the two unhashed names (does not
reach caches already out there).

### `wallet/src/main.ts`: `resumeSessions()` returns on the resumed page; the notice names the card's button (2026-10-27)

Open item 2 from the resume entries above ("`resumeSessions()` ... had not
returned on that page"): with `230fb8b` deployed it returns. On the Redmi,
debug app, Profile → Link address: Connect in Pera, the app force-stopped 3 s
after Pera received the request, approved, reopened: the connect resumed,
and `window` carried the `pagehide` listener from `dist/main-*.js` that
`init()` adds only after `await resumeSessions()` (read with
`DOMDebugger.getEventListeners`). Same on a normal load. Most likely cause of
the earlier hang: the bundle running twice (two `App`s, two use-wallet
managers on one store); not proven, since the old build is gone.

Same run: the resumed notice said "Tap Sign in to finish" on the link page,
whose button is "Authorize address". It now reads the card's own
`#auth-button-<wallet>` label (fallback "Sign in").

Since Trust Wallet was installed, a Pera/Defly `wc:` hand-off shows Android's
app chooser (Trust also claims `wc:`); picking Pera works as before.

### `website/templates/404.html`: app mode and `app.js` (2026-10-27)

Beta checklist over adb (Redmi, debug app): on the "not found" page Android
Back did nothing, twice. The standalone error pages do not extend
`base.html`, so in the app 404 had no `in-app` class and no `app.js`, and
`app.js` is what answers the Back button. 404 now adds both under
`APP_CLIENT`, as `base.html` does (Django's 404 handler renders with the
request, so the context processor runs). The "link nothing" rule of the
error pages is about stylesheets on a broken site (500); a 404 happens on a
working one. 500 renders without a request context and stays as it was.

### `website/core/appclient.py` `supported_wallets`, wallet card sources: the app no longer offers Lute, Kibisis, Exodus (2026-10-27)

Beta checklist over adb: the app's login page showed Lute, Kibisis and
Exodus beside Pera and Defly. `wallet_supported()` and
`APP_UNSUPPORTED_WALLETS` existed since F1 but nothing called them: the F7
filter was waiting on the spike and never got wired. All four sources of the
cards now go through `supported_wallets(request)`: the `supported_wallets`
template tag (login page and login modal), the authorize view, the
link-address view and `WalletsAPIView` (what the bundle fetches). In a
browser nothing changes.

Exodus joins the default (`kibisis,lute,exodus`): like Lute and Kibisis it is
a browser extension, and the bundle has no Exodus adapter at all
(`ADAPTER_FACTORIES` lists pera, defly, lute, kibisis), so its card could
not work in the app. A deployment that sets `APP_UNSUPPORTED_WALLETS` in its
env keeps its own value.

Correction to the `404.html` entry above (same day, after the deploy): the
"Back did nothing" finding was most likely an artifact of the test. Every
navigation was made through the WebView debugger, without a user gesture,
and Chromium marks such history entries skippable, so `canGoBack()` was
false (the Android functional test's "a tap, not location.assign()" note).
Reached by a real tap, Back on the 404 page goes back, now through `app.js`;
before, Capacitor's own fallback (`goBack()` when no JS listener) would have
done the same. The change stays: the 404 page now behaves like every other
page in the app (app mode, minimize on the first page, link handling).

### `website/tailwind-toolchain.sh` `strip_theme_controller`, `build-tailwind.sh`: no daisyUI theme `:has()` selectors (2026-10-27)

App beta: the 3,618-asset address (`MVEKYHFLJ…DOW6GI`) took over 20 s to draw
its charts on the Redmi 9. Measured over the WebView debugger: the HTML
(645 KB, ~88k elements) arrives in under 1 s and parsing takes ~1.2 s, but 61
style recalcs took ~33 s, ~900 ms each even when one element changed (a
canvas class toggle). Deleting rules in the live page: without the 57
`:root:has(input.theme-controller[value=X]:checked)` selectors a pass costs
~107 ms; without every `:has()` 0 ms. Chromium re-evaluates a `:root:has()`
by walking the document, and these rules sit on `:root`.

Both daisyUI plugins (5.7.50) build that selector from a fixed string
(`${root}:has(input.${prefix}theme-controller[value=…]:checked),[data-theme=…]`);
`input.css` can change only `root` and `prefix`, not drop the `:has()`. The
picker's radios carry `theme-controller`, but `theme.js` sets `data-theme` on
`<html>` on change, so `[data-theme=X]` already does the work. The build now
strips the `:has()` half after minifying; the stylesheet test does the same
to its fresh build, so the byte comparison still holds, and a second test
checks the committed file has none. `--watch` builds keep them (dev only).

Whole page on the Redmi with the stripped live CSS served in over CDP
`Fetch`: charts drawn 24.6 s → 11.0 s, all main-thread work 37.9 s → 11.7 s.
Left: daisyUI's modal `:root:has(.modal…)` rules (~45–60 ms per pass), a
3.6 s DOM-ready task (Chart.js and `address.js` reading layout), and 1,348
asset bodies rendered before anyone opens them.

Follow-up to the `strip_theme_controller` entry above (2026-10-28, after the
deploy): the address measured again on the Redmi in the debug app, cache off,
deployed `style.tw.80a0fe591f92.css` (no `theme-controller` selectors). Two
runs: charts drawn at 10.4 s and 9.2 s after navigation, load at 12.3 s and
11.0 s, main-thread work 12.2 s and 12.8 s. Style recalcs were 54–56 passes
taking 3.8–4.0 s, ~70 ms each (was 61 passes, ~33 s). That matches the 11.0 s
/ 11.7 s predicted from the CDP `Fetch` swap. The other causes listed above are
still open.

### `website/static/js/address.js` number formatters (`CUR_FORMAT`, `DEC6_FORMAT`, `VAL6_FORMAT`; 2026-10-28)

Slow charts, after the theme-selector strip: a Redmi trace of the 3,618-asset
address showed a 4.0 s DOMContentLoaded task, 3.2 s of it jQuery ready
handlers. A CPU profile in headless Chromium (this computer, mobile-sized
window, live page) put most of it in `setCurrency`, which runs twice at load
(from `mainAddress`, and again from the htmx after-swap handler through
`restoreDisplayChoices`), and in `cur()` self time: `toLocaleString("en-US",
options)` builds an `Intl.NumberFormat` on every call, once per figure. The
spec defines `Number.prototype.toLocaleString` as exactly that formatter's
`format`, so one formatter per option set gives the same strings. Measured
with the local file served in over CDP `Fetch` (two runs each): `cur()`
775-1,330 ms → 53-68 ms, `setCurrency` (both runs) 1.5-2.5 s → 0.56-0.77 s.

Not changed: the second `setCurrency` run. The guard that skipped it for
readers on ALGO (the `restoreDisplayChoices` entry above) was removed in
`a24ca08` with its test changed to expect the swap to re-apply ALGO
formatting, so it reads as deliberate. Scoping it to the swapped fragment
would halve the rest; that is a behaviour question for the user.

### `website/static/js/address.js` scoped currency pass (`noteSwapped`, `takeSwappedRoots`, `within`; 2026-10-28)

User's call (2026-10-28): after an htmx swap, re-apply the currency only to
what the swap brought in. Before, every `htmx:after:swap` ran `setCurrency`
over the whole page, and twice per swap, since both `address.js`
(`wireFetchedItems`) and `liverefresh.js` call `restoreDisplayChoices()`. On
the 3,618-asset address that meant a second full pass at load for the
toolbar's swap-entry fragment, which holds no figures at all.

How: a capture-phase `htmx:before:swap` listener on `document` notes each
task's target (htmx 4 puts them in `detail.tasks`, as `liverefresh.js`
`rememberExpanded` relies on). It is registered when the script runs, not on
`window.onload`, because the load-time swap can land before onload.
`restoreDisplayChoices` takes the noted targets once: an innerHTML target is
still in the document; an outerHTML or out-of-band one is found again by id.
`setCurrency(code, roots)` then sets only the `.pricetip` / `span.val` /
`span.val6` inside those roots (themselves included) and skips the chart
titles when there are none. The second caller of the same swap finds nothing
left and returns. The price data is still read from the page's first
`.pricetip`, and the switch state is still set globally.

Falls back to the whole page, as before, when no swap has been noted yet (a
direct call, or the jsdom tests that dispatch after:swap alone), or when a
replaced target has no id to find it by. Headless Chromium, live page with
the local file: `restoreDisplayChoices` no longer shows in the profile, and
`setCurrency` runs once at load.

Correction to the `restoreDisplayChoices` entry above: since `a24ca08` it has
run for readers on ALGO as well (the swapped figures need their fiat
tooltips); "only when the reader is away from the defaults" no longer holds.
What keeps it cheap now is the scope.

### `website/tailwind-toolchain.sh` `strip_modal_scroll_lock`, `build-tailwind.sh` (2026-10-28)

The rest of the `:root:has()` cost after `strip_theme_controller`: daisyUI's
modal component ships five rules that turn on its page scroll lock
(`:root:has(.modal.modal-open | .modal[open] | .modal:popover-open |
.modal:target | .modal-toggle:checked+.modal){--page-scroll-lock: }`),
measured at ~45-60 ms per style pass on the Redmi. No template, script,
widget or the wallet bundle puts daisyUI's `modal` class on anything: every
dialog here is a native `<dialog>` opened with `showModal()` under its own
class (`alerts-modal`, `swap-modal`, `dustsweep-modal`, `#modalLogin`,
`#id_modalconfirm`). So the five never matched and the lock never ran; the
build now drops them, after minifying, and the stylesheet test does the same
to its fresh build. A second test checks the committed file has none.

The user's request (2026-10-28) was to strip them and add a small script to
keep the scroll lock working. There was no lock to keep, so no script was
added: one that locks the page behind a native dialog would be new
behaviour. The rest of daisyUI's scroll-lock variables stay and resolve as
"unlocked".

Needs the user's rebuild of `style.tw.css` (pinned toolchain); until then
`test_the_committed_stylesheet_is_not_behind_the_templates` and the new test
fail ("same classes, changed rule").

### `wallet/src/app/appLock.ts`, `templates/base.html` "App lock" footer entry (2026-10-28)

The page half of the O2 app lock (mobile `plugins/applock`, mobile logbook;
design `capacitor/O2-BIOMETRIC-LOCK-DESIGN.md`). The user chose a native
settings screen, so pages reach one call, `AppLock.openSettings()`; the
switch and the prompt confirming each change are native. The entry sits in
the footer's Product list where the store links are for the website, because
the lock is for readers who are not signed in too, and the Profile pages need
a login. It renders `hidden` in app mode and `installAppLock` unhides it only
when `Capacitor.isPluginAvailable("AppLock")`, so app builds from before the
plugin show nothing that would fail. Built with `npm run build`: only
`js/app.js` and its `app-main` chunk changed (old chunk removed, nothing else
imported it).

### `wallet/src/walletResumeEvm.ts`, `evmWalletComponent.ts`, `evmBootstrap.ts`, `evmConnectors.ts`, `app/walletHandoff.ts`: EVM (WalletConnect v2) resume after a restart (2026-10-28)

Built from `capacitor/WALLET-RESUME-EVM-DESIGN.md` and `-SECURITY.md` (V1-V7)
in the planning repo, after the user's OK.

**Redmi check first (debug app, Trust Wallet, a scratch provider from the
console, app force-stopped 3 s after Trust came to the front):** Trust's
connect approval arrived ~2 s after the kill and a provider inited on the
reopened page found the session; a `personal_sign` request sent before the
kill was answered in Trust and, 15 s after the provider started on the
reopened page, its history record held the 65-byte signature. Both facts the
design rests on hold.

**Two library gaps found on the phone (2.23.9), both handled in
`walletResumeEvm.ts`:**
- The provider takes the sign client's *first* session once, at init
  (`client.session.getAll()[0]`). A connect the wallet approves while the
  restored page is starting lands in the client only, so `provider.session`
  stayed empty and the first real run said "did not answer in time" with the
  session sitting in IndexedDB. `adoptSession` makes the newest client session
  the provider's own (`signer.session` + `createProviders()`); the newest, not
  the first, because an older session may also be stored.
- A restored provider's eip155 rpc provider has no `methods` in its
  namespace, and `request()` then throws "Cannot read properties of undefined
  (reading 'includes')" for `personal_sign`. `fixNamespace` copies the
  session's namespace in.
The package is now pinned exactly (`2.23.9`) because both reach into
internals; the Jest tests pin the record shapes (V7).

**Real flow on the Redmi (local build served in over CDP `Fetch`):** WalletConnect
→ Trust, app killed behind Trust, reopened: the hand-off notice took it back
to `/accounts/login/`, "Trust Wallet connected before your phone closed ASA
Stats. Finish signing in?" → Finish → (Trust opened by hand) signed, app
killed again → "Trust Wallet signed before …" → Finish → signed in on
`/home/`; the step record and the `personal_sign` history record were gone.
Two fixes from that run: the resume's wallet buttons carry
`data-evm-handoff`, which `walletHandoff.ts` notes, so the restart after the
second hand-off returns to the page (it had landed on `/`); and the notice
says "Open Trust Wallet and sign the message", since nothing brings Trust to
the front for a request on a restored session. When the app stays alive,
Trust shows connect and then sign in one visit, as before.

**WalletConnect from the login dialog showed nothing** (found while
testing: after the restart the user tapped WalletConnect three times in the
dialog on `/`; three proposals, no picker). `showModal()` puts the dialog in
the top layer and AppKit's `w3m-modal` was open underneath it. The component
now closes the dialog while `connector.connect()` runs for WalletConnect and
reopens it when the connect ends (the same top-layer problem `authmodal.js`
solves for Pera/Defly's pickers).

Also: E4 from the audit — every sign-in (site and app) deletes WalletConnect's
stored `personal_sign` answers once used (`forgetSignatures`).

Functional test: the hand-off notice runs only with the native bridge
(`app/main.ts` `start()`), so a Chrome test with the app's user agent cannot
reach it; the restart test is in the mobile repo's local job
(`test_local.py`), which runs this repo from GitHub: it fails until this
commit is pushed.

### `website/templates/snippets/asas.html`, `nonval.html`, `dynamic/asset.html` asset icons `loading="lazy"` (2026-10-28)

Slow charts, rest. Headless Chromium (this computer, 393×851 mobile metrics,
cache off) on the 3,618-asset address `MVEKYHFLJ63U…`: 2,240 `img.asaicon`
in the page, all eager, and 1,819 of them answer 404 from the CDN
(`/icons/<id>t.png` for assets that have no icon), so `csp-safe-handlers.js`
swaps each one to `empty.png`: ~2,800 image requests at load and ~300 ms in
the error handler alone. The server cannot know which icons exist on the CDN,
so the fix is to stop asking for the ones nobody can see: about ten rows fit
on a phone screen.

Measured with the live page served in over CDP `Fetch`, with and without the
attribute (the same local `address.js` in both): DOMContentLoaded 10.1 s →
6.1 s, load 11.9 s → 6.1 s, requests 2,856 → 39, main-thread "(program)"
8.3 s → 4.8 s, ready handlers 1.5 s → 1.1 s.

Safe because `.asaicon` is a fixed 2rem box (`input.css`), so an icon that
lands late moves nothing; the functional test checks the box and the
property, and `AssetRowLayoutTest._render` already skips lazy images when it
waits for images to settle. A filtered-out or folded row's icon simply waits
until it is shown. Same attribute pair as the NFT collection thumbnails.
`historic/assets.html` (widgets repo) has the same pattern on a much smaller
list and is left alone.

### `website/static/js/address.js` `setText`: why setCurrency skips unchanged writes (2026-10-28)

The server renders every `span.val` / `span.val6` / `.pricetip` already in
ALGO, and the load-time `setCurrency("ALGO")` wrote the same strings back
into 4,553 + 842 spans on the heavy address, each `innerHTML` write a
mutation that invalidates style on an 88k-element page (style recalcs are what
cost most on the Redmi). `setText` writes `textContent` only when it differs;
the strings are plain text (formatter output and units), so `textContent` and
`innerHTML` give the same result. The `tooltip` class and `data-tip` are
guarded the same way, so a second switch to the same currency mutates
nothing (jest test with a `MutationObserver`).

Measured in headless Chromium (as above): the figure loop's own writes fell to
~8 ms; `setCurrency` 647 → 504–561 ms. What is left is first-load work the
server does not render (the `tooltip` class and `data-tip` on every figure,
the formatting) and `setTotalCharts` (~200 ms of Chart.js `update`). Chart.js
`getMaximumSize` (~350–440 ms) is the page's first forced layout, which a
first paint would pay anyway.

Still open, not measured on the Redmi yet: htmx's initial `process` walk
(~400 ms over the whole page) and the remaining `tooltip`/`data-tip` writes
(render them server-side for ALGO readers?).

### `website/templates/snippets/nonval.html` `min-w-0` on the not-evaluated cards (2026-10-28)

Found on the Redmi in the app (dynamic design, bundles `/newtest` and
`/My-private`): opening "N not evaluated" made the page scroll sideways
(`scrollWidth` 682 on a 392 px viewport). An asset whose URL is a long IPFS
link widened its card to 653 px in a 335 px grid column: a grid item's
`min-width` is `auto`, so it never shrinks below its content and the URL line's
`truncate` never gets a width to cut at. `min-w-0` on `.fitem` fixes it; checked
on the phone by adding the class over CDP (cards 335 px, URL ends in "…", no
sideways scroll). `.min-w-0` was already in the committed and live
`style.tw.css`, so no stylesheet rebuild.

### `website/templates/snippets/dynamic/nft.html` trait chips `max-w-full break-words` (2026-10-28)

Found on the Redmi in the app (dynamic design, an opened POAF collection): a
trait whose value is one long word (a 58-character creator address, an IPFS
file URL) made its chip wider than the card, and the card clipped it, so the
end of the value was unreadable. The chips are flex items; `max-w-full` caps
their automatic minimum width at the row, and `break-words` lets the
unbreakable value wrap there, while chips with spaces wrap as before. Done with
utilities already in the committed and live `style.tw.css` rather than in
`input.css`'s `.dynamic-page .trait` rule, which would need a stylesheet
rebuild. Checked on the phone by adding the classes over CDP.

Correction to the trait-chip entry above (2026-10-28, same evening): the
utilities broke `core/tests/test_dynamic_design_classes.py` (the dynamic
designs use only classes declared in `input.css` or listed there, and
`max-w-full` is also a design-one class). The fix now lives in `input.css`'s
`.dynamic-page .trait` rule (`max-width: 100%; overflow-wrap: anywhere`,
checked on the phone by injecting the rule over CDP), so it needs a
`style.tw.css` rebuild before it shows; the template is back as it was.

### `website/static/js/pins.js` `layout`, `website/static/js/toolbar.js` load cost on the heavy address (2026-10-28, measured only)

Redmi 9, debug app, signed in (dynamic design), the 3,618-asset address,
cache off, after the `eba0cd0` deploy. A fresh app process matters: a
`uiautomator dump` switches the WebView's accessibility tree on for the life of
the process, and with it `Blink.Accessibility.UpdateTime` added 3.1 s and the
main thread looked 12.7 s busy (25 s by `Performance.getMetrics`). Fresh: 7.7 s
busy over the load, of which script 2.5 s, HTML parsing 1.3 s, style 0.7 s;
one long task of 1.9 s at +4.2 s, the DOMContentLoaded handlers.

CPU profile of that task (inclusive): `toolbar.js` ~0.66 s (its whole-state
apply at load: row sort `appendChild` ~140 ms, `querySelectorAll` ~140 ms, the
TreeWalker search text ~190 ms, built although no search is typed; `ct()`
then resets that cache with `B = new WeakMap`), `pins.js` ~0.47 s (`layout`
re-appends every entry of every list in pinned order, `appendChild` ~250-310
ms, even when the order would not change), `htmx` ~0.5 s (vendor), jQuery
~0.23 s. Possible guard, not built (waiting for the user): `layout` and
`layoutPositions` return early when the entries already stand in the wanted
order. `toolbar.js` has the user's uncommitted edit, so it was not touched.

---

## core/views_appnative.py, core/apple.py (code exchange), core/models.py:AppleSignInToken.client_id, config/settings/base.py (Apple audiences, GOOGLE_IOS_CLIENT_ID) — native Sign in with Apple and Google in the app (O3, 2026-10-29)

Design and threats: `capacitor/O3-NATIVE-SIGNIN-DESIGN.md` and
`-SECURITY.md` (the user approved Google native on iOS too and native
linking on 2026-10-29). The app shows the platform's own sheet and posts the
ID token from the WebView, so the WebView's own session is signed in: no
ticket, no second session (unlike F4).

- **Checked against allauth 65.21.0's source** (a PyPI copy in the
  workspace's `vendor/`; the venv has 65.20.1 and the tests pass on it).
  Apple: `AppleProvider.get_auds()` splits `client_id` on commas and
  `AppleOAuth2Client.get_client_id()` uses the first for every API call, so
  the settings now list `"<Services ID>,com.asastats.app"`: the web flow is
  unchanged and native tokens (audience = bundle id) verify. Google:
  `verify_token` accepts only `app.client_id`, but iOS tokens may carry the
  iOS client id, so the view calls allauth's `jwtkit.verify_and_decode` with
  both audiences and both issuer spellings, then
  `provider.sociallogin_from_response` and `complete_social_login`, the same
  steps allauth's headless `ProviderTokenView` takes. `jwtkit` also puts each
  `jti` on a cache blacklist, so a Google token is single-use on its own.
- **Nonce**: issued by `native/nonce/` (app user agent, POST, CSRF), kept in
  the session as SHA-256 only, popped on the first sign-in attempt whatever
  its outcome, 5 minutes. Apple's sheet takes `SHA-256(nonce)` and puts that
  in the token; Google puts the nonce itself, so the view hashes Google's.
- **Apple refresh token** (revocation on account deletion, App Review
  5.1.1(v)): the sheet's authorization code is exchanged with
  `client_id = com.asastats.app`; a sign-in without a refresh token is
  refused rather than leaving an account Apple's revocation could not reach.
  `AppleSignInToken.client_id` keeps who the token was issued to (empty =
  the Services ID), and revocation signs its client secret for that client.
- **Linking** (`process=connect`) needs the session's user; allauth's connect
  rules decide (an account owned by another user is refused with allauth's
  message, test `..._connect_taken_account`).
- `native/nonce/` also returns the website's Google client id: Android's
  Credential Manager needs it as server client id, and this spares the app a
  build-time value. `GOOGLE_IOS_CLIENT_ID` stays empty until the user creates
  the iOS client (`capacitor/O3-USER-STEPS.md` A4).

**Addendum, same day: the page side (`wallet/src/app/signIn.ts`,
`templates/socialaccount/snippets/provider_list.html`).** `signIn` asks
`NativeSignIn.isAvailable` first; an app version without the plugin rejects,
which reads as "no sheet", so old shells keep F4 unchanged. A native sign-in
is a nonce `fetch`, the sheet, then a hidden form POST (not `fetch`), so
allauth's answer, a redirect or its signup form, becomes the next page as in
the web flow. The sheet's `unavailable` (Android: no Google account on the
phone) falls back to F4 for sign-in; F4 has no connect, so Connections says
to connect on the website instead. On Connections the Google button is served
`hidden` next to the website note, and `armConnect` shows it only where the
plugin says the sheet exists; the Apple link keeps working as a web flow
where there is no sheet (Android), and is intercepted only once armed
(`data-app-connect-ready`), because availability is async and a click cannot
be cancelled after an await.

## wallet/package.json: `@capacitor/core` 8.6.0, in step with mobile (2026-10-29)

Mobile moved to Capacitor 8.6.0 (mobile logbook). `@capacitor/core`'s `dist`
is byte-identical between 8.5.3 and 8.6.0, so `app.js` was not rebuilt.

## wallet/src/app/signIn.test.ts: "signs in instead of following the link" waits for `start` (2026-10-29)

It failed about one full run in two on the Pi, before and after the bump
alike (checked with 8.5.3 reinstalled): `signIn` awaits
`crypto.subtle.digest`, which Node runs on its thread pool, before
`WebAuth.start`, and one `setTimeout(0)` does not always cover that when 33
suites run in parallel. The test now polls for the call, up to 1 s.

## website/core/sessions.py `trace_logger`, core/middleware.py `AppSessionTraceMiddleware`, core/signals.py `trace_app_login` — why the app gets signed out (2026-10-29)

"Problem 5" (workspace `capacitor/BETA-ADB-RESULTS.md`): the debug app on the
Redmi was signed out twice (2026-10-27 about 17:30, 2026-10-28 between 18:55
and 20:13) with a `sessionid` cookie still in the WebView. The second time the
cookie was the one set at about 13:10, though the reader had signed in since.

Ruled out from the code: `SECRET_KEY` rotation (fixed in the env file), a
password change ending other sessions (nothing writes `user.password`; wallet
sign-in goes through allauth's `perform_login`), a missing auth backend (both
are listed), a prefetch of the logout URL (`ACCOUNT_LOGOUT_ON_GET`; nothing on
the site prefetches), `push.ts` (acts only on real clicks), the F4
`logout()` calls (they run in the system browser's cookie jar), and a cache
flush (`cached_db`, this file's 2026-10-03 entry).

Leading explanation, not proven: a sign-in cycles the session key and deletes
the old session. Android's WebView writes cookies to disk in batches, and the
app never called `CookieManager.flush()`. If the process died (MIUI kills it
behind wallets, `adb install -r`, a force-stop) before the batch, the app came
back with the older cookie, whose session was gone. Both incidents followed
such a death. Mobile now flushes in `MainActivity.onPause` (mobile logbook).

To settle it, three INFO lines on the `core.sessiontrace` logger (its own
logger at INFO in production; root stays at WARNING), app requests only, the
key as a 12-character SHA-256 prefix (`key_digest`), never the key:

- `App session <digest> signed in: user <pk>, <platform> <version>`, from
  `user_logged_in` (after `cycle_key`, so it is the key the app is sent);
- `App session <digest> not found: <platform> <version> <method> <path>`, a
  cookie that loads no session;
- `App session <digest> lost its user: …`, a session that had `_auth_user_id`
  when the request came in and an anonymous user when it left (auth hash,
  inactive user, backend, or a real `/accounts/logout/`).

Reading it: a "not found" digest equal to an *older* "signed in" line of the
same user means the WebView lost the newer cookie; equal to the *latest*
means the server lost the session. Remove the three once that is known.

### `website/static/js/pins.js` `appendAll`: no re-append when the order already stands (2026-10-29)

The guard proposed in the 2026-10-28 measurement above, approved by the user
on 2026-10-29. `layout` and `layoutPositions` appended every entry even when
nothing would move (~0.25-0.31 s of the 1.9 s load task on the heavy address,
Redmi 9). `appendAll` skips when the parent's last *element* children already
are the wanted entries in order: appending would then move only whitespace
text nodes, so the result is the same. Any non-entry element among or after
the entries fails the check and gets the full re-append, which puts it before
the entries exactly as before (tests "an element after the entries…"). Not
measured on the phone yet; it needs a deploy.

#### Addendum, same day: the mechanism reproduced on the Redmi

With the mobile flush build (APK 115107): a cookie set just before a
force-stop without a pause was lost 3 times of 3, and kept 3 of 3 when the
app went through `onPause` first (workspace `capacitor/BETA-ADB-RESULTS.md`).
That shows the WebView can come back with an older cookie; it does not show
the two incidents were this, so the trace stays until a sign-out is logged
or enough time passes without one.

#### Measured on the Redmi, same day (deployed; A/B with the old file swapped in)

Heavy address, dynamic design, fresh app process, cache off, two runs each:
`pins.js` CPU 528-541 ms -> 156-174 ms (`layout` 295 ms -> 7-9 ms), the
DOMContentLoaded task 2.08-2.10 s -> 1.66-1.76 s, main thread busy over the
load 6.1-6.3 s -> 5.5 s, DOMContentLoaded 6.3-6.4 s -> 5.8-5.9 s. Details in
the workspace's `capacitor/BETA-ADB-RESULTS.md`.

---

## website/config/settings/base.py (`twitter`), core/views_appauth.py:ALLAUTH_PROVIDERS, nginx ssl.conf — Sign in with X on OAuth 1.0a (2026-10-30)

Sign-up with X had never worked in production. There were two separate faults.

1. `Missing valid authorization header` at the token exchange. The deploy
   renders the server's `.env` from `website/.env.production`, and that file held
   a 26-character placeholder `TWITTER_SECRET`. Fixing the credentials got past
   this step.
2. `403 Forbidden` from `GET https://api.x.com/2/users/me`, which allauth's
   `twitter_oauth2` calls right after the token exchange. When this was
   reproduced by hand, the body was `reason: client-not-enrolled`,
   `required_enrollment: "Appropriate Level of API Access"`. The text claims the
   app is not in a Project, but it was (project 1872402928255836160, app
   29821832). The real cause is that the project is on X's Free plan, and since X
   moved to pay-per-use (February 2026) that plan has no v2 user lookup. The
   cheapest plan the portal offered was $200 a month, which was rejected.

With the same app's OAuth 1.0a Consumer Keys and the owner's access token,
`GET https://api.x.com/1.1/account/verify_credentials.json` returned 200 and the
profile on the Free plan. That is the only call allauth's `twitter` (OAuth 1.0a)
provider makes, so the site switched to it. The env keys were renamed to
`TWITTER_API_KEY` / `TWITTER_API_KEY_SECRET`, so OAuth 2.0 client values cannot
be pasted in by mistake. The portal needs OAuth 1.0a turned on under User
authentication settings, and the callback
`https://www.asastats.com/accounts/twitter/login/callback/`.

Released apps still send `twitter_oauth2`: the native WebAuth plugin has an
allow-list of provider ids (`mobile/plugins/webauth/*/WebAuthRequest.*`). So the
buttons keep `data-app-signin="twitter_oauth2"`, and `app_auth_start` maps it to
the `twitter` login URL through `ALLAUTH_PROVIDERS`. The map can go once no
supported app version sends the old id and the plugin's list says `twitter`.

`form-action` gains `https://api.x.com`, because the OAuth 1.0a login redirects
to `https://api.x.com/oauth/authenticate` after the POST to `/accounts/twitter/login/`.

If X ever opens v2 user lookup to the Free plan again, or the project is paid
for, switching back is a revert of this change. No `twitter_oauth2` social
accounts existed, because no sign-up ever completed.

## docs/address_page_dom.rst: "Folded rows" lost its "Magnitude, not value" paragraph (2026-10-30)

The paragraph described the magnitude rule (`ADDRESS_SECTION_THRESHOLD` with a
floor under it), which the same section's note records as replaced by a plain
count on 2026-08-28. A borrow is negative by rule, so a signed running total
sailed past the threshold and back and hid material rows on the way; an early
version of the control reported "the last -68.8% of value". The page now folds
by row count, so the paragraph described code that no longer exists. Removed
rather than left to contradict the note above it. The unrelated "Shares are of
magnitude" bullet under *SVG charts* is current and stays.

## website/templates/subscriptions.html — no prices in the app (2026-10-30)

Correction to the F10 entry (2026-10-24), which kept "the plans, features and
prices" on `/subscriptions/` in the app. At the user's request the app now gets
no prices either: with `PURCHASE_HIDDEN`, the four paid cards drop their whole
`card-actions` strip (in the app it held only the price, the SUBSCRIBE button
being hidden already), and the Free card drops "0 ASASTATS / Month" but keeps
START. Plans, descriptions and features stay. The sentence that payments are
made in ASASTATS (token ID) and processed via Subtopia stays: it names no
amount. Browsers are unchanged.

Tests: `core/tests/test_appclient.py::...::test_core_appclient_subscriptions_page_hides_prices_in_app`,
`functional_tests/test_app_client.py::AppPurchaseLinksTest::test_subscriptions_page_shows_plans_without_buying`.

## website/templates/faq.html, tokenomics.html, subscriptions.html — no "pay in ASASTATS" in the app (2026-10-30)

A further correction to the F10 entry (2026-10-24), at the user's request.
F10 hid the links towards buying, but the app still read that a tier is paid
for in ASASTATS. Together with the token pages that is a pointer to buying
elsewhere, which the review notes (Apple 3.1.3(f), STORE-LISTING decision 5)
say the app does not contain. With `PURCHASE_HIDDEN`:

- FAQ: "subscription payments" leaves the wallet-connection answer; "Pay for
  subscriptions" leaves the token-use list; "How are subscriptions handled?"
  keeps only that Subtopia contracts manage them on-chain and the permission
  level updates itself.
- Tokenomics: "Subscription payments" leaves the Token Utility list.
- `/subscriptions/`: "powered by ASASTATS tokens" leaves the intro, and the
  "All subscription payments are made in ASASTATS (token ID…)" sentence goes.

Left on purpose: the token's own description (token ID, supply, governance,
rewards) and the FAQ governor answer naming the Cluster tier, which mention
no payment. Browsers are unchanged.

Tests: `core/tests/test_appclient.py::...::test_core_appclient_pages_hide_paying_in_asastats_in_app`,
`test_core_appclient_faq_keeps_subscriptions_as_information_in_app`.

## docs/frontend.rst: why the coverage paragraph lost its history (2026-10-30)

`wallet/jest.config.cjs` enforces 100% on statements, branches, functions and
lines and excludes only `*.d.ts` and `setupTests.ts`. The doc used to add that
this was "deliberate and recent". Before the change the config named five modules
to skip while four more carried `/* istanbul ignore file */` of their own, so a
reported "100%" covered seven files of twelve. The one that mattered was
`swapBootstrap.ts`, which publishes the whole `window.asastatsSwap` surface:
anything added there landed outside the number by default. The date of the
change was not recorded here at the time.

## docs/themes.rst: Dachi's `catppuccin` was removed (2026-10-30, date of the change not recorded)

It went when the four official Catppuccin flavours (`latte`, `frappe`,
`macchiato`, `mocha`) arrived: it was one dark approximation of a palette that
now ships in all four. The doc paragraph saying so was dropped because nothing in
the current themes depends on it.

## docs/address_page_dom.rst: history moved out of the contract (2026-10-30)

The doc is the DOM contract; these notes explained how it got that way and were
taken out so the contract reads straight. None of the facts is current behaviour.

- **Design 1's reference.** It is the last commit before the redesign branch.
  The doc used to add that this was "rather than a checkout kept beside this
  one", which was the pre-redesign tree and is no longer there.
- **`entry_controls.html`.** A shared snippet wrapping the grip and pin in
  `.entry-controls`, written when the controls were going into design 1. Nothing
  included it once design 1 was restored to the untouched old page, so it and its
  stylesheet rules were deleted.
- **Layout preference partial.** The layout used to arrive from a non-cached
  `/layout-preference/` partial, was stamped onto `<html>` as
  `data-layout-position` and re-stamped before paint from `localStorage`. That
  existed only because the markup was assumed unable to vary per reader. Keying
  the cache on the layout removed `LayoutPreferenceView`, its URL,
  `_layout_preference.html`, `static/js/layout.js` and the pre-paint stamp in
  `base.html`.
- **The plain count (2026-08-28).** It replaced a magnitude rule,
  `ADDRESS_SECTION_THRESHOLD` with an `ADDRESS_SECTION_FLOOR` under it, applied by
  a `utils.cutoff` module that no longer exists. That rule showed 33 rows on one
  address and 8 on the next, and its control revealed the entire remainder in one
  press, so a label reading "39 more" delivered an unfold rather than a batch. A
  reader cannot see a rule, only its result, and a number they cannot predict
  reads as arbitrary. The full reasoning is beside the two settings in
  `config/settings/base.py`.
- **The prototype's 95%/99%/99.5%/All control.** The two sections briefly carried
  it, only ever as a way to demonstrate the page with everything on screen before
  a load-more existed. "Show me the rows carrying 99.5% of the value" is not a
  sentence a reader thinks in. Design 1 briefly kept the magnitude rule above.
  Neither survived.
- **Build passes.** The NFT section was design 1's markup included unchanged
  until "pass 3"; the toolbar was "pass 2". The passes are not recorded anywhere
  else, so the names meant nothing to a later reader.

## docs/frontend.rst renamed to docs/wallet.rst (2026-10-30)

The page documents the TypeScript wallet package in `wallet/`, but was named
`frontend`, which is also the name of the repository, and sat last in the index.
Entries above that are filed under `docs/frontend.rst` mean this file. The old
Read the Docs URL (`.../frontend.html`) no longer exists; add a redirect in the
Read the Docs project settings if anything links to it. `wallet/README.md` and
`docs/development.rst` were updated to the new name.

## deploy/ — long comments moved out of the code (2026-10-31)

The 2026-09-27 pass left a second layer of long comments in `deploy/`: the nginx
templates, `group_vars/all/vars.yml`, `project_scripts.yml`, the molecule
defaults file and the dotenv parser in `converge.yml`. Each is now the shortest
note that stops a wrong edit, plus a pointer to the section below that carries
the rest. The wording is the original; only the place changed.

## deploy/roles/nginx/templates/site_server_block.conf, long comments (2026-10-31)

### `access_log` at server level

**Set here, at server level, and that placement is the point.** Two
`access_log` directives on the *same* level accumulate - nginx writes the line
twice, once per format - and the stock `access_log` lives in
`/etc/nginx/nginx.conf`, which this role patches in place rather than
templating. A server-level directive replaces the inherited one instead of
adding to it, so the file gets one line per request in the `timed` format and
nothing else has to be edited.

The path is the distro default deliberately: every capture, rotation rule and
analysis script in `post-deploy/` already points at it.

### Icons and thumbnails

Asset icons and NFT thumbnails are served from the CDN now - see `asa_icon` /
`provider_icon` in `core/templatetags/core_extras.py`, which emit absolute
`BASE_CDN_URL` paths. The `/static/icons/` and `/static/thumbnails/` blocks that
used to live here are gone with them; their `try_files` fallback to
`empty.png` was, by the end, the only thing still answering those urls.

### Content-hashed static assets

Named `<file>.<12 hex>.<ext>` by Django's `ManifestStaticFilesStorage`. The name
changes whenever the content does, so these can never go stale and are safe to
cache indefinitely.

`root` rather than `alias`, and only here: nginx requires an `alias` inside a
regex location to refer to captures from that regex, and this pattern has none.
`root {{ site_path }}` appends the whole URI, so `/static/js/x.abc123.js`
resolves to `{{ site_path }}/static/js/x.abc123.js` - the same file the
`alias {{ site_path }}/static` block serves. The prefix block keeps `alias`
precisely because the two are not interchangeable in general: they only agree
here because the location prefix is the alias path's last segment, and changing
a working production rule for symmetry would be a needless risk.

`collectstatic` keeps the unhashed copy alongside the hashed one, and anything
still addressed by a mutable name lands in the `/static` block: `alias`, ten
days, unchanged from before.

### Address-shaped API reads

`/api/v2/<58-char Algorand address>/...`, matched case-sensitively on the base32
alphabet (A-Z and 2-7) so the location cannot catch anything else under
`/api/v2/` - not `/wallet/`, `/schema/`, `/settings/` or `/internal/`, all of
which the browser or our own server reaches without an `Authorization` header
and none of which the scraper asks for.

Requests here are limited only when they carry no credential, per the
`$api_unauth_key` map in the http block (see `site_http_block.conf` below). An
unauthenticated read of this API is answered 401 whatever happens, so the
throttle costs a real caller nothing: the burst is more than enough to see the
error and go and get a token.

429 rather than nginx's default 503, because this is a machine-facing path and
429 is the answer a client can act on. It also sidesteps `error_page 503`, which
would otherwise return an HTML page to a JSON client.

### `/widgets/liverefresh/` goes to the ASGI server

Measured over nine days of access logs: 35,920 requests, 4.9% of everything,
and it grows with *readers* rather than with clicks - a single open live page is
about 1,200 requests an hour whether or not anybody touches it. Every one of
those took one of `gunicorn_workers` (13) sync workers, each of which blocks for
the whole request, on a box where an address page already holds one for ~2.2 s.

The poll is the right shape to move: a Redis read and a fragment render, all
I/O. Django runs a *sync* view under ASGI inside `ThreadSensitiveContext`, which
Django 5.2 opens per request - so these run concurrently in threads and nothing
had to be rewritten as async. An async view calling this code would have been
worse than a sync worker, because blocking the loop stalls every request sharing
the process.

`channels-backend` and daphne already exist for websockets, and
`config/asgi.py` already routes `"http"` to Django - so this is a location, not
a deployment. Longer prefix than `/widgets/`, so nginx prefers it. No
`$http_upgrade` branch is needed: daphne is a `ProtocolTypeRouter` and serves
both.

**No `limit_req` here, and that is deliberate.** `zone=main` is 4r/m per
address; the poll runs every ~3 s, which is 20/m for one reader with one tab
open. Copying the address page's limiter onto it - which the first draft of this
block did - would 503 the live refresh continuously, and `error_page 503` would
answer an htmx fragment request with an HTML page.

### `/widgets/swapcore/`

The swap widget's two engine-data calls, moved for the same reason and measured
to be almost nothing: 24 requests in nine days against the poll's 35,920. They
are here because they are the same *shape* - a keystroke search and a holdings
refresh, both short and both I/O - not because they are a load today.

### `/widgets/`

A real WebSocket handshake has `Upgrade: websocket` and goes to Daphne;
everything else goes to WSGI. The live poll and the swap widget's engine-data
calls no longer arrive here at all; they match the longer prefixes above and go
to Daphne over HTTP.

## deploy/roles/nginx/templates/nginx.ssl.conf, long comments (2026-10-31)

### `access_log` on the :80 redirect server

The `timed` format here too, so one log file has one shape. These lines never
reach an upstream, so `$upstream_response_time` is always `-` - but a parser
that has to cope with two field counts in one file is how a one-line awk quietly
starts reporting the wrong column.

## deploy/roles/nginx/templates/site_http_block.conf, long comments (2026-10-31)

### `log_format timed`

How long each request took, which the combined format does not carry.

**Both numbers, because they answer different questions.**
`$upstream_response_time` is how long gunicorn or daphne held the request -
which, with sync workers, *is* how long one of the 13 was unavailable to anyone
else. `$request_time` adds the time spent reading the request and writing the
response to the client, so a slow phone inflates it without costing a worker
anything. Diagnosing worker contention wants the first; diagnosing "the site
feels slow" wants the second.

**Appended, never inserted.** Everything before these is the stock `combined`
format, byte for byte, so every existing awk, grep and script that counts on `$4`
being the timestamp or looks for `"GET ` keeps working. Inserting a field would
silently shift all of them - and this project's traffic figures are built out of
exactly that kind of one-liner.

A missing upstream (a static file, a redirect answered by nginx itself) logs `-`
rather than a number.

### `$api_unauth_key` and the `api_unauth` zone

Measured over nine days of access logs, 2026-09-20: 342,704 of 459,984 requests
to `/api/v2` - 75% - came from a single scraper rotating two AWS us-east-2
hosts, and **not one of them was ever served a 200**. It polls a fixed set of
addresses on a 61-second cycle, enumerates tens of thousands more, and pays
twice for every poll because it never learns the trailing slash and Django
answers `APPEND_SLASH` with a 301. See `post-deploy/FINDING-the-401-wall.md`.

The key is the client address ONLY when the request carries no `Authorization`
header. An empty key is exempt from `limit_req` entirely, so every authenticated
caller - the website's own server-side client, the mobile app, third-party
integrations - is untouched **by construction** rather than by an allowlist
somebody has to maintain as callers come and go.

This alone would be too blunt, because the browser reaches parts of `/api/v2`
with a session cookie and no header: the wallet login and link flows
(`/api/v2/wallet/nonce/`, `/verify/`, `/wallets/`) and the Swagger and Redoc
schema pages. Throttling those would break signing in. So the limit is also
scoped, in the server block, to address-shaped paths only - which is exactly and
only what the scraper asks for.

## deploy/group_vars/all/vars.yml, long comments (2026-10-31)

### `gunicorn_workers`

Measured on the liveserver 2026-09-14, not derived from `cpu_count()`. A warm
website worker is ~605 MB RSS (largest 643), so 13 costs ~7.9 GB of the 44 GB
free; load was 4.62 on 20 cores, so CPU is not the limit either. The limit is
that sync workers block: at 5, the whole site serves five concurrent requests,
and an address page holds one for ~2.2 s while it waits on the engine API.

NOT `cpu_count() * 2 + 1` (= 41 here). That rule assumes CPU-bound workers;
these wait on HTTP and Redis. 41 x 605 MB is ~25 GB for throughput the load
average says is not wanted. Re-measure with `live/tools/inspect_liveserver.py`
before moving it again.

The api (`deploy/group_vars/api/vars.yml`) must rise with this or the queue only
moves: a website request that calls the engine holds a worker at both ends.

### `backend_colocated`

Set true on a host that ALSO runs the closed backend (ASA Stats liveserver).
When true, the web-cache port must be neither 6379 (the backend's replica) nor
6381 (its master, when the engine shares the host). Forkers leave this false.
On a shared host this repo owns the base (`setuphost`, `hardening`); the
backend's engine writes `data/` and `static/thumbnails` here. The design is in
"deploy/group_vars/all/vars.yml, deploy/roles/redis/tasks/main.yml - sharing a
host with the engine too (2026-10-12)" above.

## deploy/roles/projectsetup/tasks/project_scripts.yml, build result checks (2026-10-31)

`changed_when`: the script prints how many outputs it actually replaced, and
reports zero when the bytes were already right - so a second deploy that builds
the same JavaScript says `ok`, not `changed`. `'minified' in stdout` said
changed on every run, which is what failed Molecule's idempotence check.

`failed_when`: both halves are needed. `rc` alone passes a script that exits 0
having minified nothing; the stdout check alone would not notice a crash, and
naming `failed_when` at all replaces the default rc check rather than adding to
it.

## deploy/molecule/shared/.env.molecule, long comments (2026-10-31)

Values a throwaway Molecule container needs so provisioning can finish.

Loaded FIRST in every scenario's `env_files`, so a real `.env.testing` or
`.env.production` overrides every line here - the merge takes the last file to
give a key a value. A key left blank does NOT override, which is what keeps
`website/.env.example` (blank on purpose, loaded last by the ci scenario) from
undoing this file; see `converge.yml`.

Why the file exists at all: `manage.py migrate` aborts on a Django system check
of level ERROR, and `asastats.E001` fires when `SIMPLE_JWT_KEY` is empty. The
committed `website/.env.example` deliberately leaves it blank ("ROTATED -- never
reuse the old hardcoded value"), which is right for an example and fatal for
provisioning, so the value a container needs lives here instead of being written
into the example.

`SIMPLE_JWT_KEY` signs and verifies only within the container. An empty value
makes `manage.py` refuse to run at all; a wrong one is harmless because no real
token is presented to this host.

`EXPORT_TIERS_ADDRESSES_LIMIT` silences `asastats.W003`. Not required to
provision - it is a Warning, not an Error - but a warning nobody can act on is
one everybody learns to ignore.

## deploy/molecule/shared/converge.yml, dotenv inline comment (2026-10-31)

The inline-comment strip runs BEFORE trimming: the example writes the comment on
a line whose value is blank, so trimming first would leave the `#` at the start
with no whitespace in front of it to match. A quoted value keeps everything
inside the quotes, `#` too. The rest of the parser is in the 2026-09-27 section
of this file above.

## website/static/js/index.js, checked addresses in the app (2026-10-31)

The app's index page offers the addresses and `.algo` names checked before, as
a list under the address input: tap a row to fill the input, ✕ to forget one.
Only in app mode (`html.in-app`): a browser keeps its own form history for
`name="address"`, and the app's WebView keeps none (Android's `saveFormData` is
a no-op since API 26), so before this the app forgot every address.

This brings back what the Flutter app did (`mobileapp/lib/repository/
auth_repo.dart` `saveAddress`, the typeahead in `screens/address/widget/
address_field.dart`): every submitted entry, newest first, filtered by substring
as the user types. The user had decided against it during the Capacitor work
and reversed that on 2026-10-31.

- Stored in localStorage `asastats.recentAddresses` (JSON array, at most 20,
  newest first). Only entries that look like an address (58 characters of
  `A-Z2-7`) or a `.algo` name (optionally `/ans` or `/nfd`) are kept, both when
  written and when read, so a typo or anything that could be markup never comes
  back. Rows are written with `.text()`, never as HTML.
- Saved on form submit, before the server has checked the entry. A
  well-formed address that is wrong passes; the ✕ removes it.
- Textarea (multi-address) entries are stored one by one; the list itself is
  offered only on the single-address input.
- A custom list, not `<datalist>`: Android WebView and WKWebView popups for
  `<datalist>` are unreliable, and the CI APK on the Redmi has WebView
  debugging off, so it could not be checked there. The list uses only classes
  already in the committed `style.tw.css` (no rebuild); position and
  `max-height` are set through jQuery `.css()`, which CSP allows.
- `mousedown` on the list is prevented so the input keeps focus and its `blur`
  does not hide the list before the tap's `click` arrives.

Not carried over: the old Flutter app's stored list (`flutter.address`, A7 in
`capacitor/HANDOFF.md`). Seeding this key from it would be a native read.

## website/functional_tests/test_index_page.py, address history (2026-10-31)

The tests set the input's value by script instead of `send_keys`. On this
Raspberry Pi, headless Chrome with chromedriver delivered extra key events
while typing an upper-case address (`0 - Backspace Tab q w e`, the US keyboard
row in order). The Tab moved focus to the footer after 17 characters. Logged with
a `focusin`/`keydown` listener on 2026-10-31. `IndexPageTest` (which types)
probably fails here for this reason as well as the missing engine.

## wallet/src/app/flutterAddresses.ts, seeding from the Flutter app (2026-10-31)

The user asked for the old Flutter app's saved addresses to seed the index
page's list (above). Both apps share the application id `com.asastats.app`, so
an update over the Flutter app keeps its preferences. The native read is the
mobile plugin `FlutterData` (`mobile/plugins/flutterdata`, details in the
mobile logbook). `@capacitor/preferences` cannot do it: on iOS it reads only
strings, and Flutter keeps the list as a `UserDefaults` array.

- Once per install: `asastats.flutterSeeded` is set after a successful read, so
  entries forgotten with ✕ later do not come back. A shell without the plugin
  (builds before it) or a failed read leaves the flag unset, and a later start
  tries again.
- Flutter saved one string per search, so a multi-address search is one entry
  (`A,B`). It is split, and only addresses and `.algo` names are kept.
- The app's own entries go first, because they are newer than anything Flutter
  saved. Then Flutter's, newest first as Flutter kept them. No repeats, at most 20.
- The key, cap and both patterns are copied from `website/static/js/index.js`.
  Change them together. index.js filters again on read, so a mismatch drops
  entries; it never shows bad ones.
- No functional test: Selenium has no native bridge, and without one `start()`
  wires nothing. The list's own functional tests cover what a seeded list shows.

## Fixes from the 2026-10-31 app and website check round (capacitor/checks/)

The reports are in the workspace's `capacitor/checks/` (`HANDOFF-FIXES.md`
lists them A1..D). The entries below are the frontend side; the Historic and
P&L changes are in the widgets logbook, the manifest and offline page in the
mobile logbook.

### website/core/views.py `SubscriptionsView`, website/core/appclient.py `subscriptions_redirect` (A1, 2026-10-31)

`/subscriptions/` opened in the app when typed in. It had no prices or buy
buttons, but it said "optional paid plans", "ASASTATS" and "START", which is
what Apple 3.1.3(f) review looks for. The review notes promise "no links or
instructions for buying". The user chose a 404 wherever `purchase_hidden()`
(by default both platforms, `APP_HIDE_PURCHASE`) over a neutral notice. With
`APP_HIDE_PURCHASE` emptied the page is served to the app again; the template's
own `PURCHASE_HIDDEN` branches stay for that case.

Eight refusals redirected to `subscriptions` (bundle names, API access,
appearance, the Settings layout/live-refresh/explorer posts, P&L, Historic).
They would now land on that 404, so they go through `subscriptions_redirect()`.
In the app it sends the reader to `home`, or back to `profile_settings` for the
Settings posts, with `PURCHASE_HIDDEN_TEXT` as an info message. The profile
page's subscription rows render the Subtopia tier links as plain text in the
app (`striptags`).

The tests that asserted the plans page *stays* in the app
(`test_core_appclient_subscriptions_page_keeps_the_plans_in_app`,
`..._hides_prices_in_app`) were replaced: that was the earlier decision, and
this one supersedes it.

### website/templates/base.html, disclaimer.html: Privacy link in the app (A2, 2026-10-31)

Both store forms give `/asm-privacy/` as the app's privacy policy, while the app
footer linked the website's `/auth_privacy.html`. In app mode the footer and
the disclaimer now link `asm_privacy`. The browser keeps `auth_privacy.html`.

### website/core/views.py `BaseAddressView.dispatch`: browser cache (B2, 2026-10-31)

The address page went out with `Cache-Control: max-age=60`. A signed-in reader
who changed the layout (or the currency) in Settings got the old page back from
the browser's or WebView's own cache for up to a minute: the cookie does not
change, so `Vary: Cookie` does not help. Measured in the check round:
822 ms for the first fetch, then 6-23 ms with identical bytes after each save.

For a signed-in reader the response is now patched to
`private, no-cache, max-age=0` *after* `cache_page` has answered. The server
cache (keyed per layout, entitlement, fiat and live holdings) is untouched, so
the patch costs a revalidation, not a render. Anonymous readers keep the
`max-age`: nothing they can change alters the page.

The patch must run *after* `cache_page` stores the entry. The page is a
`TemplateResponse`, which `UpdateCacheMiddleware` stores from a post-render
callback. Patching the unrendered response straight away made the stored entry
unusable: `test_readers_still_share_an_entry_while_the_holdings_stand` built
the page twice. `_no_browser_cache` therefore adds its own post-render callback,
which runs after the store. A response served from the cache is already
rendered and is patched at once.

### website/core/loginform.py, `ACCOUNT_FORMS` (B1, 2026-10-31)

A password sign-in without "Remember me" gave a session cookie with no expiry.
When Android kills the app in the background (MIUI does it often) the WebView
drops that cookie and the reader is signed out. Seen on the Redmi 9: killed at
12:00:40 (`exit-info` reason 2, signal 9), reopened on `/accounts/login/`.
With the box ticked the cookie had an expiry and survived `force-stop`.

`AppAwareLoginForm` sets `remember` for app requests, so allauth calls
`set_expiry(SESSION_COOKIE_AGE)` instead of `set_expiry(0)`. The checkbox is
not rendered in the app (`account/base_auth.html`, `snippets/modal_login.html`).
It is a separate module because allauth imports `core.forms` for the signup
form, and importing allauth's forms there is circular.

Not checked: whether social, wallet and native sign-ins in the app get a
persistent cookie. They don't go through this form, and none has the checkbox.
`core.sessiontrace` stays until a release build confirms the fix on a phone,
as the handoff asked.

### website/templates/snippets/nfts/item.html: value column (B7, B8, 2026-10-31)

"Estimated value780.10 ALGO": django-minify-html drops whitespace-only text
between a `<div>`'s child tags (it keeps one space inside `p`, `li`, `td`,
`button`; checked with `minify_html.minify` on 2026-10-31). The label and value
spans were separate lines inside a `<div>`, so nothing separated them.

The right column was right-aligned from 768 px up and a left-aligned stack
below, with the floor's market name on its own unlabelled line. Each figure is
now a `flex justify-between gap-x-2` row: label left, value right, at every
width. The market moved into the label ("Floor price on Downbad"). No
`md:justify-end` because the committed build has no such rule. On desktop the
column is a third of the card, so label/value rows read as a table there too.

A sweep for other glued siblings (inline tags separated only by whitespace,
nearest block a `div` without flex/grid) found 50 candidates. Most were block
spans or flex/grid containers styled in `input.css`. Two were real: the
collection header's BETA pill against its value
(`snippets/nfts/collection.html`) and the P&L "Download PDF report" / "Ready."
pair. Both got a `&nbsp;`.

### website/static/css/input.css: phone rules (B6, B8, 2026-10-31)

- `.item-header.token .itemleft .unit` is a block below 640 px. The Classic row
  gives the amount and unit 45 % of the width (~149 px at 393), so
  "163,981,414,047.6..." hid PHEZZIES completely. The unit is a sibling of
  `q<id>`, which liverefresh swaps, so this is CSS only.
- `.dynamic-page .nft-art` is centred in the single-column phone layout
  (`width: 100%; justify-self: center` under its 12rem cap). It was
  left-aligned with an empty strip on the right.

`style.tw.css` was rebuilt with the pinned toolchain (the user approved the
rebuild and commit on 2026-10-31). Checked at 393 and 1280 px in a headless
harness built from the real templates and the rebuilt stylesheet.

### website/templates/base.html viewport, index.html autofocus (B4, C1, 2026-10-31)

- In app mode the viewport adds `maximum-scale=1, user-scalable=no`. A pinch on
  the Historic candles zoomed the whole WebView to 5x in 2 of 2 fresh loads,
  even though the canvas has `touch-action: none`, and the app has no way to
  zoom back out. Browsers keep page zoom.
- The index address field is not `autofocus`ed in the app. On the Redmi the
  keyboard opened on every visit, covered half the screen and pushed the logo
  under the status bar.

### website/templates/about.html (B10, 2026-10-31)

The bare roadmap URL was 432 px wide at 393: `break-all` on that link.

### A5: Auto-refresh was not inert (2026-10-31)

The check round reported the address page's Auto-refresh checkbox as doing
nothing without Real-time refresh. That was wrong. `address.js`
`timerIncrement` reloads after `REFRESH_AFTER_MS` (60 s) plus a 2 s pause in
activity, and the round watched for only 22-40 s. Re-checked headless against
production on 2026-10-31: the reload came after 61 s and the box stayed
ticked. The user confirmed that a per-minute refresh is a wanted, separate
choice from Real-time refresh. No change.

### `wallet/src/app/statusBar.ts`: dark status bar icons on oklch dark themes (2026-11-01)

The mobile Screenshots run showed the iOS clock dark on dark blue in the
`aqua` theme. `isDark` parsed only `rgb(...)`. daisyUI's built-in themes
(aqua, dracula, cyberpunk and the rest) define their colours in oklch, and
WebKit and Chrome return `getComputedStyle(body).backgroundColor` in the
authored space, e.g. `oklch(37% .146 265.522)` for aqua. The regex then
missed, `isDark` returned false, and every built-in dark theme got dark icons.
Only our own themes in rgb/hex were right, which is why `asastats-dark` looked
fine. `oklchToLinear` now converts oklch to linear sRGB (Björn Ottosson's
OKLab matrices, clamped to gamut) and `isDark` uses the same 0.179 luminance
threshold. The old test that asserted `oklch(...) -> false` encoded the bug.
Other forms (`color(...)`, `lab(...)`) still read as light. Built with
`npm run build`: only `js/app.js` and its `app-main` chunk changed (old chunk
removed). Not yet seen on a device; the next Screenshots run's iOS
`06-bundle` shows it.

---

## website/core/forms.py, website/templates/snippets/taxprepare.html — CoinTracking enabled (2026-11-02)

`ExportForm` accepted only `"koinly"`, and the template greyed out every choice
whose *label* was not "Koinly". Both now read
`TAX_FORM_IMPLEMENTED_PROVIDERS`, compared by value, so enabling the next
provider is one tuple entry here, plus its `TAX_CSV_COLUMNS` entry in the
engine, which `_export_options` checks.

The CoinTracking hint sits under the format choices, not in a tooltip, for the
same reason as the option hints: a reader has to see it before importing. It
asks for UTC because CoinTracking's import page has a time-zone select and the
engine writes UTC. It asks for a matching account currency because
CoinTracking's value columns are "in Account Currency" with no column naming
it. Details: engine `docs/logbook.md`, `tax/postprocess.py` (2026-11-02).

Addendum (2026-11-02): the CoinTracking hint now also says that non-core ASAs
appear as `A…` ASA-id codes, listed in the archive's assets file. The engine
switched to those codes after a test import valued ARG as an unrelated
football fan token (engine `docs/logbook.md`, `tax/postprocess.py`,
"CoinTracking symbols by ASA id").

## website/core/forms.py `ProviderRadioSelect`, website/templates/snippets/taxprepare.html — enabled vs not-implemented providers (2026-11-02)

The four provider cards looked the same. Only a hover tooltip said which ones
worked, and the others could still be selected, which the form then refused.
Now `ProviderRadioSelect` renders every provider outside
`TAX_FORM_IMPLEMENTED_PROVIDERS` with a `disabled` input. The template gives
enabled ones a white card with an "Available" badge and the rest a faded grey
card with "Not implemented yet" written under the name; the tooltip stays.

Only classes already in the pinned `style.tw.css` are used (checked by grep),
so no Tailwind rebuild is needed. `cursor-not-allowed`, `border-primary`,
`bg-primary/10` and `has-[:checked]:` are not compiled. A first version put a
`badge` with `ml-auto` on the same line as the name. Badges do not wrap, and
at four columns the "Not implemented yet" badge overlapped the next card's
radio. The functional test caught it as an intercepted click. Name and status
are now stacked, and the long status is plain wrapping text.

## website/templates/snippets/taxprepare.html — "Available" badge removed (2026-11-02)

Correction to the entry above: the "Available" badge on enabled providers was
judged redundant and removed. A plain white card already contrasts with the
faded, disabled ones that say "Not implemented yet". The template test now
asserts that no badge is rendered.

## website/functional_tests/base.py `wait_until`, `wait_for_page_load` — stale-element flakes (2026-11-02)

Two CI runs on Python 3.14 failed one functional test each, a different test
each time, and the same tests passed on 3.12 in the same run:

- run 41217768034, `test_pnl_download_tab.py::test_the_badge_waits_while_the_report_is_prepared`:
  `StaleElementReferenceException` inside `wait_until`. The predicate found
  `#id-pnl-report-badge`, htmx swapped the badge, then `.text` was read on the
  detached node. `WebDriverWait` ignores only `NoSuchElementException` by
  default, so one unlucky poll failed the test even though time was left.
- run 41342374933, `test_index_page.py::test_an_invalid_entry_is_not_offered`:
  `WebDriverException: unhandled inspector error ... Node with given id does
  not belong to the document` from `EC.staleness_of` in `wait_for_page_load`.
  The old `<html>` was already detached, which is the success condition.
  Chromedriver reported it with a generic error instead of a stale-element one,
  and `staleness_of` only catches the latter.

Neither failure was a timeout, so longer timeouts would not have helped. Now
`wait_until` ignores `StaleElementReferenceException` and polls again, and
`wait_for_page_load` uses `_is_detached`, which also counts the "does not
belong to the document" error as detached.

## website/functional_tests/test_liverefresh_page.py `test_the_live_log_is_folded_and_hidden_until_the_reader_watches` — read before the partial landed (2026-11-02)

CI run 41475187924 failed this test on Python 3.14 only, with
`assert None == {'hidden': True, 'open': False}`. `#id-livelog` is in
`_swap_entry.html`, the per-reader partial that is fetched after the page loads.
`open_page` waits only for `window.asastatsToolbar`, which can be ready before
that partial is swapped in. The test read the log once, straight away, and found
nothing. The other live-log tests already polled for it. This one now uses
`wait_until` as well, which also returns the state dict it asserts on.

## .github/workflows/build.yml — codecov-action v5 → v7 in the JavaScript jobs (2026-11-02)

Run 41488329724 printed "Node.js 20 is deprecated ... actions/github-script@60a0d83"
on the `frontend` job and every `widgets <name> JavaScript` job, but not on the
`main` jobs. `actions/github-script` is not referenced in the workflow. It runs
inside `codecov/codecov-action`, whose v5 calls the Node 20 build and whose v7
(already used by `main`) calls `github-script@ed59741`. The three v5 uses were
moved to v7. Their inputs (`token`, `directory`, `flags`, `name`) are all in
v7's `action.yml`.

The other annotation, "ubuntu-latest will migrate to Ubuntu 26", is a notice.
That run still got `ubuntu-24.04`. The label was left as it is.

## website/functional_tests/test_app_signin.py `test_app_login_page_buttons_carry_data_app_signin` — read ASAStatsApp before main.ts ran (2026-11-03)

CI run 41502489921 (Python 3.12) failed this test with "Cannot read properties
of undefined" on `window.ASAStatsApp.signIn`. `wallet/src/app/entry.ts` (served
as `app.js`) only does `import("./main")`. That chunk is fetched and run after
the page's load event, which is all that `browser.get` waits for, so
`ASAStatsApp` can still be missing when the test reads it. `test_app_client.py`
already waited for `!!window.ASAStatsApp`. This test now does too.

## website/functional_tests/ — audit for reads straight after a navigation (2026-11-03)

After three flakes of the same shape (`test_liverefresh_page`, `test_index_page`,
`test_app_signin`), all functional tests were scanned for a direct
`execute_script` / `browser.find_element(s)` that follows `browser.get`,
`open_page`, `_open`, `refresh` or a `wait_for_page_load` block with no wait in
between. Same-file helpers that read without waiting counted as reads. There
were 57 hits, and none needed a fix:

- Writes, not reads: `window.__stillHere`, `arm()` (`localStorage`), `scrollTo`,
  the clipboard stub, and the redeem forms the test builds itself.
- Reads of server-rendered markup (`#nft-list`, `#asset-list`, `.cid-amt`, the
  band, `[data-holdings]`, the theme picker, the sitemap) or of state set by
  classic scripts (`pins.js`, jQuery, the head script). Those are in place by
  the load event that `browser.get` waits for.
- `test_app_client.py::test_browser_page_does_not_load_app_js` checks that
  `ASAStatsApp` is absent on a page without `app.js`, so timing cannot change
  the answer.

What arrives after `load`, and so needs a `wait_until` before it is read: the
`hx-trigger="load"` partials (`_swap_entry.html` on the address pages, the PnL
body and chart) and anything `main.ts` publishes, because both `app.js` and
`bundle.js` load it with a dynamic `import()` (`ASAStatsApp`, `asastatsWallet`,
`asastatsSwap`). The scan did not cover reads after a click or another in-page
action; the ones checked by hand (NFT `expand_first`) all wait.

The scanner used for the audit above is kept in the workspace repository as
`tools/scan_functional_reads.py`. Run it with `python3 -I
tools/scan_functional_reads.py frontend/website/functional_tests` from the
workspace root. (2026-11-03)

## website/functional_tests/test_email_sending.py — every submit waits for the reload (2026-11-03)

Moved here from a comment in `test_email_removing`, which had said: "Previously
skipped as 'fails occasionaly without a proper reason'. The reason turned out
not to be in this test: the module's intermittent failure is a webdriver
page-load hang (a 120s read timeout inside `browser.get`) that lands on
whichever test runs first, and it was `test_email_confirmation` when measured.
Run on its own this test passed 5/5 and the whole module 4/5, with the one
failure being that hang in another test's setup."

Correction, 2026-11-03: that hang may well be real, but it was not the only
cause. CI run 41596563593 (job 125785203168) failed `test_email_removing` with
`StaleElementReferenceException` on the second `send_keys`. Pressing Enter in
`#id_email` submits the allauth form and reloads the page. The next
`find_elem_by_id("id_email")` can find the old page's input just before it is
replaced, and typing into it then fails. The modal's `#id_confirm` reloads the
page as well, because `emails.js` `submitEmailAction` re-triggers the real
`action_remove` / `action_send` submit button. Every submit in the file (the
eight Enter presses and confirm clicks) now runs inside `wait_for_page_load`,
and the fixed `sleep()` that followed some of them is gone. The
`action_remove` / `action_send` clicks only open the modal, so they keep their
`sleep()`. Three local runs of the module: 4/4 passed each time.

## website/functional_tests/test_pnl_overrides.py `_unfold` — a summary click lost to smooth scrolling (2026-11-03)

CI run 41604391717 (job 125810513675) failed
`test_a_reader_sets_and_removes_a_deposits_cost` with `ElementNotInteractableException`
on `send_keys` into `.pnl-asset input[name=amount]`. The input was in the DOM
but its `<details class="pnl-override">` was still closed: the single summary
click before it had not opened it. The asset panel arrives by
`hx-swap="innerHTML show:top"`, and `html:has(.pnl)` sets
`scroll-behavior: smooth` (`static/css/input.css`), which `show:top` follows.
So the page is still scrolling when Selenium clicks the summary at the position
it worked out a moment earlier, and the click can land beside it without any
error. This was not reproduced locally; the mechanism follows from the error
and the CSS.

All four override summaries in the file now go through `_unfold(selector)`.
It looks the `<details>` up again on every poll and clicks its summary only
while `open` is absent, until it is open, so a lost click is simply retried.
Three local runs of the module: 7/7 passed each time.
`test_pnl_widget.py`'s `pnl-issues` summary is clicked on a freshly loaded
page with no htmx scroll under way, and was left alone.

## website/core/context_processors.py `_TYPEFACES_PATH` — read from static/build in production (2026-11-03)

The live gunicorn log showed `Could not read
/var/www/asastats.com/source/website/static/build/css/typefaces.json` with a
`FileNotFoundError`. The path was `STATICFILES_DIRS[0] / "css" /
"typefaces.json"`. `config/settings/production.py` (and `testing.py`) insert
`static/build` at index 0 whenever that directory exists, and the deploy's
`build-static.sh` always creates it (for the minified JS), so in production the
lookup pointed at `static/build/css/`, where nothing writes. `build-typefaces.py`
writes `static/css/typefaces.json`, which is committed. The warning-and-`{}`
fallback kept pages up, but the Appearance page offered no typeface pairings in
production. Development has no `static/build`, which is why it never showed.

The path is now `BASE_DIR.parent / "static" / "css" / "typefaces.json"`, the
same directory the script writes to. The staticfiles finders were the
alternative; a fixed path was chosen because the file is read from disk, not
served. `test_core_context_processors_typefaces_path_is_where_the_script_writes`
pins the path against the script's own `HERE`.

## Address page figure tooltips: clipping, the dynamic layouts, and the setting (2026-11-03)

Files: `website/templates/snippets/asas.html`, `snippets/nfts/collection.html`,
`snippets/dynamic/asset.html`, `snippets/dynamic/collection.html`,
`website/static/js/toolbar.js` (`tip`), `website/static/css/input.css`,
`website/core/views.py` (`_shows_tooltips`, `BaseAddressView.dispatch`),
`website/templates/address.html`, `address_dynamic.html`, `profile_settings.html`.

### The header figure's tooltip was cut off

Reported with a screenshot (`bugs/tooltip.png`, website and app, classic layout):
the "29.17 USD" tip over an asset card's header figure was cut off at the card's
top edge. DaisyUI opens a tooltip upwards by default, and the card clips its
content: classic `details.fitem` carries `overflow-hidden` (it keeps the colour
stripe inside the rounded corners) and the dynamic `.mcard` has
`overflow: hidden` for the same reason. A closed card is only its header, so
the upward tip always lands outside it. Removing the clipping was rejected
because the corners and stripe depend on it.

The header figures now carry `tooltip-left`, so the tip opens beside the number
inside the header row. Two follow-ons:

- `.dynamic-page .cval .v` is `display: block`, so `tooltip-left` measured from
  the left edge of the whole money column and the tip floated about 100px from
  the number (and outside a compact tile entirely, at x = -8 against a tile at
  72.5). It is now `width: fit-content; margin-left: auto`: same right edge,
  box as wide as the digits.
- A closed compact tile is 180px wide, with no room beside the figure but
  plenty above it, so `.rows.cards .mcard:not([open])` puts the tip back on
  DaisyUI's top placement. An opened tile is a full-width row again and keeps
  `tooltip-left`. This is CSS rather than a template condition because the
  liverefresh fragment re-renders `#assetvalue` with `layout` in its context
  but not `compact`.
- The dynamic collection floor carries `tooltip-right` (it sits near the
  card's left edge). In a compact tile `.cid-meta` is itself
  `overflow: hidden` with an ellipsis, so that tip could only show in part
  and is hidden there.

`functional_tests/test_address_tooltips.py` measures the drawn `::before` box
(offsets plus its transform) against the closed card in all three layouts.
Without `tooltip-left` on classic it fails with "tip cut off at the top",
which is the reported bug. Screenshots at 1280px and 390px were checked by
eye in all three layouts.

### The dynamic layouts had no figure tooltips

`toolbar.js` writes every dynamic figure through `write()`, which now calls
`tip()`: the `tooltip` class and a `data-tip` with the same amount in the other
currency, as `setCurrency` does for design 1. There is no tip when the header
has no rate. Because `write()` runs again from `repaintAfterSwap`, the tips
come back after a live refresh replaces the spans. Compact inherits all of this.

The dynamic headline still has no tooltip.
`test_the_money_designs_need_none_of_it` asserts that, because `.total-sub`
under it already prints the other currency and the rate for everyone.

### The setting

`Profile.show_tooltips`, default True, open to every signed-in reader. The
address page is cached and shared between readers, so the setting is part of
the cache key like `fiat`: `-notips` is appended only when the setting is off,
so every existing entry keeps its key. When it is off the address templates
render `<span hidden data-tooltips-off>`, and `input.css` hides
`.tooltip::before/::after/.tooltip-content` under
`:root:has([data-tooltips-off])`.

A marker element rather than a class on `<body>`: `base.html` is also rendered
by other `cache_page` views whose keys do not carry this setting, so a
reader-derived class there would be served to the next reader. The marker
lives only in the two templates whose cache entry is keyed on it. Only the
address page's tooltips are affected; help-text tooltips elsewhere (e.g. the
bundle form) are left alone.

---

## website/core/models.py — `check_votes_and_permission`: only an authorized address (2026-11-04)

Until today any signed-in user could take the permission and votes of any
address. The profile form saves `address` with only a validity check, and
`ProfilePermissionFetchView` requires only a login, so typing a subscriber's
address and opening `/profile/permission/fetch/` by hand copied its on-chain
values onto the account. The template hid the Refetch button from unauthorized
profiles, and the login signal checked `authorized`, which made the route look
closed. Reproduced through the real form and URLs in the test client, with the
provider mocked; production was not tested.

The guard is in the method rather than the view so every caller gets it.
`update_authorized` sets `authorized` before calling it, so a fresh authorization
still fetches. A permission set by hand on a profile with an unauthorized address
now survives a refresh.

The guard removes nothing already taken. Copied values stay until someone clears
them; `reports/refetch-exposure-query.md` in the workspace repository lists the
candidates.

---

## website/assetfeedback/

### The app (2026-11-05)

Readers' reports about not-evaluated assets. The plan and decisions are in the workspace's
`feedback/PLAN.md`. A separate app because widgets are toggled per reader and this must reach anonymous visitors.

- **The button is on a cached page,** so the form, its CSRF token and its signed `started` token arrive only in the
  `never_cache` fragment. A hidden `csrf_token` in the form replaces the plan's `hx-headers`; it reaches the same check.
- **Throttles key on `ALLAUTH_TRUSTED_CLIENT_IP_HEADER`** (`X-Real-IP` in production, which
  `deploy/roles/nginx/templates/proxy_headers.conf` sets from `$remote_addr`). `X-Forwarded-For` can be extended by
  the client, so it is never read. This settles the plan's open check on DRF's `get_ident`. Identities reach the cache only hashed.
- **Captcha only after the anonymous limit.** A signed-in reader over the limit is refused instead.
- **The app omits contact, address and reward wording** to keep store declarations and review unchanged.
- **Nothing automatic follows from a report.** Accepted ones become engine work by hand, so a bad report cannot move a valuation.
- `link` accepts only http and https and is never fetched or shown as a link. The export escapes formula prefixes.
- `assetfeedbackpurge` enforces the 12-month limit on contacts, and has no cron yet.

### `website/config/tests/test_urls.py` - pattern count 13 (2026-11-05)

`asset-feedback/` must sit ahead of the catch-all, or it would resolve as a bundle name.

### `website/templates/snippets/nonval.html` - labels (2026-11-05)

`note` is engine text, escaped here. Payloads cached before the engine deploy lack `id`, `reason` and `note`, so the
card falls back to `asset.id`, no label and the default button. A `curated:suspicious` card drops the "Official URL"
title and adds `nofollow`: an on-chain URL is whatever its creator wrote.

*Correction to the assetfeedback note, 2026-11-05:* the first version put the report text in `asm-privacy.html` and linked
it from the form. That page is only for the mobile app, and the app form collects no contact or address. The text now
lives in `static/auth_privacy.html`, and `asm-privacy.html` is back as it was.

### `deploy/roles/projectsetup/tasks/project_scripts.yml` - `assetfeedbackpurge` (2026-11-05)

Weekly, five minutes after `clearsessions`. It enforces the 12-month contact limit stated in `static/auth_privacy.html`.

### `website/static/js/site.js` - the feedback dialog reopened after Close (2026-11-05)

Found by the user: Close worked, then the dialog came back when the pointer moved to the top of the page. The listener ran on
every `htmx:after:swap`, and the closed dialog was still in the DOM, so an unrelated swap reopened it. The exact swap was not
identified; a functional test dispatching a swap reproduced it. Closing now removes the dialog, including on Escape, through a
capture listener because `close` does not bubble. Filtering on `event.target` did not work: in htmx 4 it is not the slot.

### `deploy/roles/projectsetup/tasks/project_scripts.yml` - `assetfeedbackexport` mail (2026-11-05)

Twice daily at 08:12 and 20:12, at the user's request. It relies on cron mailing stdout to the webapp user, so
`assetfeedbackexport` prints nothing, not even the header, when there are no rows. Every `new` report repeats in each mail until
it is resolved. The mail holds reporters' contact details in the webapp user's local mailbox, and resolving a report does not
remove them from past mail, so `static/auth_privacy.html`'s retention wording does not cover those copies.

*Correction to the mail note, 2026-11-05:* the cron now runs `assetfeedbackexport --no-contact` through
`assetfeedbackmailcron.sh`, so contacts no longer reach the mailbox and the policy's retention wording holds. Reporter addresses
stay in the mail: they are public chain addresses given for rewards. A manual export still includes the contact.


### `website/core/permission_providers/holdings.py` - permission from holding (2026-11-06)

Owner's decisions, 2026-11-06: start Monday 2026-11-09 with subscription prices unchanged. A holding that exists or starts
before 2026-11-16 00:00 UTC has no wait; later ones wait 30 days. Wallet holders and LPs both count, with no DAO vote.
Research and rejected options: `asastats-incentive/` and `reports/ASASTATS liquidity incentive design.md` at the workspace root.

**Amounts.** 50K, 500K, 5M and 50M. The upper three are the staking boundaries `SUBSCRIPTION_PERMISSIONS` already derives its
permission values from; Intro's permission is a tenth of Asastatser's, so its amount is a tenth too. The report said Cluster
should stay paid. It is in the table because 50M can't be bought cheaply (report: 18-30% of pool inventory) and the owner said
the top LP wallets are DAO members who already have Cluster. Whether it stays is still the owner's call; removing the row from
`HOLDING_THRESHOLDS` also removes it from the page.

**LP value.** `2 x share x sqrt(x*y*r)`, with `r` fixed at 6020 ASASTATS per ALGO, measured 2026-11-06 (Pact v201 6021, Pact v100
6029 and 6020). The report proposed a 30-day median price, which needs a price history and lets price moves remove access.
A fixed `r` makes the value proportional to LP share and `sqrt(k)`: swaps do not change it, so a holder only drops by
withdrawing. A large re-rating needs `r` reviewed. Non-ALGO pools, Tinyman v1.1 and LP in farms are not counted.

**Polling instead of the report's transfer ledger.** `syncholdings` reads complete balance lists every 15 minutes and appends
changes to `AddressHolding`, for all addresses, so someone holding during the week can authorize later and still count. A dip
between two reads is invisible, which the ledger would close. `DROP_GRACE` exists because the reads are not atomic: tokens moving
between pages can be missed once. Any failed read aborts the cycle, as a partial list would read as everyone selling.

**Only profiles whose holding result changed are refreshed.** A sync over every authorized profile would also close the slow
revocation of lapsed subscriptions, but it would zero hand-granted permissions on authorized addresses within minutes, where
today that happens at the next login. Slow revocation of subscriptions is still open.

**Non-404 node errors.** `_deserialized_box_value` used to treat every `AlgodHTTPError` as "no box", so a node error read as
`(0, 0)` and could zero a subscriber. It now raises unless the code is 404, and `votes_and_permission` returns None, which leaves
the profile unchanged. The periodic sync made this urgent.

**Provenance.** `Profile.earned_permission` records the holding's part, so later rules can tell it from paid permission. No
surface uses it yet: earned tiers get the same widgets, alerts and API limits as paid ones, at the owner's request.

*Pool column, 2026-11-07:* `/subscriptions/` now shows the ALGO beside the pool amount. "50,000 / 25,000" read as half price for
LPs, when both routes take the same value at the reference price. The ALGO is rounded to two significant digits, which today
lands slightly above the exact 4.15, 41.5, 415 and 4,153. The cost comparison with holding, on the notes' assumed inputs, depends
on the user: a believer pays less by holding, and report section "Why counting LP at total value" compares LP only with subscribing.

*Farms and Cluster, 2026-11-07:* owner's decisions. Cluster stays holdable, so the "still the owner's call" above is closed. LP in a
Pact farm counts like LP in the wallet, replacing "LP in farms are not counted". Both farm generations keep the stake in the
staker's own local state, not an escrow: read off Mainnet the same day, the four farms on these LP tokens have stakes summing
exactly to their totals, and the top stakers are ordinary wallets holding no LP themselves. An opted-in account can list no state for
the farm, seen on 5 of 61 on farm 3737015135 with the sum still exact, so a missing state is no stake. The owner plans a new farm: a
row in `PACT_FARMS` has to deploy before it opens, or moving LP into it reads as a sale and restarts the wait. Tinyman farms stay
out, as their custody was never confirmed.

*How fixed `r` is, 2026-11-07:* a constant, changed only by our deploy. Pools read 6023-6058 that day. Since value goes with
`sqrt(r)`, it is a trade-off after a re-rating: at 2x price a stale `r` lets a new LP in at 71% of a holder's capital and at 4x at
50%, while updating `r` cuts every existing LP's value by 29% or 50%. The 90-day clause on the page names amounts, not this rate.

*Rate promise, 2026-11-07:* owner's decision. `/subscriptions/` and the launch article now say the rate will not be lowered for a
position already held, because a live or averaged rate would take access from LPs during a price rise. So `REFERENCE_ASASTATS_PER_ALGO`
can only go up by a plain edit. Lowering it needs a second weight stream first: the existing column stays at the old rate for holdings
unbroken since before the change, and new holdings use a new column. The cost is that new LPs pay less than holders after a rise,
half at 4x. An automatic upward ratchet was rejected, as it cannot be undone and the pools are thin enough to push.

## website/templates/api/swagger_ui.html, website/static/js/app-back.js: a way back from the API page in the app (2026-11-07)

A reader reported that the API entry in the app's hamburger menu is a dead end, with
killing the app the only way out. The Swagger page is drf-spectacular's standalone
template, so it has no site header or footer, and iOS has no back button or back
gesture in the WebView (`allowsBackForwardNavigationGestures` stays off). Android
has its hardware Back, which Capacitor applies when no `app.js` is listening.

The page now extends the package's template (`template_name` in `api/urls.py`) and,
only with `APP_CLIENT`, adds a sticky Back link. The link calls `history.back()` so
the reader returns to where they were, such as an address deep in a portfolio. With
no history, as after a deep link, it follows its `href` to the start page. The script
is a file because the CSP allows no inline script, and `test_csp_inline_scripts`
checks the rendered page. Browsers get the page unchanged.

Not done: the iOS swipe gesture, which would cover every page but needs a store build
and competes with horizontal swipes near the screen edge. `schema/redoc/` has no Back
link either; it is reached only through the FAQ's link row and was not reported.

## website/static/js/address.js `timerIncrement`: no reload while hidden (2026-11-07)

Part of the "No connection after switching apps" report; the rest is in the mobile
logbook. `setInterval` keeps ticking in a hidden page, so with auto-refresh on, a due
minute reloaded a page nobody was looking at. In the app, a main-frame load started in
the background can fail, and the WebView then replaces the page with `offline.html`.
This was found by reading the code, not reproduced on a device.

The refresh now stays due while hidden and `refreshOnReturn` catches up. This also
changes browsers: a hidden tab no longer reloads each minute, it reloads when shown.

### Correction, 2026-11-07: `timerIncrement`'s hidden guard is app only

The entry above changed browsers too: a hidden tab stopped reloading each minute. The
owner rejected that. The guard now also requires the `in-app` class on `<html>`, so a
hidden browser tab reloads every minute as before, and only the app waits for
`refreshOnReturn`.

### Correction, 2026-11-07: the API page's Back link is for browsers too

The first entry made the link app only. The owner wants it on the website as well, so
the `APP_CLIENT` condition is gone and it shows for every reader. The script is now
`static/js/api-back.js` and the id `api-back`. The FAQ opens this page in a new tab
with no history, so a browser reader arriving that way goes to the start page.

*Hidden until launch, 2026-11-07:* owner's decision, reversing "the table is public from the deploy" of 2026-11-06. `/subscriptions/` and
the profile status show nothing before `HOLDING_PUBLIC_FROM`. A date rather than a switch, so a forgotten flip cannot hide the launch.
`syncholdings` keeps recording, which the no-wait rule needs. To show it earlier, set the constant to an earlier moment.

## website/templates/snippets/app_safe_area.html: a safe area on every app page (2026-11-07)

A reader reported that the API page's Back link cannot be tapped and asked for a safe
area at the top and bottom of every screen, coloured like the current page.

**Cause, from reading the code; not reproduced on a device.** The Swagger page extends
drf-spectacular's template, whose viewport has no `viewport-fit=cover`, and it did not get
`base.html`'s padding. Capacitor's iOS default is `contentInsetAdjustmentBehavior = never`
(`CAPInstanceDescriptor.m`), so the page starts at the screen's top edge. The link is 48 px
tall at `top: 0`, inside the 59 pt status bar of a Dynamic Island iPhone. The reporter's
platform is not known. On Android, a page without `cover` gets the decor view's native
padding (`SystemBars.java`), so the link should have been clear of the bar there.

**Sites of the same fault, all fixed in the one snippet:**
- The strips: `body` padding alone left them transparent once a page scrolled, so content
  ran behind the clock. The screenshot test had worked around this with its own cover
  (mobile logbook, 2026-11-02); that cover is now redundant but harmless. `body::before`
  and `::after` are opaque and fixed.
- Sticky and fixed elements ignore `body` padding: the address toolbar, `#scroll-to-top`,
  `.alert.fixed` from `site.js`, toasts and modal dialogs each take the inset themselves.
- Tall dialogs. `top`/`bottom` narrow the area a dialog centres in, but one taller than
  that area still rides up by half the excess, so `max-height` is capped as well. The swap,
  dust sweep and alerts modals set their own caps, which the snippet has to repeat.

**Colour.** The top strip takes the header's colour and the bottom one the footer's where
the page has them, otherwise the body's, so a strip follows the theme with no script. The
status bar icons are still chosen from the body colour in `statusBar.ts`. That stays right:
`style.tw.css`'s 57 themes were checked with `isDark`'s formula, and none has base-100 and
base-200 on different sides of its threshold. A scrolled page therefore shows the footer's
colour in the bottom strip over base-200 content.

**Why the web layer rather than the shell.** The reporter suggested wrapping the root.
`ios.contentInset` and `SystemBars.insetsHandling: native` would do that for every page, but
the strips would then be native views that do not follow the theme, and it needs a store
review. This reaches readers with a deploy and needs no `app.js` rebuild. Inline rather
than in `style.tw.css` for the reason `base.html` already had: the Tailwind rebuild is
pinned and asked about separately.

**The API pages load `app.js` in the app**, as `404.html` does, so the status bar icons are
set for their light background; before this a dark theme left a white clock on `#fafafa`.
They also get a second viewport meta, since the package's cannot be edited: the last one
wins in browsers and in Capacitor's own check. `redoc` gets the same head (and now has its
own template) but still no Back link.

**Pages without the snippet.** `500.html` and `500r.html` render without context processors,
and `401`, `403_csrf` and `503r` have no `APP_CLIENT` either, so they cannot tell the app from a
browser, and browsers must stay unchanged. Their content is centred, so it stays clear of the bars. `offline.html`
has its own padding and does not scroll.

**Known limit.** With an Android WebView below 140, `SystemBars` pads the decor view and
`env()` is 0, so the strips there are native and keep the window's colour. Not checked on a device.

**Tests.** `functional_tests/test_app_safe_area.py` sets real insets through CDP's
`Emulation.setSafeAreaInsetsOverride`, so `env()` resolves in Chrome. With the snippet
emptied, the three Back link tests fail (`0 != 59`). Chrome is not WKWebView: this proves
the layout, not how iOS hit-tests the status bar.

### Correction, 2026-11-07: Redoc gets the Back link, and its strips were transparent

The owner wants the link on Redoc too, in the app and in browsers, which reverses the "not
done" in the first entry about the link. The link, its style and its script are now shared
partials under `templates/api/`.

**A bug in the entry above.** The package's Redoc page sets no background, so `background:
inherit` made both strips transparent and content ran behind the clock, while the status bar
read transparent as dark and chose white icons on a white page. The test passed because it only
compared the strip with the body, and both were `rgba(0, 0, 0, 0)`. `redoc.html` now sets a
white body, invisible in browsers, and the test requires an opaque strip.

**`{% block body %}` is replaced, not extended.** Redoc's sticky menu sits at `top: 0`, so the
sticky link would cover it. `scroll-y-offset="#api-back"` moves the menu below the link, and it
must be on the tag when the bundle runs, which `block.super` does not allow. `schema_url` and
`redoc_standalone` are the package's context names; `test_redoc_has_a_way_back_with_no_inline_script`
fails if an upgrade renames them. The package's `REDOC_UI_SETTINGS` branch is dropped with it; this project
sets none, and that branch's script would be inline, which the CSP forbids.

Redoc measures the offset once, at load. On an Android WebView of 140 or above, `env()` may
still be 0 then (`SystemBars` learns about `cover` at `onPageCommitVisible`), so the phone
menu could open up to one status bar too high under the link. From reading the source; not seen.

`#scroll-to-top` also takes the right inset now: in landscape a notch can sit on that side.

**Audit of what the snippet does not reach, 2026-11-07, from reading the code:**
- `static/auth_terms.html`: `signup.html` links it, and `links.ts` opens a same-site
  `target="_blank"` in place. It is a static file, so it has no safe area and no way back on
  iOS, and it has no viewport meta at all. **Open.**
- `AppLockSettingsActivity` sets no insets while target SDK 36 forces edge-to-edge on Android
  15 and above. AppCompat's action bar normally handles the top; not checked on a device.
- iOS's App Lock settings pin to `safeAreaLayoutGuide`, and its lock cover centres its button.

## website/templates/terms.html, static/auth_terms.html: the Terms page is a site page (2026-11-07)

The owner chose this over the in-app browser sheet, closing the first open item in the audit
above. `/terms/` extends `base.html`, so it has the header, footer, themes and safe area. The
wording is unchanged: the rendered text was compared with the old file and is identical, including
the Contact section's "our Privacy policy", which reads oddly on this page and was left for the owner.

`static/auth_terms.html` stays as a short meta-refresh page, so `/auth_terms.html` keeps working
with no nginx change (`favicon.conf` aliases it). A 301 in nginx would be cleaner but needs the
nginx role run alongside the deploy. The sitemap now lists `/terms/`.

**A second fix in `account/signup.html`.** Its "Privacy Policy" link pointed at `auth_terms.html`,
so readers agreeing to the policy were shown the terms. It now follows `base.html`: `asm_privacy`
in the app, `auth_privacy.html` in browsers.

**Found, not fixed.** `core.views.html_file` renders `static/<filename>`, which is in no
template directory, so through Django both `/auth_terms.html` and `/auth_privacy.html` raise
`TemplateDoesNotExist`. Production never reaches it, because nginx's exact locations answer first.
`/auth_privacy.html` in the app is still a static page; the app links `asm_privacy` instead.

`app_safe_area.html` also sets `scroll-padding` on `html` (same date): an in-page anchor otherwise
landed behind the top strip. `test_anchor_jump_lands_below_the_top_strip` fails without it.

### Correction, 2026-11-07: Terms wording and `core.views.html_file`

The owner asked for both items left open above. The Contact section of `terms.html` now says
"about these Terms of use" instead of "our Privacy policy". The effective date was left as it is,
as the change does not alter what a reader agrees to.

`html_file` now reads the file through `staticfiles.finders` rather than rendering a template, so
`/auth_terms.html` and `/auth_privacy.html` work through Django, as on a machine without nginx. The
old unit test mocked `render` and asserted the broken call, which is why it never failed.
Production is unchanged, as nginx's exact locations still answer first.

## wallet/src/app/statusBar.ts, app_safe_area.html: the reporter's second round (2026-11-07)

The reporter confirmed on an iPhone that the top strip is better and the Back link works, so the
inferred cause above held, for iOS at least. Two more requests.

**Status bar lost after the API page. A regression from this work.** Loading `app.js` on the API
pages made them set dark icons for their light background, as intended. Back then restores the
previous page from the back-forward cache: no script reruns, so nothing set the icons back. On a
dark theme that left a dark clock on a dark strip. `installStatusBar` now also syncs on `pageshow`.
`test_page_restored_from_the_back_forward_cache_syncs_the_status_bar` failed before the fix. It drives
the real `app.js` against a fake native bridge and fires `pageshow` by hand, because a real Back in
Chrome reloads the page and passes either way. `app.js` is rebuilt, so this reaches readers
with a deploy.

**Bottom strip: no hard cutoff.** It is now the page's colour under a fade (`mask-image`) with a
slight `backdrop-filter` blur, 1.5 times the inset tall so the fade can be seen, and `pointer-events:
none`, since content now shows through it. It takes the body's colour everywhere: most of a page's
scrolling is over the body, and the footer's colour was the visible band in the reporter's screenshot. At the very end
of a page it therefore tints the footer slightly. The top strip stays opaque, as the clock needs it.
The look has not been seen on iOS; Chrome only.

## website/core/permission_providers/holdings.py, core/views.py: holding terms public at 20:30 CET (2026-11-08)

The owner moved the reveal of the holding section (subscriptions page) and the profile's holding
status from 00:00 UTC on 2026-11-09 to 20:30 CET on 2026-11-08, which is 19:30 UTC. Access itself
still starts at `HOLDING_START`, 00:00 UTC on the 9th. Between the two, a profile holding enough shows
the amount and "<tier> from November 9, 2026", because `_available_from` returns `HOLDING_START`.

**The cache would have hidden the reveal.** Production answers `/subscriptions/` with
`cache-control: max-age=5310` and no cookie (checked with curl the same day), so `cache_page` keeps a
copy for about 88 minutes. A copy rendered just before the reveal would have been served until about
22:00 CET, and the same was true of the original 00:00 UTC plan. `SubscriptionsView.cache_key_prefix`
now adds `holding` to the key once `holding_terms()` is not None, so the first request after the
reveal renders fresh. Before the reveal the key is unchanged; other static pages keep theirs.

The test checks the key, not a cached response, because under `automated_tests` every response sets
the CSRF cookie again, and Django's `UpdateCacheMiddleware` never caches a response that sets a cookie
while varying on Cookie. A test client request is therefore never cached, and a client-level test
passed with the fix removed.

### wallet/src/app/statusBar.ts: resync when the phone switches light/dark (2026-11-08)

Found by the mobile repository's new Appium test
(`test_system_dark_mode_keeps_the_status_bar_readable`, Functional Android run of
2026-11-08): with no saved theme, the site's default theme follows the phone, so
switching the phone to dark mode darkened the page with no `data-theme` change and no
`pageshow`. Nothing resynced, and the status bar kept dark icons ("LIGHT") over a
dark page. `installStatusBar` now also listens to
`matchMedia('(prefers-color-scheme: dark)')` changes. Optional chaining because jsdom
has no `matchMedia`. `app.js` rebuilt; only the main chunk changed
(`app-main-Bg1n3y9J.js` -> `app-main-iqhNXdYg.js`). The new functional test
(`test_app_safe_area.py`, CDP `Emulation.setEmulatedMedia`) failed with the old
`app.js` and passes with the new one. Needs a deploy, no store build.

### website/static/js/index.js, checked bundles kept whole in the app (2026-11-08)

Correction to "checked addresses in the app (2026-10-31)" above. Storing a textarea
search one entry per address lost the bundle. A reader who came from the Flutter app
reported it (capacitor handoff, 2026-11-08): "It saves all my wallets, but I can only
click on one and then the others disappear… I don't want to have to copy and paste every
wallet, each time I open the app." The user asked for the old bundles to come back,
presented however suits best, not necessarily Flutter's way.

- A search of two or more valid entries is stored as **one** entry, joined by commas
  (`A,B,x.algo`), with repeats in it dropped. One valid entry is stored as before. The
  separate addresses are no longer stored as well, which would fill the 20 slots.
- `isRememberable` accepts such a bundle only when every part is an address or `.algo`
  name, so the read-side filter still drops anything else.
- Repeats are found by `entryKey` (the parts sorted), so the same bundle entered in
  another order moves to the top instead of taking a second row. The newer order is kept.
- The row shows `Bundle of N: ABCD…WXYZ, x.algo, …` in `font-semibold`. `data-entry`
  holds the whole entry, and a typed fragment of any address finds the bundle. The ✕
  forgets the whole bundle.
- Tapping a bundle swaps in the textarea, fills it one entry per line, copies it to the
  hidden `bundle` field, and clicks Track. Unlike a single row, which only fills the input,
  one tap opens the bundle. The submit handler then moves the bundle to the top.
- The server keeps the first `MAX_BUNDLE_SIZE` (5) entries of a longer bundle without an
  error (`_normalize_collection`), so a longer Flutter bundle opens with its first five.
- No new CSS classes (`font-semibold` was already in `style.tw.css`).

### wallet/src/app/flutterAddresses.ts, Flutter bundles seeded whole (2026-11-08)

Correction to "seeding from the Flutter app (2026-10-31)" above. A multi-address Flutter
entry is no longer split. `validEntries` keeps its valid parts as one comma-joined
bundle, the format `index.js` now stores (entry above).

Installs seeded before this already have the split addresses and `asastats.flutterSeeded`
set. The native plugin only reads `flutter.address` and never removes it, so the bundles
can still be read. A second flag, `asastats.flutterBundlesSeeded`, gates the seeding:

- Neither flag set: as before, the app's own entries first, then Flutter's, now with bundles whole.
- Only the old flag set: just Flutter's **bundles** are added, and they go on **top**.
  The single entries were copied already, or the reader forgot them with ✕. The bundles
  go first because they are what such a reader is missing. Below the app's own entries,
  a full list of 20 would drop them.
- The split addresses already in such a list stay, because nothing tells them apart
  from addresses the reader checked alone. ✕ removes them.

`app.js` rebuilt; only the main chunk changed (`app-main-iqhNXdYg.js` ->
`app-main-g3_QmsOX.js`). Needs a deploy, no store build.

## deploy/roles/postgresql/templates/pg_backup_rotated.sh: weekly and monthly backups never ran (2026-11-09)

Found by againer's restore drill (againer `docs/logbook.md`, "deploy/roles/postgresql/:
backup and restore drill"), which uses a copy of this script. `HOUR_OF_DAY` comes
from `date +%H`, which is zero-padded ("04"), and the weekly and monthly checks
compared it as a string with `= 4` and `= 3`. Those never match, so in those
slots the script fell through to an hourly dump. Only the daily slot (19)
worked, because it has two digits. Retention on the servers was therefore 24
hours of hourly dumps plus 8 daily ones, never the weekly (5 weeks) or monthly
copies. The comparisons are now `-eq` (test's `-eq` reads "08" as decimal).
Checked with a stubbed `date`: Friday 04:00 makes a `-weekly` folder, the 1st at
03:00 a `-monthly` one, any other hour an hourly one. Takes effect on the next
provisioning run that copies the backup files (`postgresql` role, backup tasks).
The servers' backup folders hold no weekly or monthly copies until then.

## website/static/js/pullrefresh.js, website/templates/snippets/app_pull_refresh.html: pull down to refresh on the address pages (2026-11-10)

The owner asked for pull-to-refresh on the address page in the app. Neither
WKWebView nor Android's WebView has it built in (Chrome's comes from the browser,
not from the WebView), so a pull did nothing; on iOS the page only bounced.

**Built in the page, not in the app.** Two ways were weighed. A native control
(`UIRefreshControl` on the WebView's scroll view on iOS, `SwipeRefreshLayout` on
Android) looks exactly like the system's. But it needs a store build and review
on both platforms. It also acts on every page unless the native code checks the
address, and on Android it fights with boxes inside the page that scroll on
their own. The same trade-off left out the iOS swipe-back gesture on 2026-11-07.
The script ships with a deploy and can be tuned after readers try it.

**App only, both address designs.** Two gates: the snippet renders nothing
without `APP_CLIENT`, and the script returns at once without `in-app` (which is
also what makes it testable under Jest). App pages have their own `cache_page`
entries (`app_cache_prefix`), so a browser never gets the app's HTML. Bundle
pages use the same templates, so they have it too.

**The reload is `address.js`'s `reloadPage`.** It records the open sections
first, as the auto-refresh does, so the reader comes back to what they had open.
That is why the snippet comes after `address.js` in both templates;
`core/tests/test_appclient.py` asserts the order. Without `reloadPage` the script
falls back to `location.reload()`. The page is cached for `CACHE_TTL_ADDRESS`
(60 s): a pull within a minute of the last render gets the same figures. That
matches the server's refresh period and the auto-refresh's minute, and was left as is.

**When a pull starts.** One finger, the page at the very top (`scrollY <= 0`;
iOS goes negative while bouncing), no open `<dialog>`, not on a form field, and
not inside a box that is itself scrolled down (the pull belongs to that box).
The first move must be downward and more down than sideways, or it is a scroll
or a swipe. A second finger, an upward first move or the page scrolling cancels
the pull. The listeners are passive and never call `preventDefault`: the page
keeps scrolling smoothly, and on iOS the system bounce stays visible under the indicator.

**Numbers.** The indicator moves half as far as the finger (`DAMPING` 0.5), is
ready at 64 px (128 px of finger travel, close to UIKit's feel) and stops at
96 px. These were picked by eye, not measured on a phone.

**Indicator.** A round button with a circular arrow, in the theme's colours. It
turns `--color-primary` when ready and spins after release until the page goes.
It sits at `z-index` 9998, under the safe-area strip (9999), so it slides out
from behind the strip. `dragging` turns the transition off so it follows the
finger. `pageshow` clears it, so a page restored from the back-forward cache
does not keep spinning. The style is inline in the snippet like the safe area,
so no Tailwind rebuild was needed. CSP allows inline styles, not inline scripts,
hence the separate file.

**Tests.** Jest `javascript_tests/pullrefresh.test.js` (100 %). Functional
`functional_tests/test_app_pull_refresh.py` sends real touches through CDP
`Input.dispatchTouchEvent`. A long pull reloads and keeps the open section; a
short one does not; a pull lower down the page does not; a browser gets nothing.
Both the reload test and the scrolled-page test were run without the feature
and failed. Not tried on a phone: how it feels next to the iOS bounce, and
Android's stretch overscroll, are the things to look at.

## website/core/tests/test_appclient.py: the every-page safe-area check scans nothing (2026-11-10)

Found while adding the pull-refresh tests.
`test_core_appclient_every_page_knowing_app_client_has_the_safe_area` walks
`Path(settings.BASE_DIR) / "templates"`. `BASE_DIR` is `website/config`, and
`website/config/templates` does not exist, so `rglob` yields nothing and the test
passes without checking anything. Not changed (not asked); the pull-refresh
test uses `Path(__file__).parents[2] / "templates"`.

**Correction, 2026-11-10 (owner asked for the fix):** the test now walks
`Path(__file__).parents[2] / "templates"`, the real template folder. It scans
`base.html` and `404.html`, the two pages that build `<html>` and know
`APP_CLIENT`. Both include the snippet, so it passes. With the include taken
out of `404.html` it failed, so it now checks something. The `settings` import
it used is gone.

## deploy/roles/gunicorn/tasks/main.yml, deploy/roles/redis/tasks/web_cache.yml, deploy/roles/projectsetup/tasks/project_services.yml: units kept enabled on every run (2026-11-11)

After the owner rebooted both servers on 2026-11-11, www answered 502: nginx was
up and gunicorn was not. `systemctl is-enabled gunicorn-production_website` on
liveserver said `disabled`, and the boot journal had no lines for the unit
before the owner's manual `systemctl start` at 06:57. It was simply never
started at boot.

These three units were enabled only by the handler their template task
notifies. A handler runs only when the unit file changes, so once the file
existed, no provisioning run looked at whether the unit was still enabled. How
production's gunicorn came to be disabled is not known (a manual `disable`, or
a unit installed before the handler enabled it); the role could not have
noticed either way. Each role now has a task that sets `enabled: true` on every
run. It sets no `state`, so when the service starts or restarts is unchanged:
the handlers still do that. Molecule's verify now asserts gunicorn is enabled as
well as running (the web cache was already checked). Not run: Molecule runs in
GitHub Actions only.

The odd-looking 502 page is a separate, older issue: nginx's `error_page 500 502 504`
serves `templates/500.html` as a file, and since `708f415` (2026-08-23) that file
is a Django template, so its `{{ }}` and `{% include %}` show raw. Not changed.

**Correction, 2026-11-11 (owner):** gunicorn was disabled by a manual switch on
the server, not by anything the roles did or failed to do. The three
"keep enabled" tasks were not needed and the owner removed them; the handlers
alone enable the units again. Molecule's assertion that gunicorn is enabled as
well as running stays.

**Correction, 2026-11-11, later (owner):** the gunicorn and permissions-updater
tasks are back, now as "Ensure … is running and enabled" (`state: started`,
`enabled: true`): a provisioning run also starts a unit someone stopped by
hand, not only one left disabled. They run after the code, venv and migrations
are in place (gunicorn role after projectsetup; `project_services.yml` last in
projectsetup), and the handlers still restart on a unit change. The web-cache
Redis task was not restored.

## website/core/management/commands/rendererrorpages.py, deploy/roles/nginx/templates/site_server_block.conf: nginx serves rendered error pages (2026-11-11)

After the 2026-11-11 reboot, the 502 page showed `{% include "snippets/error_style.html" %}`
as text, with no styling. nginx's `error_page` locations have always served
`404.html`, `403_csrf.html`, `500.html` and `503r.html` straight from
`templates/`, unrendered. Until `708f415` (2026-08-23) that was invisible: the only tags
were inside attributes (`content=`, `href=`, `alt=`) and the CSS was inline, so
the page looked right. The only flaw was that the logo and button linked to the
literal `{{ WEBSITE_URL }}`. `708f415` moved the CSS into an `{% include %}`.
Served raw, that tag is text and the page has no style. The nginx config was
not wrong for years; it was the change to the template that made raw serving
show.

**Fix:** `manage.py rendererrorpages` renders the four pages with the context
`custom_server_error` uses (`WEBSITE_URL`, no request, so no app parts in
`404.html`) into `settings.ERROR_PAGES_ROOT`. That is `STATIC_ROOT / "errorpages"`, an
existing directory, at the owner's request. The projectsetup role runs it right
after `collectstatic` (which does not `--clear`, and runs first anyway), and
the four nginx locations use `root {{ site_path }}/static/errorpages/`.
projectsetup runs before nginx in the playbook, so on a first provisioning the
files exist before nginx points at them. Exact `location =` matches win over
`/static`, so these pages get no cache headers from the static locations. They
are also reachable at `/static/errorpages/*.html`, which is harmless.

The command writes only pages whose HTML changed (atomically, mode 0644 so
nginx can read whatever the web user's umask) and prints
"N error pages written to …". The deploy's `changed_when` reads that line.
`core/tests/test_commands.py` asserts the page list equals the nginx config's
`location = /….html` entries, so a page added to one and not the other fails.
Molecule's verify fetches `/500.html` from nginx and fails if template names are
left in it. Not run: Molecule runs only in GitHub Actions.

Rejected: putting the CSS back inline in `500.html` (owner chose rendering).
That would have copied the palette again, and `404.html`'s `{% if APP_CLIENT %}`
parts would still show raw when nginx serves a 404 itself.

Takes effect with the next provisioning run that runs projectsetup and nginx
(the `update-project-code` tag covers the render, but the nginx template needs the nginx role).

**Correction, 2026-11-11:** the render needs `create-scripts` as well. That task
writes `rendererrorpages.sh` and is not tagged `update-project-code`. A tagged
run is `--tags create-scripts,update-project-code,nginx-snippets`; a full run needs no tags.

## deploy/roles/nginx/tasks/setup_nginx.yml, setup_openresty.yml: openresty, not nginx, starts at boot (2026-11-11)

After the 2026-11-11 reboot of liveserver, `nginx.service` held ports 80/443 and
`openresty.service` kept failing with "Address already in use". Both units were
enabled: this role's "Enable nginx" task enabled the distribution unit, and
openresty was enabled by its package preset. Whichever started first at boot
won. A hand-made `/etc/systemd/system/nginx.service.d/override.conf` on the
server (no repo creates it) makes `nginx.service` run the OpenResty binary with
`pid /run/nginx.pid`, so the site kept working. But every deploy handler (this
repo's `nginx` and `projectsetup` roles, the backend's `apisite`) reloads or
restarts `openresty`, and the first deploy after the reboot failed at
"Reload openresty". The owner switched by hand: `systemctl disable nginx`, then
`stop nginx && start openresty`.

The role now disables `nginx` at boot (`setup_nginx.yml`) and enables
`openresty` (`setup_openresty.yml`, after its override is written, because
OpenResty is installed after `setup_nginx.yml` runs). Neither task stops or
starts anything, so a deploy does not take the site down; starting is left to
the "Restart openresty" handler as before. Molecule's verify asserts openresty
is enabled and nginx is not. Not run: Molecule runs only in GitHub Actions.

**Correction to "2026-09-27 — OpenResty/Lua runtime rationale" under
`deploy/roles/nginx/tasks/setup_openresty.yml`:** the role overrides
`openresty.service` (`nginx_service_override.conf` →
`openresty.service.d/override.conf`), not `nginx.service`. The deploy repos use
the `openresty` unit, not `nginx`. Believed the other way round until 2026-11-11.

## website/core/permission_providers/holdings.py - `PACT_FARMS`, the fifth farm (2026-11-12)

Pact opened a new ALGO/ASASTATS farm, app 3767131033, on the LP token 3684485531. The discovery bot added it to `_PACT_FACTORY_ASC_APPS` in the dapps repository as `(3684485531, True)`. Read on Mainnet on 2026-11-12: its `input_assets` holds that one asset, its approval program is byte for byte the one of 3736990647 (the factory farm already listed), so the keys are `staked` and `total_staked`. `total_staked` was 0 and no account had opted in, so no holder's timeline had broken yet. Rewards run until 1810125240 (2027-05-12 UTC). The row has to be live before 2026-11-16 UTC: from then on a holder who stakes into an unlisted farm waits 30 days.

## website/api/vestige.py, website/api/urls_vestige.py - Vestige-compatible current prices (2026-11-16)

Vestige closes its services on 2026-12-31 and ASA Stats said publicly that it may help builders with a price API. `GET /api/vestige/assets/price` is Vestige's v4 `GET /assets/price` under another base URL, so a builder changes `https://api.vestigelabs.org` to `https://www.asastats.com/api/vestige` and nothing else. The one developer who had answered by today calls exactly this, one asset in USDC, "to get current price of the asset". The plan and the evidence are in the workspace's `priceapi/HANDOFF.md` (section 9) and the responses saved from Vestige on 2026-11-15 in `priceapi/vestige/`, four of which are copied to `api/tests/fixtures/vestige/` because they cannot be fetched again after the closure.

**What "compatible" means here:** the parameters, the bare JSON array in request order, the keys in Vestige's order, the types (floats, never null), zeros for an asset nobody can price, and the refusals: 422 with FastAPI's body for a missing `asset_ids` or a parameter that is not a number, 400 `Invalid asset list`, 406 `Too many assets`. The contract tests compare ours with the saved bodies. The values are ours: the engine's live price (`internal/prices/latest/`, scope `prices:read`), `confidence` 1.0 or 0.0 because we have no such measure, `total_lockup` the units in the pools we price from (0.11 goBTC where Vestige said 2.02). The description in the API docs says all of that.

**Decided by the user:** no key, 60 requests a minute per IP (Vestige allowed 120, burst 180), the `/api/vestige/` prefix on the main host so no DNS or certificate work, denominating assets 0 and 31566704 only. Ours alone: a `network_id` other than 0 and another denominating asset are refused with 400 and a sentence, since what Vestige answered there was never recorded; more than 100 assets is the 406.

**It is not a DRF-shaped API view on purpose.** No authentication classes (a stale `Authorization` header from a wallet must not turn into a 401), JSON only, and refusals built by hand instead of raised, because DRF's exception bodies are not Vestige's. `Access-Control-Allow-Origin: *` is set by the view on every response, refusals and 429 included: several callers are browser wallets, and the site-wide `corsheaders` configuration allows no foreign origin. A GET without custom headers needs no preflight.

**The throttle keys on `X-Real-IP`.** nginx sets that header itself from the peer address, while it appends to `X-Forwarded-For` whatever the client sent, and DRF's default identity is the whole forwarded string when `NUM_PROXIES` is unset, so a caller could reset its count with a made-up header. `X-RateLimit-Limit` and `X-RateLimit-Remaining` are Vestige's header names. Every request counts, refused ones too. In nginx the path falls in no `limit_req` location (those match single-segment paths and address-shaped API reads), so this throttle is the only limit; it needs the Redis cache, and under development's `DummyCache` it never refuses.

**Three seconds of cache** (`VESTIGE_PRICE_CACHE_SECONDS`), keyed on the denomination and the exact list of ids. The user's requirement is that the current price is "absolutely fresh", and the engine reads the collector's live pool cache on every call; three seconds is about one Algorand block, so nothing a caller could have seen is skipped, while many wallets asking for the same asset in the same block cost the engine one request. The engine API has nine workers and every call holds one while it waits. A failure is never cached.

**The schema shows the path with a trailing slash** (`/api/vestige/assets/price/`), which is how drf-spectacular prints the optional slash of the pattern. Both forms are served; Vestige's has none.

**Adding another Vestige path** is a row in `VESTIGE_PATHS`, a view on `VestigeView`, and a saved response in the fixtures. Candles are the likely next.

**Not built:** a higher limit for a caller who sends a token.

## website/functional_tests/test_custom_login.py - `WalletHandoffTest` no longer asserts the Sign in button (2026-11-17)

`test_it_comes_back_when_the_connection_lands` failed for the user and here: three runs of three at first, then about one in six. The failing line was the last one, `auth-button-pera` displayed.

The test stands in for a connection by setting that button's `style.display` to `block` by hand, which is the cue `authmodal.js` watches. But the click on `connect-button-pera` before it starts a real Pera connect, and `wallet/src/walletComponent.ts` rewrites all four buttons on every wallet state change: `authBtn.style.display = isConnected && isActive ? "block" : "none"`. Nothing is connected in the test, so whenever the wallet's state changed after the test's script ran, the button was hidden again before Selenium read it. The dialog had come back on the wallet tab in every failing run (state printed at each step), so the handoff worked and only the test's own stand-in was undone.

First guess, wrong: the dialog's fade-in making the panel "not displayed" to Selenium. Waiting for it changed nothing; the failing wait was the button's, and it timed out after ten seconds.

The assertion on the button is removed. What the test is about, the dialog open again and on the wallet tab, is still asserted. In real use the wallet package reveals the button itself, so there is no race for a reader.

## website/utils/constants/apiv2.py - VESTIGE_ASSET_PRICES_DESCRIPTION says what the price is (2026-11-17)

The sentence on `price` now says it is the reserve ratio of the asset's on-chain pools before fees, and that it can sit a fraction of a percent from exchange prices.

Why: on production our prices in USDC ran about 0.57% under Vestige's, and Coinbase, Binance and Kraken sided with Vestige. We tried every on-chain valuation the engine has (the reserve ratio, the site's `Carrier.unit_price`, middle prices over the site's pool set) on liveserver at one moment; none closed the gap. Vestige's own `/pools` reserves for USDC/ALGO pool to 12.557 ALGO per USDC, our number, while its price endpoint said 12.484. So the gap is between the on-chain market and exchange-like prices, not a defect in our pools; a reader should be told rather than surprised. Evidence: `priceapi/PROGRESS.md` in the workspace, "Live comparison on liveserver"; the engine side is in `backend/docs/logbook.md` under `engine/prices/live.py`.

## website/utils/userhelpers.py - `check_authorization_transaction` reads a list (2026-11-18)

`/profile/authorize/check/` returned 500 in production (`AttributeError: 'list' object has no attribute 'get'`, gunicorn log of 2026-11-16). `utils.clients.search_transactions` was changed to page through the indexer itself and return the full list of transactions, but this function still treated its result as one indexer page (`results.get("transactions")`, `next-token`, a `next_page=` argument), so every call failed. It now loops over the returned list; the tests mock the list.

Also in that log, `Not Found: /@id/__vite-browser-external:` (2026-11-17 23:42, 2026-11-18 00:24): an internet scanner probing for exposed Vite dev servers with a JavaScript injection payload. We run none, Django answers 404, nothing to fix.

## website/daovoting/ and website/core/dao_provider.py - read-only DAO voting pages (2026-11-22)

Step 2 of the DAO voting plan's §3 (workspace `dao-voting/IMPLEMENTATION-PLAN.md` §6): `/dao/` (sessions, newest
first, with phase, turnout and quorum progress), `/dao/session/<id>/` (rounds and countdown, proposal and snapshot
hash checks, option totals, every seat's ballot) and `/dao/governors/` (every seat with votes, eligible ASASTATS of
the latest session with ballots, sessions voted in). `/dao/session/<id>/proposal.md|snapshot.json` serve the published
files byte for byte so anyone can hash them. Not built here: the vote panel and `voteBridge.ts` (plan step 4).

- **Provider, like the permission provider.** `settings.DAO_PROVIDER` names the backend; empty (the default) gives
  `DaoProvider`, which says "not available" on every page. The ASA Stats backend is
  `core.dao_providers.votingdapp.VotingDappProvider`. It is not the default because the voting-dapp submodule is not
  registered in this repository yet (2026-11-22): production would fail to import it. Turn it on with
  `DAO_PROVIDER=core.dao_providers.votingdapp.VotingDappProvider` once the submodule is deployed.
- **Network.** `DAO_NETWORK` (default `mainnet`). Mainnet's `VOTING_APP_ID` is `None` until the DAO approves the
  deploy, so on mainnet the pages say "not available". Algod comes from the permission dApp's `.env`
  (`algod_address_<network>`), the file the permission provider already reads.
- **Reads** are the voting dApp's own readers (`session_values`, `session_ballots`, `app_global_state`) and the
  permission dApp's `permission_dapp_values_from_boxes` (votes are the first value; seats are addresses with votes > 0).
  Each is cached `DAO_CACHE_SECONDS` (30) under a key with network and app id. Reading every permission box is the
  expensive one (139 seats with votes on testnet, more boxes in all).
- **Published files.** Nothing on chain says where the proposal text and the snapshot file live; the review's
  proposal to commit them to the dao-discussion repo was never accepted. So the provider reads
  `DAO_DOCUMENTS_DIR/<session id>/proposal.md` and `snapshot.json` (empty setting = not published here), and the page
  says whether each matches the sha256 on chain ("unset" before the seal, "missing", "match", "differs"). The proposal
  is shown through `linebreaks` (escaped), not rendered as Markdown.
- **Phases** follow the contract's asserts: status 0 before the snapshot round is "snapshot", after it "review",
  and once the start round has passed "lapsed" (the contract refuses both the seal and votes then; testnet session 2
  is one, found by the first real read). Status 1 is "sealed", "voting" or "ended" by the start and end rounds.
- **Weights shown** for a seat that has not voted are `min(votes × 10⁶, eligible)` with today's votes, as `vote`
  would compute them; for a voted seat the ballot's own `max_votes` and `weight`. Turnout share is the sum of the
  totals over the sum of those weights; quorum share is the sum of the totals over `quorum` (as `finalize`).
- **Seats** link to the address page on mainnet only. No NFD names: the site has no address-to-name lookup.
- **`dao` is now a reserved path:** `is_system_reserved_url_path` reads `config.urls`, so no new bundle can be called
  `dao`; a bundle that already had that name would be hidden behind these pages (not checked in production's data).
- Checked against testnet app 775947805 on 2026-11-22: 2 sessions (1 passed, 2 lapsed), 139 seats with votes.
- Tests: `daovoting/tests/` (fake provider `daovoting.tests.fakes.FakeProvider`, 100 % of the new modules;
  the votingdapp provider tests skip when the submodule is absent) and `functional_tests/test_dao_pages.py`. No
  integration test: the pages do not call the engine, and the integration suite starts the engine.

## wallet/src/voteBridge.ts, wallet/src/voteBootstrap.ts, website/daovoting/panel.py, website/templates/daovoting/_vote_panel.html - the vote panel (2026-11-22)

Step 4 of the DAO voting plan's §3 (workspace `dao-voting/IMPLEMENTATION-PLAN.md` §6): on `/dao/session/<id>/`, a
signed-in user sees one card per seat they hold and, while voting is open, signs the Voting dApp's `vote` call from it.
Authentication only decides what the page shows; the on-chain call is the authority, and the card says so to visitors.

- **Which seats.** `panel.linked_seats`: the user's `LinkedAddress` rows with `chain="algorand"` whose address has
  votes in the Permission dApp. EVM-linked rows are left out on purpose: the seat would be their lsig counterpart,
  which use-wallet cannot sign for. Primary and secondary links both count: a seat is a fact about the address, and
  `vote` checks the signer, not the profile.
- **What a card shows.** Votes (Permission dApp), ASASTATS in the snapshot (the ballot box's `eligible`, the
  contract's own number), the weight it would get voting now (`min(votes × 10⁶, eligible)`, current votes as the
  contract reads them again on every vote), a note when the snapshot amount is below the votes' cap, and the seat's
  current ballot. Venue lines come from the published `snapshot.json` (the engine's `daosnapshot` output,
  `seats.<address>.venues`) and only when that file's hash matches the session box: a file that differs from what
  was sealed must not explain the number. Venue keys are shown as written (`gat 1047879402`), except `wallet` and
  `lp <token>`; the program names live in the engine, not here.
- **No panel in the `?live=1` partial.** The panel sits outside `id-dao-live`, so the 30-second poll never replaces
  buttons under a reader's finger; the card's "Your vote" refreshes on the next page load, the ballots table on the
  next poll (the provider caches ballots for `DAO_CACHE_SECONDS`).
- **The call.** `voteBridge.buildVoteTransaction`: an app call with the ARC-4 selector and uint64 arguments, the method
  signature taken from the committed ARC-56 file by `VotingDappProvider.vote_method()` and handed to the page in
  `data-vote-method`, so a contract change cannot leave a hand-written selector behind. Box references: `s`+id and
  `v`+id+seat on the dApp, the seat's 32-byte key on the Permission dApp (its `votes_of` box), and the Permission
  dApp in foreign apps; fee flat at twice the minimum for the inner call. All three match `dapp/network.py::vote`.
  The encoded transaction carries the dApp's own boxes as index 0 and the Permission box as foreign app 1 (checked
  by decoding in the test).
- **Signing.** `castVote` refuses unless the seat is among the connected accounts, then makes it the active account
  of the wallet holding it. The panel renders "Connect <wallet>" buttons for the wallets `/wallets/` lists *and*
  use-wallet knows (the list still carries Exodus, which has no adapter). The manager is the panel's own, on
  `data-network`: `createWalletManager` gained an optional network argument (default mainnet, every other caller
  unchanged). use-wallet 5 does not persist the active network unless `persistNetwork` is set, so a testnet manager
  here cannot switch the swap or sign-in pages to testnet. Not tried: whether Pera signs a testnet call while
  connected in this mode.
- **`window.asastatsVote`.** The click handler reads it at click time; `initVotePanel` keeps one that is already
  there. The functional tests install a stub after load and assert what `castVote` was handed.
- **Bundle.** Rebuilt with `npm run build` (the build of the unchanged sources first reproduced the committed files
  exactly); `js/bundle.js`, `main` and seven shared chunks changed, the eight replaced chunks are removed. The new
  algosdk imports (`ABIMethod`, `makeApplicationNoOpTxnFromObject`) moved the shared chunks' contents.
- **CSS.** `style.tw.css` is pinned and not rebuilt: the template uses only classes that already exist in it
  (`my-3`, `sm:p-6` and `text-warning` did not, and were replaced).

## website/core/dao_providers/votingdapp.py — parallel box reads and longer caches (2026-11-23)

The first view of `/dao/session/3/` on testnet (testnet dry-run session, 86 ballots) took about half a minute. Every
box was one algod request, made in turn: the session's 86 ballot boxes (`session_ballots`) and the Permission dApp's
139 boxes for the votes column (`permission_dapp_values_from_boxes`), about 0.14 s each against
`testnet-api.algonode.cloud`: 12.5 s + 19.3 s. `DAO_CACHE_SECONDS` (30) let it expire between most visits, and
visitors arriving together each repeated the reads.

Now the provider lists the boxes once and reads them `READ_WORKERS` (16) at a time (`_box_values`), with the
voting-dapp's `_box_value`/`decode_ballot` and the permission-dapp's `deserialize_values_data`; neither submodule
changed, so the permission updater daemon is untouched. Measured against testnet: 86 ballots 2.3 s, 139 seats 2.7 s.

Caches: the Permission votes for `DAO_SEATS_CACHE_SECONDS` (600; they change only when the updater writes boxes).
A sealed session's ballots under a key made of the session box's status, voters count and totals, for
`DAO_SEALED_BALLOTS_CACHE_SECONDS` (86400): after the seal a ballot changes only through `vote`, and every vote
changes `totals` (a changed option moves weight) or `voters_count`. One exception, accepted: a seat voting again for
the same option with the same weight but a different `votes_of` (weight capped by its snapshot amount) changes only
its ballot's `max_votes`, which the page then shows stale until another vote. Before the seal (`status` 0) the
snapshot writes change ballots without touching the session box, so those keep the 30 s cache.

## website/daovoting/panel.py - `linked_seats` counts the authorized profile address (2026-11-25)

Testnet session 3 opened for voting, but governors saw no Connect buttons on `/dao/session/3/`. The panel took the
seats only from `LinkedAddress` rows. A governor whose seat is the authorized `Profile.address` from before the
wallet registry existed has no such row until they re-link it in the wallet flow (`walletauth/linking.py` creates the
primary row only then; `walletauth/signals.py` never creates it). For them the panel said "None of the Algorand
addresses linked to your profile holds a governor seat" and drew neither wallet nor vote buttons. Governance itself
reads `Profile.address` (`Profile.votes_and_permission`, which requires `authorized`), so the panel now does the same:
`profile.algorand_address` is added when `profile.address` and `profile.authorized` are both set. An unauthorized
profile address (free text on the profile form) still does not count. The panel offers only the buttons; the contract
checks that the signer is the seat.

## wallet/src/walletAdapters.ts, wallet/src/voteBootstrap.ts - testnet chain id and a Disconnect button on the vote panel (2026-11-25)

Testnet session 3: a governor who had connected Pera on mainnet (to link the seat address) opened the testnet vote
panel and could not sign. Every `WalletManager` on the site persists to the same localStorage key
(`@txnlab/use-wallet:v5`), so the panel's testnet manager resumed the mainnet session, and the panel had no way to
drop it: Connect on an already connected wallet does not start a new session. Two changes:

- `createWalletManager(..., network)` passes `chainId` to Pera and Defly for testnet (416002) and betanet (416003)
  through `withChainId`. Without it the adapters send no chain id, so a session opened from the testnet panel was not
  asked for testnet. Mainnet adapters are returned unchanged, so every mainnet page behaves as before. Lute and
  Kibisis take no chain id.
- `renderWallets` adds a "Disconnect" button (`data-vote-disconnect`, hidden while nothing is connected); it calls
  `WalletManager.disconnect()`. Because the storage is shared, this also ends the wallet session the rest of the site
  had; the reader connects again there when needed.

The governor's way through: Disconnect, switch the wallet app to TestNet, Connect again on the panel.

## website/daovoting/templatetags/dao_tags.py, website/templates/daovoting/ - proposal as Markdown, "Your seat", grouped votes (2026-11-25)

Reported by the user from testnet session 3:

- **The proposal is Markdown but showed as plain text** (`linebreaks`). It is now rendered by `markdown-it-py`
  (new line in `requirements/base.txt`; it was already installed as a dependency of other packages, but never
  required here). CommonMark plus tables, `html=False`, so raw HTML in a proposal is escaped; markdown-it's own link
  check refuses `javascript:`, `vbscript:`, `file:` and non-image `data:` links. Links get `rel="nofollow noopener"`.
  Standard line handling, not `breaks`: the published proposals hard-wrap their paragraphs, and `breaks` would put
  a `<br>` in the middle of a sentence.
  - The site has no typography plugin (`.prose` only sets daisyUI colour variables), and Preflight strips list
    bullets and margins. So a core rule adds classes from `MARKDOWN_CLASSES`, using only utilities `style.tw.css`
    already contains (checked one by one), so no Tailwind rebuild is needed. A class not already in the CSS would do
    nothing until a rebuild.
  - markdown-it puts a fenced block's attributes on `<code>` and an indented block's on `<pre>`; `block` makes both
    render alike.
- **"Your seats" is now "Your seat"**: a governor holds one seat. The loop over cards stays: a profile can link more
  than one address, so in principle it can show more than one card.
- **Votes on the card use thousands separators** (`grouped` filter), like Weight. Votes are whole numbers, not
  micro-units, so `micro` does not apply. The ballots table's Votes column is unchanged.

## deploy/roles/projectsetup/tasks/environment.yml - the DAO_* keys in env_var_keys (2026-11-25)

After the deploy of `a9f0ce1`, `/dao/` said voting is "not available on this site yet" and every session page
returned 404. The role rewrites `website/.env` from `env_var_keys`, which had no `DAO_*` entry. Step 0.4 of
`dao-voting/testnet-dry-run/TESTNET-DRY-RUN.md` (workspace) asked for exactly this, but the keys lived only in a
hand-edited `.env` on the server, and this deploy dropped them. Without `DAO_NETWORK` the provider reads mainnet,
whose `VOTING_APP_ID` is None, so `available()` is False and `dao_session` raises 404. Now `DAO_PROVIDER`,
`DAO_NETWORK` and `DAO_DOCUMENTS_DIR` are on the list. Their values go in `deploy/.env.production`, which is
git-ignored and so never travels in a patch.

## website/templates/daovoting/_vote_panel.html, wallet/src/voteBootstrap.ts - the card says the vote is counted (2026-11-25)

After voting in testnet session 3, the user saw the vote in Totals but felt nothing on the seat card said so. The
card did show "Your vote: Option 1", but as a plain line, and the buttons still read "Vote Option N". Now a seat that
has voted shows the option as a success badge plus "counted in the totals". The chosen option's button is outlined,
reads "Option N (your vote)" and carries `data-vote-chosen`, and the others read "Change to Option N". It stays
enabled: voting the same option again is harmless, re-reads `votes_of`, and `test_a_refused_vote_shows_the_reason`
clicks it. `markVoted` does the same in the browser once a vote confirms, so the card is right without a reload. The
template and `markVoted` must produce the same labels.

*Correction, 2026-11-25, later:* "counted in the totals" next to the badge is removed at the user's request; the badge
alone marks the vote. `markVoted` no longer touches `[data-vote-counted]`, which no longer exists.

## website/templates/daovoting/index.html, website/templates/daovoting/session.html - "No quorum" (2026-11-26)

Testnet session 3 had quorum 0, and both pages said "Quorum 100 % reached" with a full bar, as if a quorum had been
set and met (`quorum_share` is 100 when there is no quorum, so the summary stays a number). The pages now say "No
quorum" when the session's quorum is 0, and the bar shows the turnout share of the possible weight instead. With a
quorum set, nothing changes.

## website/daovoting/, website/templates/daovoting/, website/core/dao_providers/votingdapp.py - weight from the lowest amount held while voting (2026-11-26)

The Voting dApp no longer has a snapshot (voting-dapp logbook, same date): a vote records only the option, the
admin writes each voter's lowest ASASTATS after the end round, and seals the final file after a review. The pages
follow:

- **Phases** are `upcoming`, `voting`, `weighing` (ended, weights written and reviewed), `sealed`, `passed`,
  `failed`. `snapshot`, `review`, `lapsed` and `ended` are gone with the snapshot.
- **Published files** are `proposal.md`, `final.json` (hash on chain at the seal) and `sofar.json`, the engine's
  `daosnapshot START … --to <latest>` output, published during voting so the page can show totals before any final
  amount exists. A seat's lowest amount so far can only go down, so those totals and weights are labelled "at most".
  Once any final amount is written, the on-chain totals are used and the so-far file is ignored.
- **Rows** are every seat with votes, not the seats of a snapshot; any of them can vote.
- **Abstain** is labelled in the options table and the rule line; the vote buttons keep "Option N", because
  `markVoted` in `voteBootstrap.ts` rewrites those labels and does not know about Abstain.
- The vote panel shows the lowest amount (so far or final) and the venues where it was found, from the final file
  when it matches the chain, else from the so-far file.
- `ROUNDS_PER_DAY` is 31,900, measured on testnet over session 3 (2.706 s a round).
- Nothing in `wallet/` changes: `vote(uint64,uint64)void` and its box references are the same, and the ballot box
  that the call now creates has the same name.

## deploy/site_playbook.yml - root check skipped in production (2026-11-28)

At the single-server cutover (step 9) play 2's root ping got the controller
banned by liveserver's fail2ban (maxretry 3 / 120 min): root login is off there,
and one ping offers several keys. The backend has had the same skip since
2026-11-24 (`rootcheck_skip`, backend `05b24c8` + `13a30e8`). Now the frontend
ends play 2 for hosts with `rootcheck_skip: true`, set for production.

Correction (2026-11-28, same day): the ban came from fail2ban's `sshd-ddos` jail,
not `sshd`. A client that offers too many keys is cut off before authentication
("Too many authentication failures"), and `sshd-ddos` counts those disconnects.
Same cause, so the skip still applies; check both jails when unbanning.

## website/api/prices.py, website/api/tiers.py - price history endpoints (2026-11-29)

Wiki requests #47 and #43 (plan: workspace `asastats_work/user_requests/PLAN.md`,
group D1). The engine half was already built for the price API
(`internal/prices/<id>/candles/`, engine e2af6b4). It builds candles on request
from the pricer's files, ≤5 ms per 1,000 candles, so the pre-built table the
plan named was not needed. The endpoint follows the priceapi design
(workspace `priceapi/HANDOFF.md` §4.1, §5.6) rather than the plan's
`/asas/<id>/history/`, which would also have sat next to the account routes.

- `prices/<id>/candles/`: token plus `CanAccessApiPermission`, named intervals
  only (the engine also takes seconds), limit 1–1,000 (the engine allows 3,000).
  `PriceTierThrottle` is per user at the band's rate (`PRICE_TIER_BANDS`:
  30/120/1,000 a minute) and enforced from day one regardless of
  `API_TIER_ENFORCED`, because it protects the engine's 9 sync workers.
- `prices/<id>/daily/`: no token, 1d for the last 30 days, 60/min per IP, any
  origin. The free version agreed with the user on 2026-11-29.
- `prices/<id>/chart/`: what the address page's asset-row chart calls. 7 days at
  1h or 1 year at 1d (user, 2026-11-29), 60/min per IP, same origin, not in the
  schema. Anything a page can fetch, anyone can fetch, so these ranges are
  effectively free as well. That was accepted.
- Each throttle has its own scope, so the chart, the daily candles and Vestige
  never use up each other's allowance.
- Cache: a range with an explicit `end` at or before `as_of` cannot change and
  is kept for an hour. Everything else is kept for 60 s. Refusals are never
  cached, so a newly priced asset appears at once. The engine's 400 and 404
  details pass through; anything else (no scope, a 5xx, the engine down)
  becomes 503 "Price service unavailable." and is logged.
- `RateLimitHeadersMixin` was taken out of `VestigeView` so the price views
  send the same headers. Vestige's behaviour is unchanged.
- The tier rates are published in `SPECTACULAR_DESCRIPTION` and checked
  against `price_band_for` by `test_published_tiers.py`.

## website/static/js/pricechart.js, website/templates/snippets/asas.html, website/templates/snippets/dynamic/asset.html - price chart in an asset row (2026-11-29)

Wiki requests #47/#43, group D1. Every asset row with a price gets an empty
`.pricechart` placeholder. The first time the row opens, `pricechart.js` fetches
`/api/v2/prices/<id>/chart/` and draws it. The placeholder is the same for every
reader, so the shared page cache stays shared.

- **Both designs.** Classic is the default layout (`DEFAULT_ADDRESS_LAYOUT`),
  so a dynamic-only chart would have missed most readers. Both designs wrap a
  row in `details.fitem`, so one delegated, captured `toggle` listener serves
  both (`toggle` does not bubble).
- **Inline SVG, not Chart.js.** The dynamic design deliberately ships without
  Chart.js (`test_the_money_column_does_not_ship_chartjs`), and a 300×80 line
  doesn't need it. Colours come from `currentColor` under `text-primary`, so
  the themes apply. Only classes already in the built `style.tw.css` are used,
  so no Tailwind rebuild was needed.
- **Currency.** The shared `cur` key, the same one both designs' switches write.
  The engine quotes ALGO, USD and EUR. Another fiat is drawn as USD at today's
  rate (`Fiat.rate()`), which shifts the whole line but leaves its shape and
  percentage change correct. ALGO's own row in ALGO would be a flat 1, so it
  is drawn in USD. The chart is fetched again on reopening only if the currency
  changed since it was drawn.
- **No invented prices.** A bucket missing from the answer had no price change,
  so the line holds the previous close across it. When fewer than a quarter of
  the buckets had a change, a "Thin market" line says how many did. Fewer than
  two points gets a message, not a drawing.

## website/static/js/display.js, website/core/views_display.py - the reader's display choices (2026-11-29)

Wiki requests #1–#5, group A. Five choices on the address page, in both
designs: hide an asset, hide everything under X ALGO, mask the figures, short
headline totals (11.4M), and the total in the tab title. Decisions (user,
2026-11-29): all free in the browser, saving to the account is Intro; hiding is
**global by asset id**, not per page like `pins:`; hidden rows **still count**
in the total, the band and the charts, and the list says "N assets hidden
(X ALGO)" with a Show link.

- **Browser state, never the cached page.** Reader-level localStorage keys
  next to `cur`: `hiddenassets` (JSON list of ids), `hidebelow`, `masked`,
  `shortfig`, `titletotal`. The controls ship unpressed and `display.js` sets
  them, as `toolbar.js` does.
- **One text pipeline for #3, #4 and #5.** Each text node in `<main>` keeps its
  original in a WeakMap and shows original → shortened (headline and band
  scope only) → masked. A MutationObserver re-applies it to whatever live
  refresh, the currency switch or the toolbar writes, so neither design's
  writers had to change. Masking replaces each standalone number with `••••`
  (not CSS blur or a fixed-width overlay, which would leak the digit count) and
  covers `data-tip`, `title` and `aria-label` too, so the dynamic SVG charts'
  labels and slice titles are masked without touching `dynamic.js`. Design 1's
  Chart.js canvases get a registered plugin: no tooltip and no linear-axis
  ticks while masked. Numbers inside words, `#12` ids and `3/7` paths are left
  alone; dates and asset ids are masked, which is the safe side.
- **No flash of figures.** `preferences.js` sets `visibility: hidden` on
  `<html>` when `masked` is on and clears it at DOMContentLoaded; `display.js`
  runs synchronously at the end of the body, before that. CSSOM writes are
  not blocked by the CSP.
- **Hidden rows** get `hidden` plus `data-user-hidden`. `showmore.js` skips
  `hidden` rows when folding; `toolbar.js` asks `asastatsDisplay.concealed()`
  and switches the asset's positions off (so venue grouping hides them too)
  while leaving the band totals alone. The threshold compares `|value|`, so a
  debt is not hidden as dust.
- **Account sync** (`/profile/display-choices/`, `Profile.display_choices`,
  `can_sync_display_choices` = Intro). The page carries only the URL
  (`data-display-sync`, the same for everyone). `display.js` GETs it on load:
  the account's choices win; an account with none gets this browser's uploaded.
  Every change is POSTed with the CSRF token the GET returned. The GET is
  `never_cache` and answers `{"sync": false}` without a query for anonymous
  readers. That's one extra request per page view, accepted because the cached
  page can't say who is signed in. `PnlHiddenAsset` stays separate for now:
  P&L's hidden list and this one are not merged.
- No new Tailwind classes (`w-auto` and the toolbar's own classes are in the
  built stylesheet), so no `style.tw.css` rebuild. The hidden note and the Hide
  button are unstyled beyond those.

### `website/static/css/input.css` display choices styling, `style.tw.css` rebuilt (2026-11-29)

The user approved the rebuild ("do whatever is necessary"). The pinned toolchain
rebuilt the untouched `input.css` to identical bytes first, so the diff in
`style.tw.css` is only these rules:

- `#dc-below` is 5.5rem wide in the dynamic toolbar; the search field's 9.375rem
  is too wide for a number. The ID outranks the narrow-screen
  `.field input { width: 100% }`, which is intended: the field stays short even
  when its label wraps to a full row.
- The dynamic Hide asset button gets a border, so it reads as a button inside
  the card body rather than as loose text. When the reader has revealed hidden
  rows, it takes the pressed tint of `.tb-toggle` (same meaning: on).
- `.hidden-note` uses muted text in both designs; in the dynamic one it's set to
  the toolbar's 0.78rem.
- A row the reader hid but brought back with "Show" (`[data-user-hidden]`
  without `[hidden]`) is drawn at 0.6 opacity, and at full opacity on hover or
  when open. Without that, a revealed list gives no sign of which rows are
  still on the hidden list.

### `website/core/views.py` direct-pools-only prices, `Profile.direct_prices` (2026-11-29)

User request #12: price an address page from direct ALGO pools only, never
routed through another asset's pool. Decided with the user on 2026-11-29:
everything on the address page except Historic; Asastatser and up; limit orders
still count; an asset left without a price shows "no direct price". The engine
half is in `backend/docs/logbook.md` under the same date
(`Carrier(direct_only=...)`, `pricing=direct`).

- `Profile.direct_prices` (migration core 0017) is the choice;
  `uses_direct_prices()` is the choice *and* the tier, so a lapsed subscriber
  falls back to routed prices without the field being cleared.
- The address page cache key gets `-direct` only when it is on (the same
  pattern as `-notips`), so every existing entry keeps its key. The engine
  keeps its own entry too (`<key>:light:direct`).
- `api.client.fetch_serialized_account(direct=True)` sends `pricing=direct`
  only on the light (`batched`) path. `fetch_and_serialize_account` never
  serves the live snapshot for a direct request, because that snapshot is
  routed.
- **Live refresh stands down for a direct reader** (`SwapEntryView`): its
  pushes are routed re-prices of the page. The 60-second reload in `address.js`
  takes over and re-renders from the direct payload. Making live refresh carry
  a direct series would mean a second live pass per page.
- The label "Priced from direct ALGO pools only. Change" sits under the total
  in both designs. In the dynamic one it uses `band-note` and a bare `<a>`,
  because `test_dynamic_design_classes` refuses classes that aren't declared in
  `input.css`; `.dynamic-page .band-note a` underlines it (`style.tw.css`
  rebuilt).
- A "no direct price" row arrives as a not-evaluated row with reason
  `no-direct` and its note. `nonval.html` hides the "Help evaluate this asset"
  button for it: the asset is fine, the reader chose a stricter source.
- Not covered: price charts (and P&L) read stored price history, which is
  routed; the settings text says charts and Historic stay as they are.

### `website/static/js/display.js` reveal reset, `website/templates/address.html` display choices row (2026-11-29)

Two failures from the user's first functional run:

- `test_address_display_choices` (both designs), at the threshold step. A real
  bug: after "Show", unhiding the last hidden asset hid the note, and with it
  the only toggle that turns the reveal off, so the page stayed revealed and
  every row hidden later (by "Hide under" or a Hide button) stayed visible.
  `paintRows` now ends the reveal whenever nothing is hidden.
- `test_liverefresh_page::...the_toolbar_row_shares_one_centre_line`: the
  four new classic controls made the strip wrap, and the ALGO/USD switch fell
  to a second line, 34px below the rest. The display choices now have their own
  full-width line under the original row, which is back to what it was.
  `#dc-below` is `w-24` (`style.tw.css` rebuilt).

### `website/templates/snippets/hidden_note.html` "Unhide all" (2026-11-29)

The user (signed in) hid an asset, reloaded, pressed "Show" and expected the
asset to be back for good; every reload hid it again. "Show" only reveals the
hidden rows for that page view, and the real control, "Unhide asset", sits in
the row's body, so a reader has to open the row to find it. Nothing was wrong
with storage or the account sync (a jsdom replay of hide, reload, Show,
Unhide asset, reload kept it shown).

The note now carries an "Unhide all" button, shown while any asset on this
page is hidden by hand. It removes this page's assets from the hidden list and
leaves the ids hidden on other addresses alone, because the list is global.
"Hide under" is a threshold, not a hidden asset, so it stays and does not show
the button. A button in each row's summary was rejected: both designs lay the
summary out as a grid of named areas, and an extra child breaks it.

### `website/static/js/display.js`, `website/templates/snippets/hidden_note.html`: the note names "Hide under" (2026-11-30)

The user reported that an asset could not be unhidden: it came back hidden on
every reload, whatever they did. The cause was the "Hide under" limit, not the
hidden list. Nothing on the page said so: the note read only "N hidden", the
row's button offered "Hide asset" (the asset was never hidden by hand), and
"Unhide all" leaves the limit alone by design. The only way out was to find and
clear the field in the toolbar.

The note now says how many of the hidden rows the limit hides ("all under 1
ALGO", "2 of them under 1 ALGO", or just "under 1 ALGO" for a single row) and
offers `.hidden-below-clear` (Clear "Hide under"), which sets the limit to 0
through the normal write, so the account sync gets it too. The row button is
unchanged: a row under the limit can still be hidden by hand on top of it.

## website/utils/charts.py, core/templatetags/core_extras.py, static/js/toolbar.js: "Stable & wrapped" category (request #24, 2026-11-30)

A sixth allocation category. The user decided (2026-11-30) that **every
position** of a stablecoin or wrapped asset moves there, not only the wallet
balance, and that it is one category, "Stable & wrapped". Which assets count is
the engine's list (`STABLE_WRAPPED_ASSETS`, engine a08d8d8, backend logbook of
the same date); the website only reads `asset.category == "stable"`.

- `utils.structs.Consolidated` gained `stable` **before `nftfloor`**: the
  classic scripts (`totalChart` in `address.js` and `consolidated.js`) sum every
  entry of the `#consolidated` JSON but the last and treat the last as the floor.
  `updateConsolidatedData` writes indexes 0-4 by name.
- `_consolidated_data_from_serialized_data` computes the four old categories as
  before, then **removes** the stable assets' ids from them and puts the sum of
  all their positions in `stable`. The payload is per asset (an LP's USDC share
  sits under the USDC row), so "every position" is the whole row. The
  `assets_data` path (Historic) has no category and gets an empty `stable`, so
  Historic shows the category at 0; it was not split there.
- `position_band(prog, category)`: "stable" wins over the program. The
  templates bind `pcategory=asset.category` with `{% with %}` before using it as
  the filter argument, for the reason `program.html` already gives (a failed
  lookup in a filter argument raises; in a `with` it does not).
  `test_position_band_agrees_with_consolidated` now also runs on the sample
  payload with its stablecoins marked.
- `DISTRIBUTION_KEYS` maps the chart labels to the `Consolidated` fields,
  because "Stable & wrapped" does not lower-case to `stable` the way "DeFi"
  lower-cases to `defi`. The classic scripts use `RATIO_KEYS` for the same
  reason; `dynamic.js` uses `BAND_LABELS` for the donut legend.
- **Stored views.** `toolbar.js` stores the switched-on categories per address.
  A view saved before this lists the old four, which would have loaded the new
  category switched off. Views now carry `v: 2`; an older one gets "stable"
  added, unless it is empty (a reader who switched everything off).
- Colour `#8a3fbf` (dark `#c99bf0`): hue 275, the largest gap left between
  Liquidity's blue (229) and NFT's red (349). Contrast 5.9:1 on white and 7.1:1
  on `#1d232a`, in line with the other five. Category colours still do not
  follow the theme.
- Classic header: a seventh figure; grid `sm:grid-cols-4 xl:grid-cols-7`.
- `api/serializers.py` `AsaSerializer.category` (optional, null when absent), so
  `/api/v2/` passes the engine's field on. The address page reads the engine
  payload directly and did not need it.
- `style.tw.css` rebuilt. The committed one was already behind the templates:
  `subscriptions.html` (8f5922e) says "mask values", Tailwind picks the word up
  as daisyUI's `.mask`, and `test_the_committed_stylesheet_is_not_behind_the_templates`
  failed at HEAD. The rebuild includes it.
- Live refresh: see the widgets logbook (the classic fragment rewrites
  `data-cat`, so the band has to come from the engine's `category`).

## website/static/js/display.js "Without borrows" (request #6, 2026-11-30)

The 2022 request (wiki, Settings): "a button to be able to see the portfolio
value with and without borrows included". PLAN.md had it as done on the dynamic
page because crossing out a band category takes it off the total. Checked
2026-11-30: that was wrong. A Folks borrow is program type "Borrowed" and
`position_band` puts it in DeFi with deposits, collateral and supplied
positions, so crossing out DeFi drops all of those; design 1 had nothing.

The user chose (2026-11-30) a display choice, free, in the browser, synced to
the account for Intro like the rest (`noborrow` in `core/views_display.py`
`FLAGS`; no migration, it is a key in the existing JSON field).

- **The headline stays the real total.** The choice adds a second figure under
  it, `.borrow-note`: "Without borrows: X ALGO (N ALGO borrowed)". Rewriting the
  headline would have fought live refresh, the currency switch and "short
  totals" over one element, and the request asks to see both figures anyway.
  It is in ALGO, like the hidden note, whatever the page currency.
- Borrowed figures are found by `[data-borrowed]` on an element live refresh
  never replaces: design 1's `.asar` program panel (the `.program-value` span
  inside it is swapped out of band and would lose the marker), design 2's
  `.position` row. The note is recomputed on `htmx:afterSettle` and
  `htmx:oobAfterSwap` while the choice is on.
- The band, the category figures and the charts are unchanged; borrows still
  count in DeFi (or in "Stable & wrapped" for a borrowed stablecoin).
- Masking covers the note through the existing observer. An unchanged note is
  not rewritten, so the observer is not handed the same text again.

## website/core/views_wallets.py, static/js/bywallet.js: "By wallet" chart for bundles (request #17, 2026-11-30)

Asked in 2021 and 2025 (#17, duplicates #18 and #50): a pie of a bundle's
wallets. PLAN.md said "the engine already values each address separately
before adding them up". Checked 2026-11-30: that was wrong.
`fetch_info_and_apps` (engine `utils/helpers.py`) adds every address's ALGO and
asset amounts together before anything is priced, so no position carries the
address it came from.

The user chose (2026-11-30) to **evaluate each address on its own**, for
**Asastatser and up**. The alternatives were tagging every position with its
address in every engine collector (exact, but size L) and valuing balances only
(cheap, but it leaves out DeFi, LP and staking).

- `GET /<bundle hash>/wallets/<index>/` returns one address's `total` (ALGO,
  NFTs included, the same figure as the header's `data-totalwnft`). One address
  per request, and `bywallet.js` asks for them one after another, so a cold
  bundle never holds a gunicorn worker for N evaluations in one request, and
  the donut fills in as each one arrives.
- Each call is `fetch_and_serialize_account(address, address, light=True, ...)`,
  so it uses the engine's per-address cache and singleflight. It is already
  warm when someone has viewed that address. The reader's direct-pools setting
  (#12) is passed on, so the wallets are priced the way the page is.
- Tier checked in the endpoint, never in the cached page: the button is
  rendered on every bundle page, and a 403 shows a note naming the tiers.
- Throttle `bywallet` 60/min per user (DRF `UserRateThrottle`, called from a
  plain Django view). Cap: the first 50 addresses (`BY_WALLET_MAX_ADDRESSES`);
  the note says "The first 50 of N addresses".
- The wallets can add up to slightly more or less than the bundle total
  (negligible-asset dismissal and the reduced-account limit run per
  evaluation), and the note says so.
- Dynamic: the donut is `asastatsDynamic.chart()` appended to `#charts-grid`
  (`data-chart="bywallet"`), so it looks like the others and crossing out uses
  dynamic.js's delegated legend handler. Classic: a Chart.js doughnut in
  `.bywallet-chart`, in ALGO only (the classic charts' currency switch is not
  wired to it). Labels are short addresses; NFD names can replace them with B1
  (#14).
- Public bundles: the endpoint uses `may_view_bundle` like the page and returns
  only the addresses the bundle already lists.

## website/nameservice/nfd.py `primary_names`, core/views_nfd.py, static/js/nfdnames.js: NFD names beside addresses (request #14, 2026-11-30)

The 2023 request (wiki, Settings): "add NFD name(s) under the wallet address and
make them all click to copy". Nothing here went from address to name before:
`check_name` only goes from a name to its addresses. On chain, the NFD
registry (760937186) boxes `addr/algo/` + public key were not found for
asastats.algo, nfdomains.algo, patrick.algo or silvio.algo (2026-11-30).

Source chosen with the user (2026-11-30), from notes the user had from NFD's
developer: the wallets (Pera, Defly) use NFD's API, and on-chain only misses
v1 NFDs and changed reverse links. Points from those notes the code relies on:
- reverse lookup is **linkage, not ownership**: only verified `caAlgo`
  addresses are reverse matches, never the owner;
- the API also matches unverified addresses unless told not to, so
  `allowUnverified=false`, and `_lookup_names` also drops an answer whose
  `caAlgo` does not hold the address;
- the primary NFD of an address is the first one linked to it, which is what
  `/nfd/lookup` returns.

- **Server-side**, so readers' IPs never reach NFD. `GET /nfd/lookup?address=..
  &view=tiny&allowUnverified=false`, up to 20 addresses a call
  (`NFD_LOOKUP_BATCH`), 5 s timeout. An address without a name is left out of
  the answer; all of them without one is a 404. Measured 0.25 s (2026-11-30).
- Cached a day per address in the Django cache, a miss too (as ""); a failed
  call is not cached and shows no names.
- `GET /<address or bundle hash>/nfd/`, **Asastatser and up** (user), throttle
  `nfdnames` 30/min per user. The page is shared, so `nfdnames.js` asks after
  load and is silent on 403 and on any failure.
- The name is a button put after each `[data-nfd-address]` element (dynamic:
  the address chips, `ghost`; classic: the bundle links and the single
  address, `link`); a press copies it. Addresses keep their links; they are
  not made copy controls (the shown text is shortened).
- The "By wallet" chart labels a wallet with its name when the page has one
  (`window.asastatsNfdNames`).

## website/api/supply.py, static/js/supply.js - circulating supply (request #13, 2026-11-30)

User's decisions (2026-11-30): **ARC-62 only** (no hand-made list of
non-circulating addresses), **free for everyone**, shown **under "Total
supply" in the asset row of both designs** and **in the API**.

- `GET /api/v2/asas/<id>/supply/` (`AssetSupplyView`, `api_v2_asas_supply`):
  no token, any origin, throttle `asset-supply` 60/min per IP, like the daily
  candles. Figures are whole tokens as decimal strings (exact, unlike floats),
  plus `circulating_share` (%), `method` (`arc62` or `reserve`) and, for
  `reserve`, the `reserve` and `burned` balances. Cached an hour per asset
  (`supply:<id>`, `SUPPLY_CACHE_SECONDS`); a 404 is not cached. ALGO (0) is a
  404: its supply is not an ASA's.
- The engine works it out (`backend/docs/logbook.md`,
  engine/core/supply.py): the ARC-62 singleton app if the asset is configured
  there, else total minus the reserve's balance and, without a clawback, the
  ARC-54 burn address' balance.
- The row cell `[data-supply-asset]` is a placeholder in the shared page;
  `supply.js` fetches on the row's first open (the price chart's pattern) and
  puts how it was worked out in the cell's `title`. A refusal clears
  `data-supply-state`, so the next open asks again.
- Market cap was not built (the user chose number, share and API only).

## deploy/roles/nginx/templates/site_server_block.conf, templates/address.html: "By wallet" fixes after the first look (request #17, 2026-11-30)

Correction to the #17 entry above. On a 13-address bundle the classic design
valued 6 wallets and said "7 could not be valued"; switching to the dynamic
design straight after valued 1 and said "12 could not be valued".

- Cause: nginx, not the engine. `/<hash>/wallets/<i>/` matches the address
  location's unanchored `^/([a-zA-Z0-9]{40}|[a-zA-Z0-9]{58})`, so every wallet
  request spent a `zone=main` token (4r/m, burst 5, nodelay). Burst 5 plus one
  is the 6 the classic run valued; the dynamic page load had spent the bucket
  again, leaving 1. nginx answered the rest 503, which `bywallet.js` counts as a
  wallet that could not be valued. `/<value>/nfd/` (B1, #14) spent a token on
  every page view the same way, halving a reader's page budget.
- Fix: a location for those two JSON paths, before the address location
  (regex locations: the first match wins), without `limit_req`. Both views
  throttle per user in Django (`bywallet` 60/min, `nfdnames` 30/min), and
  `bywallet` requires a paid tier, so nginx's per-IP page limit adds nothing.
- Classic chart size: `.bywallet-chart` was a full-width block, so the
  responsive doughnut grew to the panel's width. It now sits in a
  `grid md:grid-cols-2` row as a `.chart-container`, half width like the six
  charts above; classes already in style.tw.css, no rebuild.
- Correction, same day: the user still saw the full-width doughnut after a
  deploy. A headless Chromium check (real style.tw.css and chart.min.js) gave
  the grid cell the same width as a classic pie, so the deployed page did not
  have the grid yet. `drawClassic` now also wraps the canvas in `.canvas` with
  the legend at its left, as the other classic charts are laid out, and comes
  out a little smaller than them.

## website/api/staking.py, static/js/staking.js - staking options per asset (request #25, 2026-11-30)

`GET /api/v2/asas/<id>/staking/` (keyless, `asset-staking` 60/min per IP,
CORS `*`, cached 15 minutes under `staking:<id>`) passes on the engine's
`internal/assets/<id>/staking/`. Unlike supply, asset 0 (ALGO) is accepted:
Reti, Tinyman and Folks liquid staking take ALGO. Every engine failure is 503
and is not cached; the engine answers 503 until its hourly index exists.
Engine side, providers and the on-chain rules: backend/docs/logbook.md, same
date.

- The row cell `[data-staking-asset]` is in every asset row, ALGO too, in both
  designs. `staking.js` fetches on the row's first open (the supply pattern),
  lists the options as links in a new tab, and builds them with DOM calls,
  only for `https://` URLs; anything else is plain text.
- User's decisions: everyone, row details plus API, no APY, neutral order
  (provider, name, app id) with no paid placement.
- Not built: the PLAN's "dot when the reader holds the asset unstaked". The
  user did not decide on it.

## website/assetfeedback, templates/snippets/nonval.html: reports of missed staking pools (request #25, 2026-11-30)

The user asked for a way for readers to tell us about a staking pool or farm
that the Staking line misses. It reuses the not-evaluated assets' report
(`AssetFeedback`): same table, throttles, captcha, honeypot, privacy, export
and twice-daily mail.

- New kind `staking`, "Where it can be staked or farmed" (migration 0002).
- `?topic=staking` (the only accepted topic; anything else is ignored)
  preselects that kind, asks "Where else can <name> be staked?", and words
  the rewards sentence as "helps us list a staking option". A hidden `topic`
  field keeps it when a send fails validation.
- A "Missing a pool?" button sits beside the Staking line in every asset row,
  ALGO too (asset 0 is a valid report), in both designs: `btn btn-xs
  btn-outline` in design 1, `ghost` in the dynamic one. It is outside the
  `[data-staking-asset]` cell, which `staking.js` overwrites.
- `#id-asset-feedback-slot` moved out of `{% if notevals %}` in
  `snippets/nonval.html`, so every address page has exactly one, after the
  not-evaluated `<details>` as before. Until then a page without
  not-evaluated assets had nowhere to open the form.

## core/models.py Notice, core/views_notices.py, static/js/notices.js, templates/base.html: staff notices (requests #33, #34, 2026-11-30)

#33 asked for governor actions on the site, #34 for ASA Stats announcements;
PLAN.md made them one channel. The user's decisions (2026-11-30): written with
management commands (the site has no Django admin and no staff pages), shown
in a bar under the header on every page, each notice has an audience, and it
can be pushed to readers who opted in to alerts.

- `Notice`: plain text (≤500), optional `link` that must be a path on this
  site (`clean_link`: starts with one `/`, no backslash, no spaces), audience
  `everyone`, `governors` (`profile.votes > 0`) or a tier and up
  (`profile.permission >= SUBSCRIPTION_TIER_PERMISSIONS[tier]`), `starts`,
  `ends`, `pushed_at`. Migration core 0018.
- Pages are cached and shared, so `#id-notices` is rendered empty and hidden,
  and `notices.js` asks `GET /notices/active/` (never cached) on every page.
  The text goes in as `textContent` and the link only if it is a site path, so
  a notice can never carry markup. Dismissed ids live in localStorage
  `notices:dismissed`, pruned to the notices still active; not synced to the
  account.
- **Two path segments on purpose.** nginx's `location ~* ^/([A-Za-z0-9._-]+)/?$`
  (the bundle slug lookup) applies `zone=main` (4r/m, burst 5). A one-segment
  `/notices/` would match it, so every page view would spend the reader's page
  budget and soon answer 503, as the By wallet JSON did (8643056).
  `/notices/active/` falls to `location /` and `@fallback`, which have no
  `limit_req`. No nginx change.
- One request per page view, so the active notices are cached for 60 s
  (`notices:active`) and filtered per reader in Python; `noticeadd` and
  `noticeend` delete the key. The view also drops a cached notice whose `ends`
  has passed.
- Commands: `noticeadd "text" [--audience governors] [--link /dao/] [--starts
  ...] [--ends "2026-12-07 12:22"] [--push]` (UTC dates), `noticelist [--all]`,
  `noticeend <id>`. `--push` calls `widgets.inhouse.alerts.push.notify` for
  every user with a browser subscription or an app device whose profile the
  audience reaches (tag `notice-<id>`, opens the link or `/`); a notice that
  starts later can't be pushed at creation.
- The bar's classes (`alert alert-info mt-2 text-sm`, `flex-1`, `link`, `btn
  btn-ghost btn-xs`) all appear in templates too, so a Tailwind rebuild keeps
  them; `static/js` is not a Tailwind `@source`.
- Jest fixtures regenerated (`javascript_tests/index.html` and the historic
  widget's) for the new box and script.

## static/js/display.js, core/views_display.py, templates (dc-flash): flash on big moves (request #45, 2026-11-30)

The user's decision (2026-11-30): a display choice, 2% by default. The flash
itself is `liverefresh.js` in the widgets submodule (its logbook, same date);
here is only the threshold.

- `#dc-flash` beside "Hide under" in both designs (classic strip, dynamic
  toolbar), a number 0-100: the percent a swapped value has to move for its
  asset row to flash; 0 turns it off. Shown to every reader, though only live
  refresh (Asastatser and up) swaps values: the page is cached and shared, so
  the control can't depend on the tier, and the title says "With live refresh".
- localStorage `flashmove`: empty means the default 2 (so an untouched
  browser stores nothing, as the other choices), otherwise the number, "0"
  included. Typed nonsense or a negative goes back to 2; above 100 is 100.
- `display.js` stamps the threshold on `<html data-flash-move>` at every
  paint; `liverefresh.js` reads that attribute after each swap, so neither
  script imports the other and a page without `display.js` gets 2%.
- Account sync: `clean_choices` now keeps `flash` (number 0-100, default 2
  when missing). Without it the field would be dropped from the saved
  choices and the next load would reset a synced reader to 2%. No migration:
  `Profile.display_choices` is JSON.
- `input.css` gives `#dc-flash` the dynamic toolbar width of `#dc-below`.
  **`style.tw.css` is not rebuilt yet**; until it is, the field is the
  toolbar's default 9.375rem wide.

Correction to the #45 entry above (2026-11-30): live refresh is not only
Asastatser and up. Free accounts get 2 hours per connected address and Intro 4
hours on any address (Features, Live Refresh), so the flash reaches every
reader with live refresh time left; Asastatser and up are unlimited.

## templates/features.html, templates/subscriptions.html: staking options, notices, flash (2026-11-30)

Features gains "Staking Options" (#25, after Circulating Supply) and "Notices"
(#33/#34, after Live Refresh), and the Live Refresh list says how the flash
(#45) works. The Subscriptions free list adds staking options and "flash on big
moves" to the display choices. The user asked for the update; the wording went
through the no-ai-slop skill.

## website/static/js/staking.js, core/views_staking.py, snippets/asas/program.html, snippets/dynamic/position.html: farms under LP positions and the idle badge (request #25, 2026-11-30)

**Why.** The engine's staking index is keyed by the staked asset. For an LP
farm that is the LP token, and an LP token never has an asset row of its own:
it is a liquidity position inside the rows of its two assets. So the row's
"Staking" cell (the asset's own id) could never list a farm, and the farms we
index were visible only through the API. The user noticed it (2026-11-30).

**Farms line (everyone).** Every position whose linked data has a
"Source LP token" with an `id` renders `[data-farms-lp="<LP id>"]` with a
`[data-farms-list]` placeholder, in both designs. On the row's first open
`staking.js` fills it from the keyless `/api/v2/asas/<LP id>/staking/`, the same
endpoint and messages as the row cell ("none known", 429, 503). One promise per
LP token per page: an LP shows under both of its assets and is fetched once.
A failed fetch is dropped from that cache so the next open asks again.

**Idle badge (any signed-in reader, user's decision).** `data-farms-idle` is
rendered when the entry's `balance` (the LP held in the wallet, as opposed to
the share in farms; see the 2026-10-05 entry above) is non-zero. The page is
cached and shared, so the marker is account-neutral and the account is checked
by `GET /staking/idle/?lp=<id>,<id>` (`core/views_staking.py`, 403 for
anonymous, `idlefarms` 60/min per user, at most 20 ids, never cached). It
answers which of the ids have an open option. The browser asks it only for
idle LP tokens whose list came back non-empty, and stops asking for the rest of
the page view after a 403, so an anonymous reader costs one request at most.
The badge is `badge badge-xs badge-warning` "idle", already in the built
stylesheet; no Tailwind rebuild. Two segments in the path keep it out of
nginx's one-segment `zone=main`; it falls under `location /`.

User's decisions: the badge sits on the position line inside the row (not on
the closed row's summary), LP tokens only. A single asset held unstaked gets no
badge: the row's "Staking" cell already lists its options, and liquid staking
is always open for ALGO, so the badge would be on nearly every page.

Features (Staking Options) gains the LP farms line and the idle badge; the
Subscriptions free list gains "Idle badge on LP tokens left unfarmed in the
wallet (signed in)". Wording approved by the user after the no-ai-slop pass.

## website/core/views_consensus.py, static/js/consensus.js, snippets/asas/meta.html, snippets/dynamic/asset.html: consensus participation in the ALGO row (request #32, 2026-11-30)

The ALGO row, and only the ALGO row, gets a "Consensus" line in both designs,
`[data-consensus-url="/consensus/<address or bundle hash>/"]`. `consensus.js`
fills it on the row's first open, one line per online address (prefixed with
the short address on a bundle): rewards eligibility, the key's days left
(estimated at 2.8 s a round, hence "~"), share of online stake, last proposed
round, and blocks proposed in 30 days. "not participating" when no address is
online.

User's decisions: status, key and stake share for everyone; **blocks proposed
for any signed-in reader**; the line on the ALGO row.

- `GET /consensus/<value>/` resolves the page as the NFD view does (bundle
  privacy, forbidden addresses; 404 otherwise), cuts a bundle at 50 addresses,
  throttles `consensus` 30/min per user (per IP when signed out), and asks the
  engine's `internal/consensus/` with `proposals=1` only when signed in. The
  answer is cached 60 s per page and signed-in state, never in the page cache.
  Engine failure is 503 and is not cached.
- The path has two segments with a non-address first one, so nginx serves it
  from `location /`, not `zone=main`; no nginx change.
- The engine deploys first (backend docs/logbook.md, same date). Robbie's
  question (ALGO earned by consensus in Folks escrows) is still open: it needs
  his example account.
- Features gains "Consensus Participation" and the Subscriptions free list a
  line; wording through no-ai-slop.

## website/static/js/staking.js, snippets/asas/program.html, snippets/dynamic/position.html: "Open farms" and the ended badge (request #25, 2026-11-30)

The user saw "Pact farm 21.57%" over "Farms: none known" on a Pact ALGO-ASASTATS
position (production, bundle "Test") and read it as a bug. It was not: both of
that bundle's Pact ALGO-ASASTATS LP tokens (1129173576, 2757667448) sit in
ended Pact escrow farms (1140566471 and 2966663202, `Duration` and
`NextDuration` 0 on chain), and the open ASASTATS farm 3767131033 takes another
pool's LP token, 3684485531. The farms line lists open farms only, so the
answer was right and the layout misleading.

- The line now says "Open farms:", and "none" when empty ("none known" stays
  for the asset row's Staking cell).
- A linked line with a `share` (LP staked in a program) carries
  `data-farm-line="<name>"`. After the LP token's lookup, `markEnded` badges
  "ended" on a line whose name no open option has. Everyone sees it; the
  lookup is keyless.
- Judged only for names the engine's index covers in full: "Pact farm",
  "Alpha Arcade stake", "CyberSkulls LP staking". "CompX LP staking" is the
  name of v1 (`cxslp`, not indexed) and v2 (`cx2lp`), so a v1 line would read
  ended falsely. Humble, Cometa, Gainify and the rest are not indexed.
- Misses on purpose: a reader in an ended Pact farm while another Pact farm on
  the same LP token is open sees no badge (the line has no app id). A failed
  node read during the engine's hourly refresh drops a farm for that hour and
  could badge an open farm ended; offered to the user as an engine fix (keep
  the previous entry), not built.
- The badge reuses the idle badge's classes, so no Tailwind rebuild;
  `farms-ended` is in `test_template_hooks.NOT_IN_TEMPLATES`.

## website/core/views_watchlist.py, static/js/watchlist.js, templates/snippets/watchlist.html, templates/profile_watchlist.html: the watchlist (requests #21, #22, 2026-11-30)

User's decisions (2026-11-30): **signed-in readers only** (no anonymous
watchlist), sizes per tier Trial 10, Intro 25, Asastatser 50, Professional 100,
Cluster 200 (`utils/constants/users.py` `WATCHLIST_SIZE_PER_TIER`), stored on
the account, a `/profile/watchlist/` page plus a section under the assets on
both address designs, each row with price, 24h change, the row price chart and
"Alert me".

- Storage: `Profile.watchlist`, a JSON list of `{id, unit, name}` (migration
  core 0019). Unit and name are looked up once when the asset is added
  (`assets:lookup`, exact id), so listing needs no lookup. ALGO (id 0) is not
  watchable: it is on every page.
- `GET /watchlist/assets/?quote=algo|usd|eur` prices the list with the engine's
  `internal/prices/latest/` in batches of 100. Anonymous readers get
  `200 {"signed_in": false}`, not 403: the address page is cached and shared,
  so the script cannot know who is reading and asks on every view; a 403 would
  log a "Forbidden" warning per anonymous page view. POST adds (409 at the
  tier size), `/watchlist/remove/` removes, `/watchlist/search/?q=` searches
  (the same lookup the swap and alerts pickers use, as JSON, first 10). All
  two segments, outside nginx's one-segment `zone=main`. Throttle `watchlist`
  60/min per user on the priced list and the search.
- 24h change: from the row chart's own 7-day request (1h candles, `fill=false`)
  through `api.prices.cached_candles` with the chart's exact parameters, so the
  watchlist and the chart share one cache entry per asset and quote (60 s).
  The reference is the price in force 24 h before `as_of`: the open of the
  candle covering that hour, else the close of the last candle before it, else
  the first candle's open (no change since). No candles: no change shown.
- The section is served hidden to everyone and shown by `watchlist.js` when the
  endpoint answers for a signed-in reader. Rows are cloned from
  `<template id="watchlist-row">` so their classes are in a template, where
  Tailwind scans; only classes already in `style.tw.css` are used, so no
  rebuild. Rows are `details.witem`; `pricechart.js` now opens charts in
  `details.fitem, details.witem`. Other row scripts bind to `.fitem` only, so
  the watchlist never counts towards totals, hiding or pins.
- Currency: `PriceChart.quoteFor` (ALGO, USD, EUR from the engine; another
  fiat is USD times `Fiat.rate()`). The page's currency switch fires no event,
  so any click reprices the list if the currency changed.
- "Alert me" shows only where the page has an alerts button (address pages for
  a reader entitled to alerts) and opens that page's alerts modal with
  `?asset_id=&asset_unit=`, a price rule pre-filled (widgets logbook, same
  date). The profile page has no alerts modal (alerts belong to a page), so it
  shows no "Alert me".

## website/core/views_optins.py, static/js/optins.js, templates/snippets/optins.html: "Applications" (requests #27, #15, 2026-11-30)

A collapsed "Applications" section under the watchlist in both address
designs lists each app the page's addresses are opted in to, the ALGO each
opt-in locks, and a "can be left" badge where Dust Sweep may leave it.
User's decisions: any signed-in reader; the list here, the close-out in Dust
Sweep; only apps where nothing can be at stake (engine `core/optins.py`,
backend docs/logbook.md the same date).

- `GET /optins/<address or bundle hash>/<index>/`: one address per request,
  like "By wallet" (each is an algod account read in the engine, up to ~1 s
  for an account with 146 opt-ins). Two segments, so nginx's `zone=main`
  does not apply. First 50 addresses of a bundle.
- Anonymous readers get `200 {"signed_in": false}`, as the watchlist does:
  the page is cached and shared, and only opening the section asks.
- Engine answer cached 60 s per address (`optins:<address>`); throttle
  `optins` 60/min per user. Rows are cut to the fields the page shows.
- `optins.js` loads on the section's first `toggle` and walks the indexes one
  after another; a failure clears the rows and lets the next open retry.
  Masking needs nothing: `display.js` repaints text added under `main`.
- No Tailwind rebuild: every class in the snippet was already in
  `style.tw.css`.
- Functional `test_address_optins.py` written, not run.

## website/static/js/byaddress.js, core/views_wallets.py `?assets=1`: "By address" table (request #19, 2026-11-30)

A bundle's charts panel, in both designs, gets "By address" beside "By wallet":
a table with one row per asset and one column per address (amounts in whole
units, the total and its ALGO value), and a "Download CSV" of the same once it
has loaded. The user said "do whatever suits you"; my choices:

- **Same endpoint and tier as "By wallet" (Asastatser and up).** Both need
  each address evaluated on its own (`fetch_and_serialize_account` per
  address, light), so they share the cost, the throttle `bywallet` and the
  403. `?assets=1` adds `assets` (`wallet_assets`: id, unit, name, decimals,
  amount, value from `asaitems`) and `nft`; without it the answer is as
  before.
- Amounts are summed and printed with BigInt: decimals go to 19, past what a
  float keeps.
- The CSV is built in the browser from what was fetched, so it costs no
  request and is not cached anywhere.
- The dynamic band takes no Tailwind utility (`test_dynamic_design_classes`):
  the script sets `overflow-x: auto` on `.byaddress-table` itself. The
  `byaddress*` hooks are in `SHARED_WITH_DESIGN_ONE` like `bywallet*`. No
  stylesheet rebuild.
- NFTs are not rows: the evaluation's `asaitems` are fungible assets; `nft`
  (the NFT total) is in the answer for a later column if wanted.
- Functional `test_address_by_address.py` written, not run.

## website/api/authentication.py `ApiKeyAuthentication`, core/models.py `ApiKey`, templates/profile_api.html: server keys that do not expire (request #60, 2026-11-30)

A reader asked for an API key "that doesn't expire ... I will shove this api
key into my own API and not think about it again". The JWT pair lasts 365/730
days and can only be revoked for a whole account (`api_tokens_valid_from`).
Making the JWT lifetime unlimited was rejected: a leaked token could then only
be stopped by revoking every token of the account.

User's decisions (2026-11-30): **Professional and Cluster only; Professional 2
keys, Cluster 5** (`SERVER_KEYS_PER_TIER`). Asastatser keeps the JWT pair.

- **The key.** `asak_` + `secrets.token_urlsafe(30)` (45 characters). The
  prefix tells it apart from a JWT and lets secret scanners match it; the
  authentication class refuses anything without it before touching the
  database. Only the SHA-256 is stored (`key_hash`, unique, the lookup);
  a slow hash buys nothing for a 240-bit random secret. `shown` keeps the
  first 12 characters (prefix + 7) for the list.
- **Shown once.** The secret is only in the response to the POST that created
  it, sent `Cache-Control: no-store`; it is never put in the session or a
  redirect. A reload of that response asks the browser to resubmit, which
  creates a second key (or hits the limit); accepted, since the list shows it.
- **Header.** `Authorization: Api-Key <key>` (keyword case-insensitive). The
  class sits after `RevocableJWTAuthentication`, which returns None for any
  keyword other than `Bearer`; the JWT class stays first so a 401's
  `WWW-Authenticate` is still `Bearer` for existing clients.
- **Statuses.** Unknown key, inactive user: 401. Key created before the
  account's `api_tokens_valid_from`: 401 "revoked", so `revoke_api_tokens`
  kills keys as well as JWTs and a key made after it works. Tier below
  Professional: **403 raised from the authentication class**, so it covers
  every DRF view that uses the default classes, not only the ones with
  `CanAccessApiPermission`. The key is kept, so it works again when the
  subscription renews. This tier check ignores `API_TIER_ENFORCED`: keys are
  new, so no existing integration depends on a shadowed pass.
- **`last_used`** is written at most once an hour per key
  (`API_KEY_LAST_USED_EVERY`), with an `update()` rather than a save; the page
  shows the date only.
- **Throttles** are the JWT's: `request.user` is the key's owner, so every
  `UserRateThrottle` band applies unchanged.
- **Page.** A "Server keys" section under the JWT pair on `/profile/api/`
  (Asastatser and up can open the page). Below Professional it links
  Subscriptions, but a downgraded reader still sees and can revoke old keys.
  Revoke is `POST /profile/api/keys/<id>/revoke/`, filtered by the reader's
  profile, so another account's id is "no longer exists". Classes in the
  section are all already in `style.tw.css` (no rebuild).
- **Schema.** `ApiKeyAuthenticationScheme` (drf-spectacular extension, same
  module, registered on import) adds `serverKey` beside the JWT scheme; the
  API description names the header and the counts.
- Migration core 0020.
- **Correction, same day: the schema had no JWT scheme either.** Since
  `RevocableJWTAuthentication` replaced simplejwt's class, drf-spectacular
  warned "could not resolve authenticator" for every view and Swagger offered
  no Authorize box for the token. `RevocableJWTScheme` (simplejwt's
  `SimpleJWTScheme` aimed at our subclass) brings `jwtAuth` back beside
  `serverKey`.

## website/api/stream.py, config/asgi.py, deploy/roles/nginx/templates/site_server_block.conf: WebSocket API (request #49, 2026-11-30)

User's decisions (2026-11-30): **Professional 3 open connections, Cluster
20** (`WEBSOCKET_CONNECTIONS_PER_TIER`); not Asastatser.

- **No engine load.** The consumer reads the live pass's `lvn:<page>`
  snapshot, the same one block-time REST callers get (`api.live`), and
  subscribes the page with `live.subscribe` every 30 s (inside the engine's
  90-second window). So a followed page counts against the warm set (5
  addresses Professional, 20 Cluster) shared with REST, and the whole thing
  stands down with `API_LIVE_ENABLED` (4503 when off). The only engine call
  is the first document of a subscription when no snapshot exists yet, as
  the REST API's first request; subscribes are capped at 10 a minute per
  connection.
- **Change detection by the snapshot's bytes.** `lvnh:` is the holdings
  fingerprint (`api.live`), so it is not assumed to move when only prices
  move; each tick (1 s)
  GETs `lvn:` and compares a SHA-256. A changed snapshot is processed like
  the REST answer (`annotated_account` - split out of
  `fetch_and_serialize_account` for this - `resolved_nft_links`,
  `processed_account` with the subscription's options) and diffed.
- **Differences as RFC 7386 merge patches** of a "keyed" document:
  `asaitems` by asset id, `nftcollections` by name. Plain merge patch
  replaces whole lists, and nearly every block moves some asset's value, so
  without keying each update would be the full account. Lists inside an item
  (`programs`) are still replaced whole. Patches are computed on the
  JSON-decoded form (`normalized`) so Decimals compare as the client sees
  them; a snapshot whose processed figures did not change sends nothing.
- **Auth at the handshake** with the REST header, by calling the two DRF
  authentication classes on a stub request: JWT revocation and server keys
  (#60) apply unchanged. No query-string token (it would land in access
  logs); browsers cannot set the header, which is fine for a server API.
  The connection is accepted first so a refusal can say why in an error
  frame before closing with 4000 + the HTTP status (4401, 4403, 4429, 4503).
- **Outside `AllowedHostsOriginValidator`.** Channels refuses a handshake
  without an `Origin` header unless `*` is allowed, and server clients send
  none. Since the stream never reads cookies, an origin check protects
  nothing there; `WebsocketApplication` routes `/api/v2/live/` to the
  consumer and everything else to the old origin-checked stack.
- **Connection cap** in Redis, `wsc:<user pk>`, members = channel names
  scored by heartbeat; a member older than 120 s is stale (a Daphne process
  killed without `disconnect`). Refreshed every 30 s.
- **Threads.** Redis and engine calls run with `thread_sensitive=False`
  (`off_thread`): the default executor is one thread per process, where an
  engine call would stall every other connection (and the historic widget).
  Only the authentication and the profile read stay thread-sensitive.
- **Frames.** A snapshot over 1,000,000 bytes is refused with `too_large`
  (subscribe with `headers` or `limit`), after the historic consumer's
  Daphne payload note. A heartbeat after 60 s of silence keeps nginx's
  241-s read timeout from closing a quiet connection.
- **Backpressure** is the loop itself: one subscription per connection, at
  most one frame per tick, always a patch against the last document sent,
  so a slow reader never queues a backlog of stale updates.
- **nginx:** `location = /api/v2/live/` to `channels-backend` with the
  Upgrade headers, before the regex API location; handshakes without
  `Authorization` fall in `zone=api_unauth` (10/min). **Takes effect only
  when the nginx role runs**, then `nginx -t`.

## website/api/views.py `SettingsView`: no page cache (2026-11-30)

`SettingsView` was wrapped in `cache_page(CACHE_TTL_ADDRESS)` (60 s), "to match
the v1 endpoint". The functional test `test_profile_server_keys.py` caught what
that does to revocation: a server key that had been used answered 200 again
right after it was revoked, because the cached response for that key was served
without running authentication. DRF's authenticated responses carry
`Vary: Accept, Authorization, origin`, so the cache is per credential: callers
without credentials were never let in (checked, 401), but any credential already
answered kept its 200 for up to 60 s after a revoke, a JWT revoked through
`api_tokens_valid_from`, or a tier drop. The payload is the constant
`API_GLOBAL_SETTINGS`, so the cache saved one authentication lookup and nothing
else; it was removed rather than worked around. Rule for API views behind
authentication: cache the data, never the response.
Test: `core/tests/test_server_keys.py` `..._401_for_a_used_then_revoked_key`
(fails with the old decorator).

## deploy/roles/nginx/tasks/setup_openresty.yml: temp directories owned by the worker user (2026-12-01)

Symptom: on big bundle pages the Charts panel stayed empty and "By wallet" and
"By address" did nothing, with no console error. Firefox's "Save page" ended
in "Failed". `document.querySelectorAll("script[src]").length` returned 3 of
25: the HTML stopped partway through the asset list, so none of the scripts at
the end of the page ever loaded.

Cause: openresty, not the code. nginx error log, 2026-12-01: `[crit] open()
"/usr/local/openresty/nginx/proxy_temp/..." failed (13: Permission denied)
while reading upstream`, on bundle pages, `/api/v2/<address>`, a Koinly export
and `whitepaper.pdf`. A response larger than the in-memory buffers
(`proxy_buffers 8 24k` plus `proxy_buffer_size`) spills into `proxy_temp`.
The workers run as `webapp_user` (`user` line in `setup_nginx.yml`), and the
directory is not theirs, so nginx sends what it buffered and drops the rest.
That day's access log showed bundle pages ending at 94208, 102400 and 106496
bytes, multiples of 4096. Disk was 50% used.

Why it showed up now: the new sections in asset rows (staking, supply,
watchlist, opt-ins, By address) pushed more bundle pages past the buffers, and
the openresty install on the single server (2026-11-28) never handed these
directories to the worker user. The WebSocket API (#49, `asgi.py`, Daphne) is
unrelated: the failing upstream in every line is the gunicorn socket.

Fix: the task chowns openresty's five `*_temp` directories to `webapp_user`,
recursively, on every run. The server was fixed by hand the same way first.
Diagnosis script: workspace `asastats_logs/bugs/truncation-check.sh`.

## website/core/views_holders.py - top holders page (requests #26, #28, #20; 2026-12-01)

`/holders/<asset id>/` lists an asset's top 100 holders from the engine's run
(`internal/assets/<id>/holders/`, engine `core/holders.py`; backend logbook
2026-12-01). Each holder's amount counts the asset in its wallet and through
pools, farms, staking and lending; pools, app accounts and the reserve are
looked through and listed apart, never ranked.

Decisions (user, 2026-11-30 and 2026-12-01; `asastats_work/user_requests/b3-holders/PLAN.md`):
Professional and Cluster only; a run is queued, never on page load; a run of
an asset nobody ran this week counts against the reader's day (Professional 3,
Cluster 20, `TOP_HOLDERS_RUNS_PER_TIER`); a stored run is free to view; no
labels or NFD names for holders.

How it is built, following the C1/B1 pattern (`core/views_wallets.py`): the
page is cached and shared, so `HoldersPageView` renders the same markup for
everyone and `static/js/holders.js` asks the JSON views, which check the tier
and the `holders` throttle (60/min per user). Every route has two segments or
more, because one-segment URLs fall under nginx `zone=main` (4r/m).

- `data/` (GET): the engine's answer ("ready" with the run, "running", or
  "none" from the engine's 404) plus `runs_left` and a CSRF token for the
  POSTs.
- `run/` (POST): a stored or running run is answered without counting; past
  the allowance is 429 `quota`; the allowance is counted only when the engine
  answers "queued", so a reader who loses the race to another reader is not
  charged. The count is Redis `thq:<user id>:<UTC day>`, kept two days.
- `bundle/` (POST, #20): saves the holders as the reader's private bundle
  `top-holders-<asset id>`, cut at the bundle size limit that bundle would
  have, refreshed in place when it exists. No free bundle slot is 409
  `slots`. When the same address set is already saved under another name
  (`unique_profile_bundle`), that bundle is returned instead.

## website/static/js/holders.js - top holders page script (2026-12-01)

Fills `#holders` from `data-holders` and clones `#holders-row` and
`#holders-contract` from `templates/holders.html`, where Tailwind can see
their classes. While a run is "running" or "queued" it asks again every 15 s.
Amounts come in base units and are shown in whole tokens using the run's
`decimals`; shares are of the circulating supply. jest covers it at 100%
(`javascript_tests/holders.test.js`, which reads the template's section).

## website/api/stream.py authenticate - a real HttpRequest for DRF 3.18 (2026-12-01)

The handshake's `Authorization` header used to reach the DRF authenticators in a `SimpleNamespace(META=...)`.
DRF 3.18 changed `rest_framework.authentication.get_authorization_header` (and the throttles' `get_ident`) from
`request.META[...]` to `request.headers[...]`. CI installs the newest release because `requirements/base.txt` says
`djangorestframework>=3.17.1`, and on 3.18.3 all 17 `api/tests/test_stream.py` tests that authenticate failed with
`'types.SimpleNamespace' object has no attribute 'headers'` (build run 46698225241). The local venv still had 3.17.1,
so they passed here. `authenticate` now builds a `django.http.HttpRequest` and sets the header in `META`. Its
`headers` property is derived from `META`, so DRF 3.17, DRF 3.18 and simplejwt (which still reads `META`) all work.
Checked with both DRF versions on the path. A server whose venv has DRF 3.18 refuses every WebSocket handshake
until this is deployed; production's version was not checked when this was written.

## website/api/views.py BundleNameView - 404 instead of 500 (2026-12-01)

`api/v2/<name>/` is the catch-all at the end of `api/urls.py` and its view
was a placeholder that raised `NotImplementedError`: 401 without a key, 500
with one. That is how the first WebSocket smoke run, before the nginx
snippets were provisioned, ended in an HTTP 500 for `/api/v2/live/`
(workspace `asastats_work/user_requests/HANDOFF.md` §0n). It now raises DRF's
`NotFound` with `BUNDLE_NAME_NOT_AVAILABLE`; unauthenticated callers still get
401 first. Serving bundle names here is still to be built.

## website/templates/snippets/taxprocessing.html, taxoptions.html, core/forms.py ExportForm.chosen_options - export options and timing shown (2026-12-01)

Issue asastats/channel#1063: kerr (2024) asked for "could take a few minutes to many hours ... you will receive an
alert" to stand out, and apple31415 (2025-01) for the chosen options on the processing and download screens.

- The timing was only in `TAX_DURATION_MESSAGE`, emitted as toasts after the submit, which are easy to miss. The
  processing screen now carries `TAX_PROCESSING_NOTE` in an info box. Both texts used to promise "an alert on the
  ASA Stats website": there is no such alert. What a reader sees is the address page's "Your tax report is being
  processed." note, then the CSV export button turning into "Download processed CSV file", so both texts now say
  that.
- The engine stores the export's options in its status record (backend logbook, same date). `ExportView` passes them
  through `ExportForm.chosen_options` (the form's own labels and provider names) to `snippets/taxoptions.html`,
  included on the processing and finished screens. A report made before the engine change has no options and shows
  no line.
- Not built: cancelling a running export (needs an engine endpoint), a network fees option, grouping small
  transactions. They are questions for the user (`asastats_work/user_requests/github-issues/ANALYSIS-2026-12-01.md`).

## website/templates/snippets/asas/program.html, snippets/dynamic/position.html - "Top holders of this pool" (2026-12-01)

Issues asastats/channel#1464 and #1465 ("top accounts in a pool/farm", a bundle of a pool's top contributors) are
answered by `/holders/<LP token id>/` since engine fd36aa4, but nothing on the site led there: the "Top holders"
link sits in an asset's row, and an LP position is shown under the pool's two assets, never as an LP token row. An
LP position now links to its LP token's page from the engine's "Source LP token" linked item, the same item the
"Open farms" line uses, in both designs. The link is shown to everybody (address pages are cached per layout, not
per reader); the holders page itself tells lower tiers which tiers include it. A pool shows the link once per side,
so the ALGO row and the other asset's row both carry it.

## static/js/holders.js, templates/holders.html - top stakers of an app (2026-12-02)

asastats/channel#1464 and #1465, "stakers of app X". The engine (4b54412) answers an app id on the same
`internal/assets/<id>/holders/` route with the app's stakers and an `app` block, because assets and apps share one
id counter on Algorand. So `/holders/<app id>/` is the stakers page, with the same views, allowance and bundle
button; only the script changes:
- `heading()`: with `result.app`, the title reads "Top stakers", the label "<provider> app <id> · <unit>", the
  intro explains the share, and "Circulating supply" becomes "Staked". An empty run says "No stakers found."
- Each app under "Contracts and the reserve" gets a "Stakers" link to `/holders/<app id>/`, so the way in is an
  asset's run (ASASTATS lists the staking apps that hold it). Pact escrows get none: each escrow app has one farmer.
- No new CSS classes (`link link-hover` is already in the stylesheet); no view or URL change.

## core/views.py ExportView.post, snippets/taxprocessing.html, core/forms.py ExportForm.group - CSV export: cancel and grouping (2026-12-02)

asastats/channel#1063, with engine 66e9673:
- **Cancel:** the processing screen has a Cancel button (`#cancel_form`, `name="cancel"`). `ExportView.post` reads
  it only while the status says processing, calls `api.client.cancel_export` (engine
  `POST exports/<key>/cancel/`, canonicalised like the other export calls), and reloads the page, which then shows
  the options form again. A 409 (it had just finished) or an unreachable engine shows a warning message. Any other
  POST goes on to the form as before.
- **Grouping:** `ExportForm.group` (none, week, month; default none) under Options, passed on by `start_export`
  only when set. The engine merges lone network-fee rows and receive-only income rows per period (see the backend
  logbook). `chosen_options` adds "Group small rows: Per week/month" to the options line; "none" adds nothing, so
  earlier reports read as before.
- **Fees:** nothing new on the website. Fees have been in the CSV since the engine's 2026-10-14 change; the
  grouping is the answer to "Koinly charges per row".

## core/templatetags/core_extras.py nft_counts, snippets/nfts.html, snippets/dynamic/nfts.html - NFT counts line (2026-12-02)

Wiki request #29 (pin.algo, 2022-12): "a total number of NFTs, NFDs, and other selectable entries". The NFT section
heading showed the number of collections only. It now reads "1,234 NFTs in 56 collections · 12 NFDs" in both
designs (`data-nft-counts`), from the collections' `amount`. NFDs are the collections the engine names "NFD ..."
(`nft/collection.py`), counted apart and left out of the collection count. Computed at render time from the page's
own data, so the shared page cache is fine. Free for everyone, as the plan proposed and the user agreed
(BACKLOG-PLAN section 8, 2026-12-01). "Other selectable entries" is not built: no reader asked for a choice of what
to count. In design 1 the heading is uppercase, so the line is too; `normal-case` would need a stylesheet rebuild.

## templates/desk_display.html, core/views.py DeskDisplayView - desk price display how-to (2026-12-02)

Wiki request #58 (SideQuest, Discord, issue #1293): a small wifi gadget showing one asset's price. The software part
only, as the plan proposed and the user agreed (BACKLOG-PLAN section 8, 2026-12-01): a static page at
`/how-to/desk-display/` (in the sitemap) naming the two keyless endpoints a device can poll, the Vestige-compatible
`api/vestige/assets/price` (up to 100 assets, 60 a minute per IP) and the free daily candles
`api/v2/prices/<id>/daily/` (30 days, 60 a minute per IP), with the JSON field to read and a polling rule.
- **No reference sketch.** The plan offered MicroPython for an ESP32; it must run on a real board before it is
  published, and nobody has one to test with. Add it under `static/desk-display/` once someone does.
- **No hardware sale, no holder eligibility:** business decisions (stock, shipping, support), and payments would be
  in ASASTATS only.

## api/value.py - Maximum Value Engine value of an asset amount (2026-12-02)

Wiki request #48 (DragMZ, 2022): `GET /api/v2/asas/<id>/value/?amount=<base units>&currency=algo|usd`, over engine
56454b9's `internal/assets/<id>/value/`. It answers `{asset_id, amount, currency, value, proxy, venues: [{name,
amount, value}]}`: what selling the amount is worth now, split across the pools the way the portfolio values
holdings. The schema description says how it differs from the spot price (`api/vestige/assets/price`) and from a
router quote (no fees, limits or discount).
- **Tiers:** JWT or server key with `CanAccessApiPermission` and the default v2 throttles, like the rest of API v2
  (Asastatser and up once `API_TIER_ENFORCED` is on), as the plan proposed and the user agreed (BACKLOG-PLAN
  section 8, 2026-12-01). No free variant.
- **USD:** ALGO's latest USD price from `internal/prices/latest`, multiplied in here; 503 when there is none.
  The engine does not give USD because the router's price map is per process (see the backend logbook).
- **No cache:** the request was "near real time"; the engine reads live pools.
- `integration_tests/test_value_integration.py` needs the engine change in `~/dev/backend/engine` first.

## core/views.py SwapEntryView, templates/_swap_entry.html, config/settings/base.py - My NFT groups widget (2026-12-02)

Wiki request #30, widgets de88312. `nftgroups` joins `INHOUSE_WIDGETS` (static and template paths; the widgets
repo's own list mounts its URLs). The per-reader partial renders `#nftgroups-root` (the page, the two widget URLs,
whether the reader is signed in) and loads `nftgroups/nftgroups.js` for every reader, anonymous too, because groups
kept in the browser need no account. It sits above the `is_authenticated` return in `SwapEntryView` for that
reason. `widget_hidden(request, "nftgroups")` leaves it out where the widget is switched off.

## templates/nft_market.html, core/views.py NftMarketView - NFT market statistics page (2026-12-02)

Wiki request #44, over engine 1fe2cfc's `internal/nft/market-stats/` (written daily by `nftmarketstats`). A public
page at `/nft/market/` (in the sitemap), cached like the other static pages: one `<details>` per window (last 24
hours open; 7 days, 30 days, all time) with the window's totals and NFD totals in the summary and the top 100
collections by volume, then the monthly volume as a table with a bar per month (no script; the bar's height is an
inline style because `h-2` is not in the built stylesheet). Before the first engine run it says the statistics are
not ready. The text says wash trades are not filtered and what is dropped instead.
- The context variable is `market`, not `stats`: Tailwind's scanner read the word in the template as DaisyUI's
  `.stats` and `test_stylesheet_build` asked for a rebuild.
- Collection names are plain text: the site has no collection page to link to.
- `integration_tests/test_nft_market_integration.py` needs the engine change in `~/dev/backend/engine` first.

## templates/features.html - Top Holders wording after a no-ai-slop pass (2026-12-02)

41a322d's four bullets went live on 2026-12-01 without the pass. Rewritten at the user's request: two short
sentences instead of one long clause, "never ranked" instead of "looked through ... listed apart", a bullet for LP
pools (095c785) and staking apps (2d4a8cc), and "assets or apps" in the allowance, since an app's stakers count
against the same daily allowance. The Subscriptions page's "Top holders: 3 new assets a day" is unchanged.

## templates/holders.html - intro and contracts note, same wording as the Features page (2026-12-02)

The page's intro and the "Contracts and the reserve" note used the old phrasing ("looked through ... listed
apart", "belongs to the accounts behind them"). They now say what the Features bullets say since 66afd37: amount =
wallet balance plus pools, farms, staking and lending; pools, apps and the reserve are never ranked and count for the
accounts behind them. The stakers intro `holders.js` swaps in (`MESSAGES.stakersIntro`) is unchanged.

## website/templates/daovoting/_vote_panel.html - TestNet hint on the vote panel (2026-12-02)

Testnet session 4 (app 777468304, session 1): two governors could not vote. Pera
showed "Could not validate WalletConnect transaction, caused by: invalid testnet
genesis" (screenshot in the workspace, `dao-voting/testnet-dry-run/IMG_6721.webp`).
Pera checks a transaction's genesis against the node the app is set to; their Pera
was on MainNet and the vote is a TestNet call. The chain id 416002 sent since
2026-11-25 (`withChainId`) does not make Pera switch: it connects, then refuses at
signing. Disconnect and reconnect alone does not help, which is what they were told.

The panel now says so on testnet only (`data-vote-network-hint`): switch the wallet
app to TestNet (Pera: Settings → Developer Settings → Node Settings) before
connecting. Mainnet pages are unchanged; on mainnet the reverse happens to a governor
who leaves Pera on TestNet after the trial ("invalid mainnet genesis"), worth a line
in the mainnet announcement.

Tests: two assertions in the open-session panel test and a mainnet test without the
hint. Not run here on 2026-12-02: the test database refused the `.env` password; the
template block was rendered by hand for both networks.

## website/templates/daovoting/_vote_panel.html - Defly in the TestNet hint (2026-12-02)

The hint above now gives Defly's path too, as the user gave it: More → Preferences →
Advanced → Developer mode Enabled. Tests not run here, for the same reason.

## website/core/forms.py ExportForm.group - "Group small rows" select clipped (2026-12-02)

The user saw the chosen item ("No grouping") not fit its box, vertically off. The form is `.form-fields`, and
`.form-fields select` in input.css (padding 0.5rem 0.75rem, line-height 1.75rem, `font: inherit`) is more specific
than daisyUI's `.select`/`.select-sm`, which fix the height at 2rem. So 2.75rem of content sat in a 2rem box.
Chromium hides it fairly well; Firefox clips the text. The widget now has no classes, like the profile form's bare
selects, so `.form-fields` sizes it exactly like the text inputs beside it. No stylesheet rebuild was needed.

## templates/desk_display.html - community firmware note (2026-12-02)

The user asked for this: community member @dragmz has already built firmware for such a device. The page now opens
with an info box under the header (`#firmware`) that points to the #gadgets channel of the Discord
(`discord.com/channels/906917846754418770/1327626448290316371`), plus the invite link for readers who are not
members yet (a channel link opens only for members). "Does not sell or support hardware" became "does not sell
hardware. Builders help each other in #gadgets", and the Credit section's "show us" links to #gadgets too.

## templates/base.html footer, faq.html, features.html, sitemap.html - links to pages linked nowhere (2026-12-02)

The user found that nothing linked `/how-to/desk-display/` and asked for every newly built page with no link.
Checked by URL name across templates, scripts and views, plus literal paths: `nft_market` (`/nft/market/`, #44) and
`desk_display` (#58) were reachable only from `sitemap.xml`. `profile_account` and `profile_watchlist` come from
the profile menu (`context_processors`). `optins`, `watchlist`, `idle_farms` and `consensus` are endpoints inside the
address page. `/dao/` stays unlinked on purpose (voting runs on testnet).
- **Footer (user's choice of three layouts):** six groups in `sm:grid-cols-3` (two rows of three, two columns on
  phones). Product: Features, Subscriptions, the stores. Explore: NFT market statistics, P&L methodology, FAQ ("stats" alone would read to Tailwind as the daisyUI class).
  Developers: API, Desk price display, GitHub (moved from Community). Token, Community and About are unchanged
  otherwise. Five columns would have needed `lg:grid-cols-5`, which is not in the built stylesheet (a rebuild of
  the pinned toolchain), so that layout was rejected.
- The desk display is also linked from the FAQ (Developers: "Can I build a desk price display?") and from Features
  (Price History).
- The HTML sitemap page (`sitemap.html`) renders only the names it knows, so methodology, the NFT market page
  and the desk display were missing from it although they are in `config/sitemaps.py`. All three are added.
  `FooterLinksTest.test_core_footer_has_six_groups` pins the groups.

**Addition (2026-12-02, same day):** the user moved Sitemap from About to Explore, beside FAQ. About is now the
account action, About, Privacy, Disclaimer, and Home for signed-in readers.

## website/static/js/holders.js hasStakersLink - the engine decides the Stakers link (2026-12-02)

The contracts list showed a Stakers link for every app except "pact escrow" (`NO_STAKERS_LINK`). The stakers audit
of 2026-12-02 found the link leading nowhere for order books, managers, consensus platforms and apps that hold none
of the asset (see the backend logbook, `core/holders.py` entry of the same date). The engine now sends `stakers` on
every contract, and `hasStakersLink` follows it. Runs stored before the flag (served for a week) keep the old rule.

## website/core/views.py NftMarketView, BaseStaticPageView.cache_timeout - /nft/market/ cached 15 minutes (2026-12-02)

The engine rebuilds `market.json` hourly from 2026-12-02 (deploy cron at minute 41; it was daily at 05:41). At the
static pages' `CACHE_TTL` (5,310 s in production) readers would still often get a copy one or two runs old. So
`BaseStaticPageView` reads its timeout from a `cache_timeout` attribute (default `CACHE_TTL`, so every other static
page is unchanged), and `NftMarketView` sets `CACHE_TTL_NFT_MARKET` (900 s). The view only reads one small JSON from
the engine's internal endpoint, so a short cache costs little. Worst case, the page is about 75 minutes behind the
purchase files.

## website/walletauth/gating.py - the authorized profile address counts as linked (2026-12-03)

asastats/channel#1404: the Dust Sweep button never showed for a reader whose only address was a primary authorized
before the wallet registry existed. That address has no `LinkedAddress` row. `walletauth/signals.py` never creates
one, and `walletauth/linking.py` creates it only when the address goes through the wallet flow. Until then
`linked_addresses_for_user` found nothing, so the server left `#id-dustsweep` out. The reporter removed the address on
the profile page and added it again, and the button appeared, which confirms it. Production count on 2026-12-03:
59 of 82 authorized profiles have no primary row, all with a blank `auth_method` (authorized before that field).

The same check gates the Swap button, the ASA Stats router widget, Folks and liverefresh, and
`algorand_addresses_for_user` is the router fee tier's address set. So those readers' primary ASASTATS weren't counted
toward the discount either.

Both functions now also count `Profile.address` when `address` and `authorized` are both set, the same rule as
`daovoting/panel.py linked_seats` (2026-11-25). An unauthorized address (free text on the profile form) still
doesn't count. A legacy EVM profile address matches only its `0x` form and adds nothing to the fee tier, because the
lsig counterpart needs algod and this module must not call it. EVM profiles came through the wallet flow, so they
have rows anyway.

A data migration that creates the missing rows was rejected for now. `canonical_address` is globally unique, and
another profile may hold the same address as a secondary, so the migration would have to pick a winner.

## Repository-wide - module constants just below the imports (2026-12-03)

User policy, from the start of the translation work: module-level constants and variables go just below the
imports, never between functions or classes. Applied in fe14f32 and in the commit carrying this entry, with
`asastats_work/translations/check_constants_top.py` (it lists offenders) and `move_constants_top.py` (it moves them,
keeping comments and order) in the workspace.

Exceptions that stay where they are: a value built from a function or class of the same module (`urlpatterns` built
by a helper, `ACCOUNT_RESOLVERS`, `VERIFIERS`, `ProfileFormSet`) is "pinned" just after what it needs. Settings
modules consist entirely of assignments and are not touched. Enum, `NamedTuple` and `TypedDict` classes count as
constant declarations, not code. `core/tests/test_sign_in_with_apple.py` had a second import block halfway down; it
was merged into the first so that `_KEY` could move.

## website/templates/features.html, subscriptions.html - Top Holders wording, second pass (2026-12-02)

A second no-ai-slop pass on the Top Holders section (the first was 66afd37). Bullets drop their full stops, like the
neighbouring Features sections. The pools-and-apps bullet now says where the contracts are listed ("under the
table"). LP pages and Stakers links are two bullets, and the limit names the tiers first. The Subscriptions lines say
"Top holders and stakers: N new assets or apps a day", since the daily limit counts apps too.


## website/functional_tests/base.py create_session_cookie profile_address - unlinked tests use another address (2026-12-03)

Four functional tests of an "unlinked" reader failed after the walletauth gating fix (b5977d9, an authorized
profile address counts as linked): `AsastatsRouterPageUnlinkedTest`, `DustSweepPageUnlinkedTest`,
`DustSweepAddressPageEntryTest.test_an_unlinked_reader_is_offered_nothing` and
`SwapModalUnlinkedTest`. `create_session_cookie` gave every user an authorized profile address equal to
`TESTING_ADDRESS`, which is the address those tests open, so their reader owned it as a legacy profile and the gate
correctly let them in. The code was right and the tests' premise had become wrong. `create_session_cookie` and
`create_cookie_and_go_to_index_page_tier` take `profile_address` (default `TESTING_ADDRESS`, so the other callers are
unchanged), and the unlinked tests pass `OTHER_ADDRESS`, Algorand's zero address.

## website/languages, config/settings/base.py, templates/base.html - the i18n machinery (2026-12-03)

Step 1 of the translation plan (`asastats_work/translations/PLAN.md` in the workspace). Nothing is translated yet;
this is the plumbing the catalogues will plug into.

**Languages.** `LANGUAGES` holds the first wave agreed with the user on 2026-12-03 (en, hr, de, es, fr, zh-hans,
uk), chosen from fourteen days of GeoIP counts. `LANGUAGE_CODE` became `en` (it was `en-us`; the formats are
the same). Catalogues go in `website/locale/` (`LOCALE_PATHS`), which does not exist until the first
`makemessages`.

**No language prefix in the URLs** (decision D1). `core.urls` ends in a bundle-name catch-all and addresses sit at
the root, so `/de/` would collide with bundle names and with the app's deep links. The language comes from, in
order: `Profile.language` (`UserLanguageMiddleware`), the `django_language` cookie the switch sets, then
`Accept-Language` (`LocaleMiddleware`). `/language/` and `/jsi18n/` are new root paths; `is_system_reserved_url_path`
reads `config.urls`, so they became reserved bundle names on their own. A bundle already named `language` or
`jsi18n` would now be shadowed; nobody checked the production table for one.

**`/api/` and `/widgets/` are always English** (`languages.services.ENGLISH_ONLY_PREFIXES`). For the API this is
decision D8: outside clients never asked for a language, and DRF's own messages would otherwise follow the browser.
`?lang=` comes later. For the widgets it is temporary: their templates (the widgets repository) have had no
number audit yet, and they are embedded on other sites, where a German browser would get `1,5` in the attributes
their scripts read. Plan step 4 lifts it.

**The switch is CSRF-exempt and carries no token.** It sits in the footer of cached pages (`cache_page` on the
address page and the static pages), and a token rendered into a cached page belongs to whoever filled the cache, so
the next reader's POST would be refused. What an attacker gains from a forged POST is changing somebody's language,
and the session cookie is SameSite=Lax, so a cross-site POST cannot reach the profile either. `next` is checked with
`url_has_allowed_host_and_scheme`, so the switch is no open redirect. `next` is `request.path`, never `get_full_path`: the first
full suite run caught the app sign-in ticket (`/app/auth/return/?ticket=`) echoed into the page, which
`test_core_views_appauth_return_neither_echoes_nor_redeems` forbids. A query string is dropped on switching.

**The profile choice is on the settings page, not on appearance.** The plan said appearance, but that page is for
Asastatser and up, and a language must not be a paid feature. The footer switch is for everyone; the settings
section stores the choice on the account for other devices. `UserLanguageMiddleware` only looks at the user when
the session cookie is present, so an anonymous request costs no session read.

**`cache_page` and languages.** `cache_page` keys on `get_language()` when `USE_I18N` is on, so the cached address
and static pages split per language once the middleware has run. `LocaleMiddleware` adds `Vary: Accept-Language`
after the view-level `cache_page` has learnt its key (the same reason `Vary: Cookie` plays no part there, see
`BaseAddressView.dispatch`), so the browsers' many `Accept-Language` strings do not fragment the entries further:
one entry per language. The low-level `cache.set` uses (notices, capabilities, NFD names, opt-ins, consensus,
staking, supply, prices, Vestige) all store data, not rendered text, and none needed the language in its key.
There is no `{% cache %}` fragment anywhere.

**JavaScript catalogue.** `JavaScriptCatalog` at `/jsi18n/`, loaded before `site.js` from our own origin, so the
CSP's `script-src 'self'` allows it. `cache_page` keeps it an hour on the server and in the browser; the `?l=`
query is there only so that the browser's cache keeps one copy per language. It also publishes Django's number
formats (`django.get_format`), which `display.js` now reads.

**Error pages stay `lang="en"`.** `rendererrorpages` renders them once for nginx, with no request language. They get
per-language copies when their text is marked (step 2).

## website/utils/charts.py, website/templates/snippets - machine numbers unlocalized (2026-12-03)

Django 5 always localizes template output, so under German `data-val="{{ value }}"` renders `1,5` and every
`parseFloat` in `address.js`, `display.js`, `toolbar.js`, `dynamic.js` and `consolidated.js` reads 1. Found by
running the whole suite (5,737 tests) with `LANGUAGE_CODE = "de"` and a pytest plugin that recorded every rendered
template's attributes and inline scripts holding a digit, comma, digit. With no catalogues yet, a German render
differs from an English one only in number format, so every hit was a localized number.

The rules that came out of it:

- A number a script reads gets `|unlocalize`.
- `floatformat` ignores `{% localize off %}` and `|unlocalize` (it returns a string): it needs the `u` suffix,
  `floatformat:"4u"`. The same holds when it is called from Python, which is why `utils/charts.py` passes `"8u"`:
  the chart JSON is a list of `floatformat` strings that `parseFloat` reads.
- Integers are safe while `USE_THOUSAND_SEPARATOR` stays off, which is Django's default.
- Visible figures (`floatformat:"2g"`, tooltips in `data-tip` and `title`) may follow the language (decision D6).

`core/tests/test_unlocalized_numbers.py` renders both address designs under `de` and fails on a decimal comma in any
`data-*`, `style` or `value` attribute outside a short list of text attributes, or in a JSON script.

## website/static/js/display.js shorten, NUMBER - figures read in the page's language (2026-12-03)

`shorten` and `mask` find figures in visible text with `NUMBER`, which knew only English notation: under German,
`1.234.567,89` would have been read as 1.234 and the short figure would have been nonsense. The pattern is now built
from Django's `THOUSAND_SEPARATOR` and `DECIMAL_SEPARATOR` for the page's language, through `django.get_format` from
`/jsi18n/`. Without the catalogue (the Jest tests), it is the English pattern; for English it is the same pattern
as before, checked with node against the old one on the test strings. `COMPACT` still formats with `en-US`, like the
other script-made figures (`toLocaleString("en-US")` in `address.js`, `optins.js`, `consensus.js`). Whether those
follow the language is a step 2 question.

## website/javascript_tests/index.html - fixture regenerated for the language switch (2026-12-03)

Regenerated with `REGENERATE_JEST_FIXTURE=1` after the footer gained the language switch and `/jsi18n/`. The diff
also carries changes older than this one (the new slogan, the Explore and Developers footer columns): the guard
compares structure, not text, so they had not been picked up. The widgets' historic fixture was regenerated in the
same run (widgets logbook).

## website/templates - strings marked for translation, area 1: layout, navigation, footer, error pages (2026-12-03)

Plan step 2, first area: `base.html` and its shells (`base_profile`, `base_home`, `base_bundlename`), the login
modal, wallet sign-in, theme picker, the message toasts, and the error pages. The navigation labels in
`core/context_processors.py` are `gettext_lazy`, so they are translated per request rather than at import.

Conventions used here and in the areas that follow:

- A sentence is one msgid. Variables go in with `{% blocktranslate with x=... %}`; template tags that output a value
  (`explorer_name`, `fiat_figure`) are called with `as` first, since `blocktranslate` cannot hold a tag.
- Plurals use `{% blocktranslate count %}`, never `|pluralize`, which only knows English.
- Brand, wallet and dapp names, tickers (ALGO, ASA, NFT) and "API" are left as they are.
- Shared shapes share msgids: "%(name)s logo", "Sign in with %(provider)s", "Show in %(explorer)s".

**Error pages.** The six templates carry `<html lang>` from the active language and their text is marked. 404, the
CSRF 403 and 500 are also rendered by Django, so those follow the reader. The copies `rendererrorpages` writes for
nginx are rendered once, without a request, so they stay English. Per-language copies would need nginx to choose a
file by cookie or `Accept-Language`: a deploy change, not done.

## website/templates/address*.html, snippets - strings marked for translation, area 2: the address page (2026-12-03)

Plan step 2, second area: both address designs, the swap entry, the NFT collection items and the address snippets.

- **Live log.** `dynamic/livelog.html` builds each row as whole sentences ("Exchanged %(outs)s for %(ins)s",
  "Floor of %(name)s from %(old)s to %(new)s ALGO") instead of a verb plus a separate legs partial, which no other
  language could reorder. The legs come from the new `legs_text` filter (`core_extras`): "1.5000 ALGO, 20 USDC",
  with "an asset" for a leg that has no name or decimals. The `livelogleg` partial is gone.
- **Plurals** are `blocktranslate count` throughout (assets, collections, the live log's gap row, the minutes in
  the swap entry, `show_more` by noun).
- **Tax export.** `taxfinished.html` became separate sentences for each count, and `taxprepare.html` has two whole
  sentence variants; the wording an integration test asserts ("Worth amounts in USD. Your currency is set in your
  profile.") is unchanged.
- **Kept as a label beside a link or a counter**, because the link text stands alone: "Listed at", "Escrowed by",
  "Floor price on", "Priced from direct ALGO pools only.", and the section titles before their count badges.
- `data-venue` and `data-noun` stay English keys; scripts read them.

## website/templates - strings marked for translation, areas 3 to 6 (2026-12-03)

Plan step 2, areas 3 (profile, bundle names, subscriptions, API keys), 4 (account and social sign-in pages, app
sign-in, DAO voting, export, top holders, NFT market, desk display, asset reports), 5 (index, FAQ, features,
methodology, about, tokenomics, sitemap page) and 6 (terms, disclaimer). Same conventions as area 1; one
`blocktranslate` per paragraph or list item, never one per page. A paragraph whose wording changes with a flag
(`PURCHASE_HIDDEN`, `APP_CLIENT`, a provisional DAO total) became whole-sentence variants under `{% if %}`.

- **Counts with two numbers** ("2 seats, 4 sessions", "5 hours of real-time refresh, topping up by 30 minutes")
  build each counted phrase with `blocktranslate count ... asvar` and put the phrases into one sentence.
- **DAO countdown days** stay without a plural form: `summary.py` rounds them to one decimal, and gettext's
  plural rule wants an integer.
- **Fixed in passing:** the sign-in link on `socialaccount/login_cancelled.html` was `href="url 'account_login'"`,
  a literal string, so it pointed at a relative path that does not exist; and "databnase" in the bundle-delete
  description.
- **Legal pages** (decision D4): `snippets/english_prevails.html` adds "This is a translation. If it differs from
  the English version, the English version prevails." under the heading of `terms.html` and `disclaimer.html`
  whenever the page language is not English (`languages/tests/test_views.py::TestLanguagesLegalPages`).
- **Not done here:** the website privacy policy is `static/auth_privacy.html`, served by nginx before Django, so
  translating it needs either a template or per-language static copies chosen by nginx; left English until the
  user decides. `asm-privacy.html` (the app's policy) is also still English. Keywords blocks stay English.

## website/utils/constants, core/forms.py, core/views.py, assetfeedback - Python messages marked (2026-12-03)

Plan step 2, area 7. Message, help-text and error constants in `utils/constants/users.py`, `tax.py`, `core.py`
(`INVALID_ADDRESS_TEXT`) and `core/appclient.py` are `gettext_lazy`, so each is translated when it is shown, in the
reader's language, not once at import. `.format()` on a lazy string works and returns a plain string.
`SERVER_KEY_COUNT_ERROR` is `ngettext_lazy(..., "limit")` and is filled with `% {"limit": n}`: 2 and 5 keys take
different plural forms in Croatian and Ukrainian. Form labels, the asset report's kinds (`AssetFeedback.Kind`) and
the settings page's "preference saved" messages are marked; the tax export's option summary uses `gettext` at
call time.

The account emails (confirmation, password reset: HTML, text and subjects) are marked; allauth sends them inside
the request, so they go out in the reader's language. The text emails use `WEBSITE_NAME|default:"ASA Stats"`
because nobody checked whether allauth's mail context carries the context processors' names. The HTML sources in
`templates/account/email/template/` are not loaded by anything and were left alone.

**JSON-LD stays English.** The URLs carry no language and crawlers send no `Accept-Language`, so search engines only
ever see the English page; translated structured data would never be indexed, and a quote in a translation would
break the JSON.

Not marked: the Django admin's labels and validation messages (`core/models.py` notices), the engine's own text
(decision D3, later), and the chart category labels that scripts use as keys (`RATIO_KEYS`, `BAND_LABELS`).

## website/static/js - visible strings through gettext (2026-12-03)

Plan step 2, area 8. Scripts call `gettext`, `ngettext` and `interpolate` from the `/jsi18n/` catalogue directly.
Every page script loads in `otherfooter`, after the catalogue, so a call at load time (the `MESSAGES` tables) is
safe; `preferences.js` and `csp-safe-handlers.js` load in the head, before it, and hold no visible text. Sentences
built by `+` became `interpolate` with named placeholders; "1 seconds" and "Show 1 more collections" are gone.
`javascript_tests/test_helpers.js` defines English stand-ins with Django's own rules.

`data-venue`, `data-noun` and the chart labels stay English keys. Script-made numbers still format with `en-US`
(`toLocaleString`, `Intl.NumberFormat`): whether they follow the language (decision D6) needs `shorten`/`mask`
checked against each language's separators first, since French and Ukrainian group with different spaces in Intl
and in Django.

## website/locale - catalogues for the first wave (2026-12-03)

Created by `makemessages` for hr, de, es, fr, zh_Hans and uk after plan step 2 marked the strings: 1,395 template
and Python msgids (`django.po`) and 133 script msgids (`djangojs.po`), all untranslated, with `.mo` compiled and
committed beside each `.po`. Excluded from extraction: the widgets, votingdapp and permissiondapp submodules, all
tests, and the minified and bundled scripts. A copy filled with msgstr = msgid passed `msgfmt -c`, so the
placeholders are consistent. The exact command is in `asastats_work/translations/HANDOFF.md` of the workspace.

## website/templates/legal/auth_privacy.html, core/management/commands/rendererrorpages.py, deploy nginx - pages nginx serves, one copy per language (2026-12-03)

The website privacy policy was a raw file, `static/auth_privacy.html`, that nginx served at `/auth_privacy.html`.
It is now the template `templates/legal/auth_privacy.html` (moved with `git mv`, strings marked), and
`rendererrorpages` renders it beside the four error pages, every page once per language in `settings.LANGUAGES`:
`404.html` stays the English copy under its old name, the others are `404.hr.html`, `404.zh-hans.html` and so on,
35 files for seven languages. The deploy already runs the command and its `changed_when` reads the same line.

nginx chooses with two maps in `site_http_block.conf`: `$cookie_django_language` first, and when that is absent or
unknown the first tag of `Accept-Language`; both give `""` for English or `.<code>`. Each location then does
`try_files /404$site_lang.html /404.html`, so a missing copy falls back to English. `core/tests/test_commands.py`
asserts the maps' codes equal the settings' and that every location carries the `try_files`, so adding a language
fails a test until nginx knows it. The policy location got no `Vary` header: an `add_header` inside a location
drops every inherited one, here `ssl.conf`'s HSTS, nosniff and CSP. The policy is not given a long `expires`, so a
cached copy in the wrong language is not a practical worry. The old raw address `/static/auth_privacy.html`
answers with a 301 to `/auth_privacy.html`.

Known gap: nginx cannot see the profile. A signed-in reader with a saved profile language but no language cookie
(cookie cleared, new browser) gets the Accept-Language choice on these pages, while Django pages follow the
profile. Setting the cookie on sign-in would close it; not done.

Without nginx (development, tests) `core.views.html_file` renders the template in the request's language, through
`utils.constants.core.TRANSLATED_FILES`.

`LANGUAGE_COOKIE_AGE` is now a year: Django's default ends the cookie with the browser session, which would have
made the nginx choice forget the language on every restart. The policy says so in its cookies paragraph ("If you
choose a language, a third cookie remembers it for a year..."), and "Last updated" moved to 3 December 2026; that
wording is new legal text and awaits the user's review. The app policy (`templates/asm-privacy.html`) stays English
only (asked by the user, agreed 2026-12-03). A translated policy shows the `english_prevails` note.

Update 2026-12-03: the user approved the new cookie sentence and the "Last updated" date.

## website/static/js/numbers.js, daovoting/templatetags/dao_tags.py, core_extras.nft_counts, holdings._pool_algo - numbers in the reader's format (2026-12-03)

Decision D6, answered by the user: visible numbers follow the reader's language. Server side, `micro`, `grouped`
and `nft_counts` use `django.utils.formats.number_format(..., force_grouping=True)` instead of f-string `:,`, and
`_pool_algo` returns a number that `subscriptions.html` passes through `integer_comma`. `nft_counts`' text was
English built by hand and is now three `ngettext` messages plus a joining `gettext`.

Scripts: `numbers.js` loads in `base.html` right after `/jsi18n/` and gives `window.Numbers` (`format`,
`formatter`, `locale`), which replaced every `"en-US"` `toLocaleString` and `Intl.NumberFormat` and the visible
`toFixed` percentages. It formats with Intl in the page's `<html lang>` and then swaps Intl's group and decimal
signs for Django's `THOUSAND_SEPARATOR` and `DECIMAL_SEPARATOR` from the catalogue. That swap answers the worry in
the area 8 entry above: Intl groups French with U+202F and Ukrainian with U+00A0, Django may differ, and
`display.js` `shorten`/`mask` parse figures with Django's signs, so a script-made figure must use the same ones as a
server-made one. Compact notation keeps the language's own suffix ("1,23 mil." in Croatian); `mask` hides the
figure and leaves the suffix. Chart.js formats its tooltips itself, so `address.js` and `consolidated.js` set
`Chart.defaults.locale` before each chart. Still English on purpose: the machine numbers in `utils/charts.py` and
data attributes (entry "machine numbers unlocalized" above), and `byaddress.js`' CSV column (`toFixed(6)`).

`javascript_tests/numbers.test.js` covers English without a catalogue, German and French separators, Django's
`zh-hans` code and a code Intl refuses. The whole Jest suite (49 files) passed once `node_modules` existed.

## website/javascript_tests/holders.test.js SECTION - translate tags rendered (2026-12-03)

The fixture reads `templates/holders.html` raw. Step 2 area 4 marked its title, so the test saw the literal
`{% translate "Top holders" %}`; it went unnoticed because Jest could not run on the Pi then. The fixture now
replaces simple translate tags with their English text, as Django renders them.

## wallet/src/i18n.ts, wallet/scripts/i18n-strip.cjs - the wallet package translated (2026-12-03)

Plan step 2, area 9. `bundle.js` and `app.js` are built from `wallet/` and were left out of areas 1 to 8, so the
vote panel, the sign-in cards, the resume notices, the manage page's step-up errors, the swap errors a reader can
act on and the app's sign-in, push and download messages were English on every language. 50 msgids now.

`i18n.ts` exports `gettext(msgid, params)`. It reads the `gettext` global that `/jsi18n/` defines and returns the
English msgid when that global is missing, which happens on `404.html` and the API pages' `_app_head.html`: both
load `app.js` without the catalogue. Placeholders are Django's `%(name)s` form, filled by the module itself so the
fallback fills them too. The import is named `gettext` because that is a keyword xgettext extracts by default.
Wallet names are always `%(wallet)s`, with a `Translators:` comment at the first use in each file; the vote panel's
"Option %(index)s (your vote)" and "Change to Option %(index)s" read the same as `_vote_panel.html`'s (django
domain) so the two catalogues agree. The `MESSAGES` objects in `app/push.ts` and `app/signIn.ts` became getters,
and `app/downloads.ts`' `DOWNLOAD_ERROR` constant became `downloadError()`, so the text is looked up when shown,
not when the module loads.

Left English on purpose: `swapBridge.ts`' integrity errors (backend signature checks, the divergence report, "Empty
transaction group"), "Unsupported chain", "Unknown wallet", "Unexpected vote method", "Invalid EVM address", "htmx
is not loaded on this page", and every `console` line. They report a bug in our code or in a widget rather than
something the reader can do, and they are read by us in bug reports. "Failed to load supported wallets" is
translated only where the manage page shows it; the vote panel and swap catch it and show their own text or none.
Server-sent `error` fields come from Django, already translated.

Extraction: xgettext 0.21 has no TypeScript parser, and the minified bundles rename functions. `i18n-strip.cjs`
writes the sources (no tests, no `setupTests.ts`, no `walletTestHarness.ts`) as ES2015 JavaScript into
`website/wallet_i18n/` with the wallet's own TypeScript `transpileModule`, `makemessages -d djangojs` reads them
there, and `--clean` removes the folder (also in `.gitignore`). esbuild was the plan's first choice and was
dropped: it removes ordinary comments, so the translator comments were lost (checked 2026-12-03). The `#:`
references in the catalogue point at `wallet_i18n/*.js` lines, not the `.ts` lines. The strip must run before
every `djangojs` regeneration, or the 50 wallet msgids go obsolete and `--no-obsolete` deletes them.

Tests: `i18n.test.ts` covers the fallback, a loaded catalogue, placeholders and a non-function global;
`voteBootstrap.test.ts` checks one translated card. The other tests run without a catalogue and still assert the
English text. Coverage stays at 100%.

## website/languages/tests/test_pages.py - every main page in every language (2026-12-03)

Plan §8. 16 public pages and 8 signed-in ones (the signed-in reader has the Cluster tier and an unauthorized
address, so no page redirects) are fetched with the language cookie set to each of the seven languages: status
200, `<html lang>` matching, and no template or msgstr syntax in the HTML outside `<script>` (`{%`, `{{`, `{#`,
their closers, `%(name)s`). Checked on 2026-12-03 by planting a Croatian msgstr "Pitanja %(oops)s" for the footer's
"FAQ": the hr run failed on it and de passed. The address and bundle pages are left out because they call the API.

Found while writing it, not fixed: `/profile/authorize/` returns 500 for a signed-in reader whose profile has no
address (`Profile.address_authorization_note` → `truncated_timestamp_and_address("")`). The page is only linked
when there is an address, so only a typed URL reaches it.

### website/languages - `/widgets/` follows the reader's language (2026-12-03)

Correction to "`/api/` and `/widgets/` are always English" above: the user wants the widgets translated. Plan step 4
is done in the widgets repository (numbers unlocalized and tested, every widget marked, its own `locale/`), so
`ENGLISH_ONLY_PREFIXES` is `("/api/",)`. New `languages.services.language_from_scope(scope)` gives a websocket the
language the middlewares would pick (saved profile language, language cookie, Accept-Language, default); the
historic consumer uses it. `languages/tests/test_pages.py` now renders the seven widget pages in every language
too, for a valid address (an invalid one redirects); its leak check skips single-quoted attributes, which hold JSON
(`hx-headers`, `hx-config`). The engine's server-to-server calls under `/widgets/alerts/` send no Accept-Language
and get the default.

## website/core/models.py, core/views.py — `/profile/authorize/` without an address (2026-12-03)

A signed-in profile with no address got a 500 on `/profile/authorize/` (only by typing the URL: the profile page
shows the Authorize link only when an address is set). The page renders `address_authorization_note`, which hashes
the address and fails on `int('', 16)`; `/profile/authorize/check/` failed the same way in
`check_authorization_transaction`. Found by `languages/tests/test_pages.py` work, which signs in with an address.
`Profile.can_access_authorize` now also requires an address, so both URLs redirect to the profile page.
`ProfileAuthorizeCheckView` got `CanAccessAuthorizeMixin` (it had no permission check at all) and its work moved
from `dispatch` to `get_redirect_url`, because an overridden `dispatch` runs before the mixin's test. An already
authorized profile opening the check URL is now sent to the profile page without a message instead of re-checking.

## website/languages/middleware.py, languages/services.py - the saved language reaches nginx (2026-12-04)

Closes the known gap noted under the 2026-12-03 nginx entry above. `UserLanguageMiddleware` now sets the
`django_language` cookie whenever it applies a signed-in reader's saved `Profile.language` and the request's cookie
is missing or differs. nginx reads only that cookie (then Accept-Language), so from the reader's next request on, the
error pages and the privacy policy nginx serves are in the profile's language. The cookie is set only once: once it
matches, responses carry no `Set-Cookie`. Nothing is set on `/api/` (always English) or for a saved language the
site does not offer. The cookie code moved from `views.save_language` to `services.set_language_cookie`, so the
switch and the middleware write the same cookie. There is no cache middleware, so a `Set-Cookie` cannot be cached and
served to someone else; check this again if one is ever added.

## config/settings/base.py LANGUAGES, deploy nginx site_http_block.conf - second-wave languages (2026-12-04)

The second wave (pt-br, nl, it, pl, ja, ko, id, tr) gets its catalogues in `website/locale` and the widgets' as each
is drafted, but a language joins `LANGUAGES` (and both nginx maps, kept in step by
`core/tests/test_commands.py`) only once its frontend and widgets catalogues are complete, so the switch never
offers a half-translated language. The empty catalogues of the others may sit in the working tree uncommitted.
Plural counts come from Django's catalogues: pt_BR and tr `n > 1` (0 is singular), nl and it 2, pl 4, ja/ko/id 1.

## website/languages/engine_msgids.py, languages/templatetags/engine_text.py — the engine's English translated at render (2026-12-04)

Translations plan step 3, decision D3 (`asastats_work/translations/BACKEND-PLAN.md`; engine side in
`backend/docs/logbook.md`). The engine marks its reader-facing phrases with `utils/i18n.py` `gettext_noop` and
`ngettext_noop` (no change to its output) and sends `name_phrase`, `info_phrase` and `title_phrase` objects
(`msgid`, `args`, `plural`, `count`) next to English that has values in it.

- `scripts/engine_msgids.py` reads the engine's marked calls from the workspace checkout
  (`../../backend/engine`) and writes `languages/engine_msgids.py`, which only makemessages reads. Rerun it after
  an engine change; `--check` exits 1 when the module is out of date. 176 msgids on 2026-12-04, all empty.
- Filters: `engine_text` (type, linked-data text) is `gettext` of the value; `engine_field:"name"` reads `name`
  and `name_phrase` from the object itself. Django raises on a missing variable used as a filter argument, so
  `program.name|engine_phrase:program.name_phrase` broke every program without a phrase; that is why the filter
  takes the object. A phrase is translated, then filled with `str.format(*args)`; a translation that doesn't
  fit its args falls back to the English.
- Comparisons in the templates (`program.type == "Balance"`, `ld.text == "Source LP token"`) and
  `data-farm-line` keep the raw English: scripts and template branches key on it. `data-search` carries both.
- The catalogues were regenerated for all 14 languages. makemessages added 28 fuzzy guesses per language;
  they were emptied by a script that leaves the header alone. `msgattrib --clear-fuzzy --empty` emptied the
  fuzzy header too, lost the charset and stripped every non-ASCII letter, so never use it on these files.
- `program_url_title` ("Go to %(name)s application") is now translated; it was missed in step 2.
- Cached payloads from before the engine deploy have no phrase fields; the filters show the English text.

## website/templates/address_dynamic.html — `as total` hid the NFT holding from the band (2026-12-04)

The i18n step 2 commit (df3e4da5) rewrote the band's USD line as
`{% fiat_figure ... as total %}{% fiat_figure ... as price %}{% blocktranslate %}{{ total }} ... {{ price }}`.
A simple tag's `as` writes into the current context scope, which here is the
`{% with total=account.total %}` at the top of the page. From that line on
`total` was the formatted USD string, so `snippets/dynamic/band.html` (included
further down with `total=total`) read `nft` off a string, `allocation_bands`
got 0, and the NFT category vanished from the band: the bug
`integration_tests/test_address_dynamic_integration.py::test_integration_the_allocation_band_reports_the_nft_holding`
was written for, back by a different route. Fixed by naming the figures
`usd_total`/`usd_price` and passing them in with
`blocktranslate with total=usd_total price=usd_price`, so the msgid
(`%(total)s %(code)s at %(price)s %(code)s/ALGO`) and every catalogue stay as
they are. `core/tests/test_dynamic_design_contract.py::TestTheAllocationBand`
now catches it offline. Rule: never give a `{% ... as name %}` a name the
surrounding template already uses.

## website/functional_tests/test_dustsweep_page.py — the plan wait follows the API timeout (2026-12-04)

`test_the_modal_closes_again` waits for the button to leave "Reading your holdings…" before clicking close
(18f14023: the plan's answer resizes the dialog and moves the button). That answer is the engine's live sweep plan
for 2EVGZ…, fetched through the website's proxy, and the wait was `wait_until`'s default 5 s. On the Pi, with the
engine running and slow, the plan took longer and the test timed out (2026-12-04, user's run). With the engine
down the proxy fails fast and the button reads "Nothing to sweep", so the slow path is the only one that failed.
`PLAN_TIMEOUT` is `ASASTATS_API_TIMEOUT + 5`: the proxy gives up after the API timeout and the button then changes
either way. Same reasoning as `SIGNING_TIMEOUT` in the same file; a passing run is not slowed.

## website/scripts/engine_msgids.py, languages/engine_msgids.py — covered by tests, pragma dropped (2026-12-04)

The coverage report listed `languages/engine_msgids.py` at 1% and the script's `main()` as missed. `.coveragerc`
sets `exclude_lines` itself, which replaces coverage's defaults, so `# pragma: no cover` on `_engine_msgids()`
never excluded anything here. The pragma is gone from the generator's `HEADER` and the regenerated module (only
that line changed); `test_engine_text.py` calls `_engine_msgids()` (gettext_noop and ngettext run fine in
the tests) and drives `main()` in write mode and `--check` (up to date, stale, missing target), with `TARGET`
pointed at `tmp_path`. Both files at 100%.

## website/templates/desk_display.html, base.html, faq.html, features.html, sitemap.html - "Desk display", not "Desk price display" (2026-12-05)

User (translations review): the device is not only a price display. @dragmz's firmware shows the portfolio's
value; the free price endpoints stay the point for everyone, but subscribers (Asastatser and up, the
`CanAccessApiPermission` tiers) and DAO governors can show anything the API returns. Title, footer link,
sitemap, FAQ and features drop "price"; the page gains "What it can show" and "Your portfolio's value"
(`/api/v2/<address|bundle|name>/`, `total.total` in ALGO, `total.totalusdc`; a server key suits a device because
it does not expire, Professional and Cluster only, otherwise a token pair refreshed by the device). The URL and
the `desk_display` name stay. All 14 catalogues drafted (workspace `drafts/LANG/18.json`).

## website/languages/context_processors.py, languages/templates/languages/switch.html - the footer's languages in two rows (2026-12-05)

User: the single row of 15 language names was wider than the footer grid and stood out. `language_rows` is
`offered()` split in two halves (first half one longer when odd); the footer includes the switch with
`rows=True` and gets two `<ul>`s inside one `role="group"`; the profile settings page keeps one wrapping list.
The button markup moved to `_switch_button.html` so both forms share it (ids `id-language<suffix>-<code>`
unchanged for the functional tests).

## website/templates/features.html, methodology.html - paragraphs and lists spaced (2026-12-05)

User: "Feature Requests & Community Input" ran its paragraphs and list together, unlike "Live Refresh".
Preflight zeroes `p`/`ul` margins and only `article` headings get spacing (`input.css`), so prose needs the
same wrapper the other sections use: `<div class="mt-3 space-y-4 text-base-content/80">`. A scan of every
template for adjacent block siblings without spacing (scratch script, not kept) found the same in all of
`methodology.html`; each section is now wrapped. The other hits were components with their own CSS classes
(widgets' `pnl-*`, `alerts-*`, the dynamic page) or data cards (DAO pages), left alone. No new utility class,
so `style.tw.css` did not change for this.

## website/utils/constants/core.py - slogans and layout names translated (2026-12-05)

User: constants in `utils.constants` are to be translated like `users.py` and `tax.py` (not `nameservice.py`).
`ASASTATS_SLOGANS` and `ADDRESS_LAYOUTS` `name`/`summary` are `gettext_lazy`; `random_slogan()` returns
`str(...)` so the index gets the reader's language at render. `/api/v2/settings/` still serves the slogans in
English (`/api/` is English-only). Not translated: `apiv2.py` and `api.py` (API texts, English until D8),
error texts raised only by the API (`INVALID_BUNDLE_TEXT` & co.), `REDUCED_ACCOUNT_WARNING_MESSAGE` (unused),
explorer names. `charts.py` labels ("Balance", "Staked", ...) are keys the scripts match on (`RATIO_KEYS`,
`BAND_LABELS`, historic's `label === "NFT"`) and the API returns them, so they wait for a display-side
translation in the scripts (asked of the user). Layout names follow each language's features page: English
"Dynamic"/"Dynamic compact" in most, translated in hr, ja, ko and tr.

## website/fetch-font-subsets.py, build-typefaces.py, static/fonts - every typeface in latin-ext and cyrillic (2026-12-05)

User (screenshot of the Croatian features page): š, č and ć showed in another face than the rest of the word.
Every shipped woff2 came from gwfh with `subsets=latin` only (`fetch-regular.sh`), so any letter outside
U+0000-00FF fell back per glyph to the next font in the stack. That hit hr, pl, tr and id on every theme,
and uk (Cyrillic) entirely.

`fetch-font-subsets.py` asks Google Fonts' css2 API (Chrome user agent, else no woff2) for each family in
`typefaces.json` at the weights already on disk, keeps `latin`, `latin-ext` and `cyrillic`, saves one file per
family, subset and distinct url, and records each file's `unicode-range` in `static/fonts/unicode-ranges.json`.
A browser downloads a subset only when the page has a character in its range, so an English reader still
fetches only the latin file. Variable families answer the same url for several weights; the file is then
named `-regular_700` and `build-typefaces.py` writes `font-weight: 400 700`. The gwfh files of each family are
deleted once the family is fetched. Result: 225 files, 5.7 MB on disk (was 146, 2.8 MB); `style.tw.css`
(which inlines `typefaces.css`) 409 KB to 455 KB, identical outside the `@font-face` rules; a rebuild of the
previous `input.css` reproduced the committed file exactly before the new one was built.

`build-typefaces.py` reads its theme pairings from `/home/ipaleka/claude/theme-fonts/*.css`, which no longer
exist; it fell back to nothing, so a rerun would have dropped every theme pairing. It now falls back to the
committed `typefaces.json`.

Left as they are (glyph check with fontTools over every downloaded file):
- No cyrillic in Google Fonts for 44 families (Lato, Poppins, DM Sans, Space Grotesk, ...): Ukrainian text in a
  theme using one falls back to the system face as a whole, which reads consistently.
- No latin-ext at all: Creepster (halloween display), Orbitron (synthwave display).
- Files that claim latin-ext but lack letters: Lato (garden body) lacks č đ ğ ş İ; Architects Daughter
  (wireframe display) lacks đ; Zen Kaku Gothic New and Zen Old Mincho (kanagawa) lack all the Central European
  letters; Jost (luxury body, nord display) and the Zen pair lack Ukrainian ґ є і ї. Those letters still fall
  back per glyph on those themes; the brand pair (Oswald, Nunito) and the other themes are complete.
- CJK (zh-hans, ja, ko): no web font. Google slices CJK families into about a hundred files per weight; the
  stack's `ui-sans-serif, system-ui` gives every reader's own CJK face, as before.

## website/static/js/address.js, static/js/dynamic.js - chart category labels translated at display (2026-12-05)

User chose the display-side route for the `utils/constants/charts.py` labels. The payloads keep the English
keys ("Balance", "Staked", "Liquidity", "DeFi", "Stable & wrapped", "others"), because `RATIO_KEYS`,
`BAND_LABELS`, the dynamic legend's `data-key`/crossed map and the API all match on them. `chartLabelText`
(classic: the HTML legend and the distribution tooltip footer) and `shownLabel` (dynamic: slice title, legend
name, the Include/Exclude aria-label) map them to `gettext` strings at the moment they are shown; any other label
(an asset unit) passes through. The table is written twice, once per script, because each page loads only one of
them and each Jest suite loads its script alone. The four category names reuse each language's template
translations; "Others" is new.

## website/static/js/optins.js, static/js/dynamic.js, templates/snippets/optins.html - English left on the address page (2026-12-05)

From the second Croatian review (`corrections/croatian-corrections2.md` in the workspace). The "Applications"
rows showed the engine's `why` in English (`core/optins.py` `WHY_*`, six fixed sentences): `optins.js` now maps
them to `gettext` strings where they are shown, the same display-side route as the chart labels above, so the
engine, its API and the deploy order are untouched; an unknown sentence passes through as sent. A new engine
`WHY_*` needs a row in the `WHY` table. The row's "can be left" badge was not marked; now it is. The dynamic
design's NFT lines ("Last purchase on …") appended a literal `" ago"` to `timeEntry`; now `gettext("%s ago")`
(the classic design's "%s ago on " carries the market name and does not fit there).

## website/api/translation.py, languages/services.py, languages/middleware.py, api/views.py - `/api/?lang=` (D8, 2026-12-05)

The API stays English unless the caller passes `?lang=<code>` with a code from `LANGUAGES` (case and `_` are
forgiven: `pt_BR` reads as `pt-br`); any other value means English. Accept-Language, the language cookie and
the saved profile language are still ignored on `/api/`, so an existing client never changes language by
accident. `api_language` decides in `UserLanguageMiddleware`, so DRF's own `detail` messages (401, 403,
throttling) come out in DRF's catalogue for that language. `/api/v2/schema/` (schema, Swagger, Redoc) ignores
`lang`: the docs stay English and only document the parameter (`LANG_PARAMETER`, listed first in each account
parameter list because the `*_ASSET_PARAMETERS` lists slice off the last entry).

`translated_engine_text` runs on the account endpoints only, after the filters (`program=` and `type=` match the
English) and before the ETag (a language gets its own ETag). It copies the payload (it may be a shared cache) and
translates the same fields the templates do, with the same filters from `languages/templatetags/engine_text.py`:
a position's `program.type`/`name`, the entities' programs, `linked[].text`/`info`, the asset's `links[].title`.
The `*_phrase` objects, codes, numbers and every other field stay as the engine sent them. The entities branch
translates before extraction, because `_extract_account_programs` drops `name_phrase`.

Our own API error texts (`utils/constants/apiv2.py`, `api.py`, the prices/staking/stream validation messages)
are not in the catalogue and stay English: marking them means new msgids in all 14 languages.

## website/api/*.py, utils/constants/apiv2.py, api.py, core.py - our API error texts translated (2026-12-05)

Correction to the entry above: the user asked for our own API error texts too, the same day. The module constants
(`INVALID_*_TEXT`, `*_UNAVAILABLE_TEXT`, `BUNDLE_NAME_NOT_AVAILABLE`, `INVALID_BUNDLE_TEXT`) are `gettext_lazy`;
the texts built at the raise site (prices, value, staking, supply, fiat, the tier limit, server keys) use
`gettext` with named placeholders. Parameter names and values (`fill`, `amount`, `algo`, `true`) stay as they
are inside the sentence. Counts are written as "<noun phrase>: %(n)s" in every language so no placeholder needs
a plural noun. `fiat_choices_text` (`api/main.py`) and `bundle_limit_text` (`api/tiers.py`) are shared with the
stream.

The WebSocket stream takes `?lang=` on the handshake URL: `WebsocketApplication` wraps the consumer in
`translation.override(stream_language(scope))`, and the consumer's tasks and `sync_to_async` threads inherit
it (Django's active language is an asgiref Local). Its error frames and its documents (`document_from` runs
`translated_engine_text`) follow it.

Left English: the Vestige-compatible endpoint (`api/vestige.py`), whose error shapes copy Vestige's for drop-in
clients, and engine `detail` texts passed through by prices and value.

## website/languages/services.py, walletauth/*_views.py, walletauth/management.py - wallet errors in the reader's language (2026-12-05)

User asked for the wallet errors translated too. `/api/v2/wallet/` is the site's own sign-in, link and
manage back end, and the wallet package (`wallet/src/walletComponent.ts`, `evmWalletComponent.ts`,
`walletResume.ts`, `manageBridge.ts`) shows the server's `error` text to the reader as it is. So
`READER_LANGUAGE_PREFIXES` exempts it from `ENGLISH_ONLY_PREFIXES`: it follows the profile language, the cookie
and Accept-Language, exactly like a page, and needs no script change or bundle rebuild (`?lang=` does not
apply there). Every `"error"` literal goes through `gettext`; "nonce" is translated as "signing request". The
two `management.py` refusals were English on the translated connected-addresses page; now `gettext` too. The
`linking.py` exception texts never reach a reader (the views send their own) and stay English. No script
compares these strings (checked 2026-12-05); a new check of that kind would break in other languages.

## website/languages/django_msgids.py, core/forms.py - Django's password texts, profile labels (2026-12-06)

The Croatian review (`corrections/croatian-corrections3.md` in the workspace) found the password change page
half English. Django 5.2's own catalogues carry the curly-apostrophe msgids ("Your password can’t …") only in
some languages: hr misses six validator texts, zh-hans, nl and it miss "This password is too short …". Our
`LOCALE_PATHS` catalogue is searched before Django's, so `django_msgids.py` marks the eight validator texts
(copied verbatim; a test checks each is still a string in `password_validation.py`) and every language now
carries its own text, in the site's familiar register (Django's are formal in most languages). A Django
upgrade that changes a validator text fails that test; copy the new text and translate it.

`UpdateUserForm` labels were plain strings and the profile address label came from the model field name;
both now go through `gettext_lazy` (the address label through `inlineformset_factory(labels=...)`, so no
migration).

Same review: the methodology "Your own figures" link was `class="link"` (daisyUI, always underlined), unlike
the `link link-hover` of the tokenomics page; it is `link link-hover` now. Other `class="link"` links remain
in desk_display, features, terms, home, profile_api, profile_appearance, profile_settings, the theme picker,
assetfeedback and daovoting (counted 2026-12-06, 24 in all), not changed without the user.

## website/templates/account/messages/*.txt, templates/snippets/evm_signing.html - left English in every language (2026-12-06)

The ten allauth message overrides (signed in/out, password changed/set, email confirmed/removed...) came from
the initial commit with allauth's `{% blocktrans %}` stripped, so they stayed English in every language. They
are allauth's own files again (same text, same msgids as allauth's catalogue), and our catalogue carries them
in the site's register. The EVM block of `evm_signing.html` (sign-in, authorize and link pages) was missed in
step 2; marked now. Found by rendering every allauth page in en and hr with the test client and listing text
that came out the same; what remained were brand names, tier names (product names, English on purpose) and
"API token" (correct Croatian). `account/email/template/*` are unused design sources (nothing includes them).

## website/static/css/input.css - links in running text underlined (2026-12-06)

User: links should stand out from the text without hovering. Tailwind's preflight gives every `a` the text
colour and no underline; daisyUI's `link-hover` (118 uses) underlines only on hover, which a phone never has,
and a bare `<a>` (the about page's Medium, GitHub and roadmap links) never. So inside running text the links
looked like the words around them (WCAG 1.4.1 asks for a cue other than hover). One unlayered rule,
`article :is(p, li, blockquote, dd) a:not(.btn)`, underlines them on every prose page (about, tokenomics,
terms, methodology, features, faq, disclaimer, desk display, subscriptions, account deletion, DAO voting,
appauth). Chosen over editing classes because most of these links sit inside `blocktranslate`, where the
class is part of the msgid in 14 catalogues. Left as they were: menus, footer, cards, tables (`td`) and
buttons, where the context already says "link". `style.tw.css` rebuilt with the pinned toolchain (user
approved); the only difference from the previous build is this rule. The privacy policy page is unstyled
HTML, so the browser underlines its links already.

## utils/helpers.py `month_name`, templates/address*.html, templates/profile_api.html — fluency source fixes (2026-12-06)

- `load_transparency_reports` used `calendar.month_name`, always English, so the tokenomics report tooltip read
  "…za December 2026." in every language (decision X1). It now gives a lazy `month_name` from Django's
  translated `MONTHS`, lower-cased for languages that write months in lower case mid-sentence
  (`LOWER_CASE_MONTHS`; Django's hr and uk names are capitalised).
- E2: the historic button title "…for address(es)" became "…for the addresses on this page"; the P&L button's
  three titles were plain English in every language (a step 2 miss) and are now marked.
- E1: the singular "You hold the %(limit)s key your subscription allows." read "the 1 key" and was copied as
  "den 1 Schlüssel", "la 1 clave"; now "You hold %(limit)s key, the most your subscription allows."
All in 14 languages (asastats_work/translations/drafts/fluency/LANG-e.json, applied with fluency_apply.py).

## website/locale/*/LC_MESSAGES — fluency batch (2026-12-06)

The reviewed fluency proposals applied in all 14 languages (frontend and widgets catalogues), from
asastats_work/translations/DECISIONS-FLUENCY.md with the corrections in REVIEW-FLUENCY-PROPOSALS.md: the real
errors of its section 6, C1 (fr wallet "portefeuille", portfolio "portfolio"), C2 (es neutral Latin American),
C4 ("Administration" kept as the pool's name), C5 (Dynamic layout names translated), C6 (localised
`yourname.algo` slug), B3b (nl "de token"), B6 (only where the context is the same), B7/B8 (pl), D2–D16.
Records: drafts/fluency/LANG.json, LANG-c.json, LANG-b6.json there. Left as they were: the pangram samples (the
theme swatch truncates the line, so a full pangram would be cut), the "Sweep dust" button labels, and pl
taxfinished forms 2–4 (the plural verb after "2 z podanych adresów" is correct Polish). pt_BR "…há %s na "
became "em": a venue name follows, and "na" fixed it as feminine.

## core/models.py:Profile.language — also the language of alert pushes (2026-12-06)

The widgets' alerts webhook (`widgets/inhouse/alerts/views.py:push_language`) builds each push notification in
the rule owner's `Profile.language`, falling back to `LANGUAGE_CODE` when it is "" or not offered. Removing or
renaming the field breaks the widgets; see the widgets logbook entry of the same date.

## website/locale/*/LC_MESSAGES — fluency batch 25 remainder and single errors (2026-12-06)

User approved parts A, B, F and the Croatian lines of C in asastats_work/translations/REMAINING-FLUENCY.md.
- A: what batch 25 (eeb19bb1, reverted in 52a48977) still had open, re-applied as substring edits taken from
  that commit's diff, so later batches' wording in the same entries stays: fr/es "on-chain", uk "у блокчейні",
  de "Transfer", nl "transfer" and "rechten-", ja/ko 権限/권한, language quotes in prose, U+00A0 in thousands
  (fr, uk, pl), S1–S7. Two entries left out because later batches had reworded them (de transfer sentence
  already "Übertragung", es bug bounties).
- B: 61 single errors from FLUENCY-FINDINGS.md (zh, uk, pl, it, pt_BR, nl, ja, ko, id, tr), each checked against
  the catalogue; "最高购买" and the uk stream.py sentence were already gone. pl also got the devices-only sibling
  of the alerts sentence. The "%(counter)s largest holding" singular forms (pl, it, pt_BR, nl) drop the number
  ("the largest holding"); msgfmt --check accepts it.
- C: only G2 (hr "izuzima jedinice") was left; the other three hr lines were in the catalogue already.
- F5: `languages/tests/test_time_units.py` (from eeb19bb1, extended) pins the uk accusative for 1/21 and the
  forms for 2/5 of seconds, minutes and hours.
Records: drafts/fluency/LANG-a.json, LANG-b2.json, hr-g2.json in the workspace.

## templates/about.html, templates/address_dynamic.html, website/locale — DAO sentence, CSV note, hr terms (2026-12-07)

- about.html: "The ASA Stats DAO is live, with core infrastructure and treasury now operating under a
  limited-governor model." was false (user). The DAO is established but has not taken custody of the project;
  the voting smart contract and other prerequisites are under test. New sentence says so, drafted in all 14
  languages (none reviewed). The FAQ answer "Is the DAO live?" (faq.html:47) still says the DAO manages treasury
  access and permissions; left for the user.
- address_dynamic.html: the processing note said "tax report"; the export is the CSV report (the
  taxprocessing/taxfinished snippets already say so). Translations taken from "Your CSV report is being
  processed&hellip;" with a full stop.
- hr (user's review of review-sheets/hr.md): "Stable & wrapped" = "Stabilni i omotani" (both domains);
  features "Stabilne i omotane kriptovalute"; "…razina ASA Stats pretplate"; "Ove značajke rade već danas."
- The two subscriptions.html intro paragraphs are deliberate: the second (no "paid in ASASTATS tokens") shows
  when PURCHASE_HIDDEN. All 14 languages checked: each second paragraph is the first minus that clause.
- makemessages rewrapped many msgstrs written on one line by fluency_apply.py; a babel comparison against HEAD
  showed no content change besides these entries.
Records: asastats_work/translations/drafts/fluency/LANG-2026-12-07.json.

## templates/faq.html, templates/about.html — remaining DAO claims corrected (2026-12-07, later)

Follows the entry above (user: "fix the FAQ and the about bullets too"). FAQ "Is the DAO live?" now says the
DAO is established but has not taken custody; about.html "no central owner" bullet now says the DAO will take
custody once on-chain voting is ready; "DAO privileges" became governors' privileges on the site (API access,
as faq.html says); proposal voting "in development" became "being tested on testnet". 14 languages drafted,
none reviewed. Not touched: about.html "Delivered its Phase 1 roadmap, with DAO infrastructure online".
Records: asastats_work/translations/drafts/fluency/LANG-2026-12-07b.json.

### `deploy/roles/projectsetup/tasks/project_scripts.yml` - translation reports mail (2026-12-07)

User's request: mail open wrong-translation reports (`languages.TranslationReport`, /language/report/) the way asset feedback
is mailed. Twice daily at 08:14 and 20:14, two minutes after the feedback mail. Cron mails stdout to the webapp user;
`translation_reports` always prints its header, so `translationreportsmailcron.sh` prints only when a row follows it. Every open
report repeats in each mail until `translation_reports --close ID`. The output has no reporter column, so no account or
contact reaches the mailbox. `backend/scripts/gunicorn_check.sh` lists the same reports on demand.

### `website/core/views.py` - `BundleNameUpdate.form_invalid` (2026-12-07)

Production 500 on 2026-12-06 22:27, `POST /profile/Basic/`: `NoReverseMatch` for `bundlename_delete` with the argument
`<58-character address>Basic`. A reader editing the bundle "Basic" submitted a name the form rejects. `ModelForm._post_clean`
copies the cleaned values onto the instance before the view sees that the form is invalid, so `form_invalid` rendered
`bundlename_edit.html` with the rejected name on `bundlename`, and the template's `{% url 'bundlename_delete' bundlename.name %}`
cannot reverse a name over 50 characters or outside `BUNDLENAME_REGEX`. The title and breadcrumbs showed the rejected name too.
`form_invalid` now reloads the object from the database first; the form keeps the submitted values and its errors. Test:
`test_core_views_bundlenameupdate_invalid_name_renders_stored_bundle` (fails with the production error without the fix).

### `website/core/dao_providers/votingdapp.py` - last good value and a refresh lock in `_cached` (2026-12-07)

Production 500s on `/dao/session/1/`: 10 requests on 2026-12-02 10:53:34-37 and 6 on 2026-12-05 23:33:17-18, each ending
in `AlgodHTTPError: HTTP Error 429: Too Many Requests` from `_box_value` (the `JSONDecodeError` above it in the traceback is
algosdk failing to parse the 429 body). The seats key (`DAO_SEATS_CACHE_SECONDS`, 600 s) reads every Permission dApp box,
139 on testnet 750094865 that day, 16 at a time; when it expired, every request in that second (visitors plus the page's
`?live=1` polling) found it empty and started its own 139 reads, and the node rate-limited them.

Now `_cached` keeps a copy of each good value without expiry (`<key>:last`). On a miss one request takes
`<key>:lock` (`cache.add`, 60 s) and reads; the others get the last value instead of reading too. A read that fails with
an algod or network error (`READ_ERRORS`) returns the last value; only with no last value yet is the error raised, so the
first read after a cache flush can still fail as before. Other exceptions are not caught. `READ_WORKERS` 16 -> 8. The last
copy is written before the expiring key: two tests read the expiring key's timeout from the final `cache.set` call. Applies
to every `_cached` key (round, session count, sessions, ballots, seats), so in the worst case a page shows values from the
last successful read during a node outage rather than an error. Tests: `TestDaovotingVotingDappProviderLastValue`.

### `website/templates/snippets/asas/meta.html`, `snippets/dynamic/asset.html`, `features.html` - "Missing a staking pool?" (2026-12-07)

The staking report button said "Missing a pool?". Asset feedback report 3 (2026-12-06, BLESS 2158527144) came from the
largest holder of the Tinyman v2 BLESS/ALGO LP token (2899766040, pool created 2025-04-03), who sent the pool's link as a
missing staking pool. Neither asset was in the not-evaluated log in the 7 days before (server check, workspace
`asastats_work/feedback/CHECK-BLESS-2026-12-07.txt`), so the position was valued; the label read as "is your liquidity
pool missing?". Renamed to "Missing a staking pool?" with the features.html sentence that names it, in all 14 languages,
reusing each catalogue's staking term (de Staking-Pool, hr bazen za staking, ja ステーキング, ko 스테이킹, uk стейкінг,
zh 质押, the others "staking"). The msgstrs were edited in place, so the next makemessages rewraps them. Unreviewed.
Report 3 resolved as `rejected` (there is no wontfix status).

## deploy/roles/setuphost/files/needrestart-asastats.conf - needrestart skips Redis, PostgreSQL, pgbouncer and cron jobs (2026-12-08)

needrestart restarted Redis, PostgreSQL and every Python service on liveserver at 06:24 CET on 2026-12-08, after
unattended-upgrades installed libexpat and libzstd (postgresql-16 16.16 came in the same run). The engine master
`redis_6381` was down 06:25:56–06:26:24 (the shutdown save), then loading until ~06:27. The liquidity service died
on the refused connection and came back after its `RestartSec`, recomputing from scratch. The 06:26 "Pact AMM update
apps" cron run failed with a Redis timeout. Three export-status calls returned 500 (`BusyLoadingError`), and
PostgreSQL was restarted three times. On 2026-11-26 at 06:29 needrestart had restarted a running cron job (a
`run-r…` unit), which then ran twice. Story: `benchmark/MORNING-2026-12-08.md` in the workspace.

`/etc/needrestart/conf.d/asastats.conf` sets `override_rc` to 0 for `^redis`, `^postgresql`, `^pgbouncer` and
`^run-r`. In automatic mode needrestart then lists them and doesn't restart them. Our Python services keep
restarting automatically: on 12-08 they were back within 5 s, and that keeps security fixes live without anyone
acting. The skipped ones wait for a restart by hand (`sudo needrestart -r l` lists them; steps in the backend's
`docs/provisioning.rst`, "Automatic upgrades and service restarts").

Rejected: `$nrconf{restart} = 'l'` for everything, which would leave gunicorn and the engine on old libraries until
someone restarts them; and holding more packages back, which stops their security updates themselves.
`redis-server` was already held (`redisreplica` role).

The file is copied with `validate: perl -c %s`, because needrestart `eval`s every `conf.d/*.conf` and dies on a
syntax error. The task is skipped when `/etc/needrestart/conf.d` is missing (needrestart not installed, Molecule
containers). Checked locally the way needrestart reads it: the six Redis/PostgreSQL/pgbouncer/cron units resolve to
"list only", collector, gunicorn, huey and cron.service to "restart".

## website/daovoting/summary.py — phase labels translatable (2026-12-09)

The `PHASES` badge labels were plain strings, so every language showed them in English (a Croatian reader noticed
"Voting ended, weights under review" on /dao/). They are now `pgettext_lazy` with context "DAO session phase", so the
bare "Passed"/"Failed" cannot collide with another msgid. Only hr has translations so far (entries appended by hand,
no makemessages run); the other languages fall back to English until the next makemessages and a draft. The keys,
not the labels, are what the functional tests assert (`data-phase`).
Correction the same day: the other 14 languages got their six phase labels too (appended by hand like hr, unreviewed,
each catalogue's own weight/seal terms).

## `website/core/dao_providers/votingdapp.py`: sessions of earlier apps (2026-12-10)

Session 2 gets a new Voting dApp, whose numbers go on from session 1. The provider reads
an old session from its own app, by `EARLIER_SESSIONS` in `votingdapp/dapp/configuration.py`,
so `/dao/session/1/` stays as it is. Needs that submodule's `session-2` branch: without the
constant the import fails. Branch `session-2`, not for `main` before session 1 is closed.
Correction 2026-12-24: session 1 closed on 2026-12-23, so this is on `main`. It must be deployed together with the submodule's new commit.
Also 2026-12-24: `session()` returns as `seal_round` the first round the contract allows the seal in, `written_round +
min_review` after late amounts, as the engine's `dao/session.py` does. The page promised the box's earlier round.

## website/api/ — malformed requests answered 500, and a wrong 304 (2026-12-10)

Found by a trial run of Schemathesis (property tests from our OpenAPI schema) and probes beside it. Regression tests:
`api/tests/test_malformed_requests.py`.

- `helpers.py`: the `extract_*` filters and `convert_nftcollections_values_to_usd` return lists. They returned
  generators, which crashed on `?provider=x&limit=1` (no slicing) and on a missing collection with `?usd=true`.
- `views.py` `_etag_default`: the same generators reached `_etag_for`, whose `default=str` hashed
  `<generator object at 0x…>`. The tag changed for an unchanged body, and a reused memory address answered 304 for a
  changed one (7 of 300 in the trial). Only Decimals and lazy strings are turned into text now; any other type means no ETag.
- `helpers.py` `validate_limit`: `limit` that is not a non-negative whole number is 400. Negative values used to slice
  from the end, or crash. `value.py` `amount` has the same check: `"²".isdigit()` is True and `int("²")` raises.
- `parsers.py`, `renderers.py`: djangorestframework-yaml catches only `ParserError`, and its dumper knows neither DRF's
  `ErrorDetail` nor lazy strings, so a malformed YAML body and every error in `?format=yaml` were 500, also without a key.
- `urls.py`: `^` on the three account patterns. Django searches, not matches, a regex route that is an `include`, so
  `/api/v2/junk/<address>/` answered, and `x.y.name.algo` answered for `y.name.algo`. These are 404 now. The published
  schema did not change.

Schemathesis is not in the suite yet. The plan is one in-process module with the engine, Redis and network stubbed,
checking for 500s only: the schema documents only 200 responses and has maximum lengths the data exceeds, so the other checks would fail.

## website/api/tests/test_schema_properties.py — Schemathesis (2026-12-10)

Schemathesis generates valid and invalid requests for each of the 34 operations of the published schema, and the test
fails on any 5xx. It runs in process in about 30 seconds (15 with `-n 4`), as part of the ordinary suite; without
Schemathesis installed the module is skipped. Reintroducing six of the bugs in the entry above, one at a time, failed it
each time.

- Deterministic: `derandomize=True` and an exact version in the requirements. Raising either can surface a new failure,
  which is a real request that crashes: the failure prints the curl command.
- Only `not_a_server_error`. To add `status_code_conformance`, declare the 400/401/404 responses in `extend_schema`
  first; to add `response_schema_conformance`, correct the serializers' `max_length` and `required`.
- Everything is signed in and stubbed, and a Python socket connection raises. It does not cover throttles,
  authentication, the engine, or wrong but well-formed answers (the 304 bug needed its own test).
- `kept_connection`: Django closes the database connection after each WSGI request, which ended the test's transaction
  and made `token/` answer 500. Run it on PostgreSQL: SQLite refuses long `LIKE` patterns, also a 500 on `token/`.

## website/static/js/display.js — a choice made before the account answered was lost (2026-12-10)

Found by `test_address_display_choices` (dynamic design), failing now and then at the "Hide under" step. With account
sync, the page GETs the saved choices on load, and the answer replaced the browser's. A choice made while the request
was under way was undone on the page and never saved, because `push` waits for the CSRF token that the same answer
brings. Readers on a slow connection could hit it too.

`withEarlyChoices` now puts whatever changed since the page loaded on top of the account's answer, and saves the result.
Hidden assets are merged one by one, so an early click doesn't replace the account's list with this browser's old one.

## website/api/schema.py, serializers.py — the published schema matches the answers (2026-12-10)

`test_schema_properties.py` now also checks `status_code_conformance` and `response_schema_conformance`, so an answer
the schema doesn't declare fails the suite. First measured: 297 distinct mismatches over 35 operations.

- Statuses: every endpoint declares its refusals through `responses()`. 404 is on the account endpoints because an
  unknown `?format=` is a 404. 400 is a list of texts or an object, as DRF sends both. 403, 429 and 503 are declared
  from reading the code: the stubbed test doesn't reach them.
- `max_length` is gone except for addresses and bundle hashes. The serializers only describe the engine's payload and
  validate nothing, so the numbers limited nobody and were wrong for names, descriptions, creators and images.
- `required=False` is what the API drops when it is null, when a filter is used (`provider`, `limit`...) or when a
  program has none. `allow_null=True` is what it sends as null. `AsaSerializer.name/unit/url` and `AsaItem.price` are
  nullable as a precaution, not seen null.
- `NftUrl.url` is plain text: ARC-19 templates (`template-ipfs://{ipfscid:...}`) are not URIs.
- `ONE_ASA` and its siblings: an item the account doesn't hold is 200 with `{}`, or with a converted zero value when
  `usd` or `fiat` is given. Kept, since a caller may read that value, and documented as a second shape.
- Not checked: `content_type_conformance`. A URL that matches no route gets Django's HTML 404.
- `SAMPLE` is a capture of June 2026 plus the fields the engine's serializers added since (`_as_sent_now`). A new
  engine field breaks nothing here: undeclared extra fields pass.

The schema found a real bug: `nftcollections/<name>/` of a bundle or an .algo name ignored the name, as those two views
extended `BaseAddressView` instead of the collections view of their kind. A bundle got its whole account, unvalidated;
an .algo name was never resolved, so its account was not what was asked for. The unit tests passed `collection=`,
which the URL never does.

## website/api/views.py — account endpoints answer 503 when the engine fails (2026-12-10)

`BackendError` was not caught there, so an engine that was down, failing or refusing made every account endpoint a 500.
Now it is 503 with a logged error, as on the price and asset endpoints. The engine's own 400 and 404 are passed on when
they carry a text; any other refusal (a bad deployment key, say) is ours, not the caller's, so it is 503 too.

## website/config/tests/test_malformed_requests.py — no route crashes on a malformed request (2026-12-10)

Walks every URL pattern, widgets included, makes up to two paths per pattern with Hypothesis (the same ones each run)
and sends each a malformed GET and a dozen malformed POSTs, signed in at the highest tier. The engine, the node, Redis
and every other service are stubbed as down. Any 5xx except 502 and 503 fails. About 200 routes, under 15 seconds.

- `ENGINE_PAGES` may answer 500 for `BackendError`: the page is the engine's answer, so it gets the site's error page.
- The user's address is linked, not authorized: an authorized profile page answers 500 by design with the node down.
- allauth's provider pages are left out; they ask the provider first.
- Schemathesis stays the test of the published API; this one is for everything else.

What it found, all 500 before:

- Wallet endpoints (`walletauth/payload.py`): a body that isn't an object, a field that isn't text, a NUL character.
- `.algo` pages and bundle forms with the node down (`NameServiceUnavailable`): the pages now go to the index with a
  message, forms show the error.
- **Signing in** with an authorized address while the node is unreachable. `votes_and_permission` caught only
  `AlgodHTTPError`; it now takes all `ALGOD_EXCEPTIONS` and leaves the stored permission alone.
- `/profile/authorize/check/` with the indexer down; now the usual "not found" message.
- `/profile/` and `/profile/add-bundle` with fields missing or an address over 58 characters; a NUL in a server key's
  name.
- `/language/` with a `next` that isn't a path: `redirect()` read it as a view name. Same in the translation report.
- `/swap-entry/`, `/swap/`, `/nft-collection/`, `/nft-search/` with non-ASCII letters (`\w` matches them); unescaped
  dots in the file patterns. `is_system_reserved_url_path` reads the patterns as text, so it drops the backslashes.
- Widgets: see their logbook.

## website/api/tests/test_account_agreement.py — account answers agree (2026-12-10)

The same account by address, bundle and .algo name must give the same answer, each sub-route the same part of it, and
each filter a part of the unfiltered one. Only the engine, Redis and the name lookup are stubbed. It found:

- An unregistered .algo name, or an invalid 58-character address in a POST, was a 500: `check_algorand_address` raises
  Django's `ValidationError`, which DRF doesn't handle. Now 400, and 503 when the node is down. Schemathesis missed it
  because its stub resolved every name; half of them are unregistered now.
- `nfts/` and `nfts/<id>/` with `usd` or `fiat` converted `value` but left `price` in ALGO, while `nftcollections/`
  converted both. Both do now.

Known differences, left as they are: a filter (`provider`, `program`, `type`) drops `value`, so with `usd` it reads
"0.000000"; `limit=0` is everything on a sub-route and nothing on the account; linked values already in USD are
multiplied by the ALGO price; trimming the account drops ties at the boundary.

## website/api/helpers.py — values of filtered items and of linked data (2026-12-10)

Two of the four "known differences" in the entry above are fixed, by the user's decision.

- An item under `provider`, `program` or `type` now has `value`: the sum of the programs listed, in the currency asked
  for. It had none, and "0.000000" with `usd` or `fiat`. `amount` and `price` are still left out.
- A linked value whose `info` names its unit ("USD/LFTY0046" of Lofty and ANote, "ALGO" of Downbad offers) is no longer
  converted: it was multiplied by the ALGO price under an unchanged label. Every other linked value is in ALGO and is
  converted. A linked entry without a value no longer gets "0.000000".

Seen, left: an ASA's `price` stays in ALGO with `usd` or `fiat`, as its schema says.

## website/core/views.py export_download, api/client.py — a visitor could reach any engine address (2026-12-10)

**Security.** `/export/download/?report=a_b_<value>` put `<value>` unchecked into
`/api/v2/exports/<value>/download/`, sent with our deployment key, and returned the answer as a file. No sign-in was
needed. `report=a_b_../internal/accounts/X?z=` fetched `/api/v2/internal/accounts/X`, since requests resolves `..` and
`?` cuts off the rest. Confirmed against a local stub, never a real server. GET only.

Now the value must be 40 or 58 ASCII letters and digits, and `_request` refuses any path with dot segments, so the next
such caller fails closed. A download of a private bundle also passes `may_view_bundle`, as the export page does since
2026-10-03; this route had been missed.

## website/config/tests/test_route_access.py — who may open each route (2026-12-10)

Every route is tried signed out, signed in, and at each tier. `LOWEST` and `MIXED` state the lowest reader each admits;
anything not listed must be public, so a new gated route fails until it is listed. Also: API routes refuse a missing,
wrong, revoked or too-low-tier key; a stranger neither sees nor changes another account's alert rules, devices, keys,
bundle names, linked addresses or P&L; and a private bundle is shown only where `OPEN_WIDGETS` says.

`OPEN_WIDGETS` records, not endorses, the choice of 2026-10-03 to leave widgets to their tier bands: five of the seven
have no band, so any signed-in reader with a private bundle's hash sees its addresses there. Awaiting the user.

`test_malformed_requests.py` now has Redis resolve every bundle. Before, its made-up bundles were unknown and most widget
routes refused them at the door. `isdigit()` before `int()` let `²` through (a 500) in the watchlist, idle farms,
display choices and alerts; now `isdecimal()` with a length limit.

## website/integration_tests/test_api_schema_integration.py — real answers against the schema (2026-12-10)

Today's engine, by address, bundle and .algo name, validated against the published schema, plus: the engine sends no
field the schema lacks. The Schemathesis module stays on a captured payload, so it needs no engine.

## website/widgethost/enforcement.py — widgets keep private bundles private (2026-12-10)

Decided by the user's "proceed with how you think it's best": the rule of 2026-10-03 now covers the widgets, so
`OPEN_WIDGETS` above is gone. `WidgetAccessMixin` refuses a bundle over `MAX_BUNDLE_SIZE` to anybody `may_view_bundle`
refuses, with the bundle page's own message. It reads `self.addresses`, so a view must set that in its `test_func`;
the private-bundle test finds one that doesn't.

## website/functional_tests/test_javascript_errors.py: every page (2026-12-11)

The test visited 12 pages; it now visits every route that answers a whole page, signed out and as an owner at the
highest tier, with the engine down except for the account's own answer. `test_every_page_is_visited` fails for a new
page in neither list. A visit that ends on another address or with another status than 200 fails too: an error page
throws nothing. What a click loads later is not covered. Nothing was found.

## website/scripts/deploy_check.py — a check of the live site (2026-12-11)

Run after each deploy, from anywhere; it only reads, needs no key and takes about a minute, since nginx limits pages
per address. It asks for: main pages, whole (a page cut short has no closing tag: the openresty incident of
2026-12-01); keyless API answers against the published schema; refusals for signed-out readers; and the three holes
closed. The engine's was `DELETE historic/%2E%2E/`, which must never be sent to a live engine: instead a GET of
`historic/x/events/` is 404 with the fix and 401 without, because the address is refused before the key is asked for.
`http.client` because other clients tidy up dots in a path. First run 2026-12-11, after the deploy: 40 checks, all
passed.

## website/functional_tests/test_historic_widget.py, test_nft_groups.py, test_language_switch.py (2026-12-11)

The historic widget's charts, snapshot and reset; a reader's NFT groups; choosing a language. The live server is WSGI
and speaks no websocket, so the historic page gets a stand-in `WebSocket`; the snapshot's frames are made by the real
`HistoricConsumer._stream_assets`. Found two bugs in the widget, see the widgets' logbook of the same date. Clicks on
a chart wait until it stops moving, and a tab is pressed by script, since a shown snapshot scrolls the page.

## website/integration_tests/test_private_data_integration.py (2026-12-11)

The real engine refuses every historic, P&L and export route without a valid key, and the whole ASGI application
refuses strangers on both websockets; the engine's own reader is let in, so a refusal of everybody can't pass. That
matters: signing in an authorized reader looks their tier up on chain and resets it, so `reader` sets the tier after
signing in. The first draft didn't, and its refusals proved nothing. Anything that would change data goes without a
valid key.

`test_historic_integration.py`: `historic:process` without addresses is 400 since the engine's fix of 2026-12-11, so
the test of its 202 (kept on 2026-09-24) failed. It now asserts the 400, which still proves the grant; a 202 needs
addresses, which queue real work. `test_export_integration.py`: only the two classes that process a report are skipped
now. `test_zz_swap_probe.py` asserted nothing that `test_swap_integration.py` doesn't, and is gone.

## website/core/views.py ExportView, export_download - sign-in and tier checked (2026-12-11)

The tier only hid the CSV button (`export_access` in the address templates): anybody with the URL, signed out too, could
open `/export/<address>/` and start, cancel, delete or download its report. Found while weighing asastats/channel#1479.
Both views now send a signed-out reader to sign in and one whose tier does not cover the number of addresses to the
subscriptions page, before the engine is asked anything. The limits are the ones that show the button
(`EXPORT_TIERS_ADDRESSES_LIMIT`, in production free:5 to Cluster:10), so anyone who sees it still gets through. A
reader whose tier lapses can no longer download a report made before. A report of a bundle hash nobody knows is not
downloaded: its privacy can't be judged. Tests: `core/tests/test_export_access.py`.

## website/core/permission_providers/permissiondapp.py - CI's failures (2026-12-11)

- `_mainnet_algod_client` took the node only from the environment, so where `ALGOD_URL` is unset (GitHub's workflow) the
  client got None, and signing in an authorized reader, and /profile/, raised `TypeError: NoneType + str`. It now falls
  back to `settings.ALGOD_URL`, which has a default. The page visit test patches the subscriptions, not to need a node.
- requirements name `django-allauth>=65.18.0`, and 65.23.1, which CI installs, adds two reauthentication routes. They are
  in `LOWEST` of `config/tests/test_route_access.py`; the venv here still has 65.18.0.

## website/functional_tests/test_historic_widget.py - a Croatian reader with EUR (2026-12-11)

A snapshot in Croatian read "NaN EUR" and its dates were English: widgets `d9b5727`, see the widgets' logbook. The test
reads the page as a Croatian reader does; the rest of the file reads it in English, which hid both.

## website/static/js/watchlist.js - an old search's answer (2026-12-11)

A pause of 300 ms in typing starts a search, and nothing dropped the answers of earlier ones: two in flight both added
their matches (duplicates), one could answer last, and one arriving after the box was emptied or a match chosen opened
the list again. Searches are numbered now and only the last one's answer counts; choosing a match also cancels a
pending search. Found while looking for why `functional_tests/test_watchlist.py` failed once: a search that redraws the
list between the test's finding the match and its click is the likely cause, not a proven one. It could not be made to
fail, with slow typing (5 runs) or a loaded computer (8). The test now finds, reads and clicks inside one retry.

The count, "(1 of 25)", is translated: added by hand to the 15 `djangojs.po`, without makemessages.

## website/core/views_reports.py, core/models.py ExportReport - the CSV reports page (2026-12-11)

asastats/channel#1479: list, download and keep the versions of one's reports. `/profile/reports/`, a profile tab, for any
signed-in reader; it lists only their own. The engine's side (each run keeps its own archive): backend logbook, same day.

- **Why the website holds the list.** The engine knows the website by one key, and its export record is shared by
  everybody who opens the same address. Who started a report is known only here.
- `core.helpers.start_export` adds the row, from the `run` in the engine's answer. An engine without runs answers none
  and nothing is listed, so the deploy order is **engine first**, but the other order breaks nothing.
- Only reports started after the deploy are listed. A finished report somebody else started, found on the export page,
  isn't: it never belonged to this reader.
- The page asks the engine only about runs still processing, and stops at the first failure: one timeout, not one per run.
- 20 reports are kept per reader (`TAX_REPORTS_KEPT`); starting another deletes the oldest. Deleting a row, or the
  account, deletes the engine's archive (`post_delete` in `core/signals.py`); if the engine is away the file stays there.
- Download: the page's POST checks the agreement and redirects to `export/download/?report=...&run=...`, so the tier
  and private-bundle checks, and whatever the apps do with that URL, are the same as before. `run` must be the
  reader's own and of the account the report names, else 404.
- A processing report has no Delete: its archive would appear after the row is gone. Cancel is on the export page.
- `taxagreement.html` is the statement moved out of `taxfinished.html`, unchanged and still only in English.
- The issue's third item (free exports left): there is no such count. The page shows the most addresses the reader's
  tier allows in one report, with a link to the subscriptions, which app mode hides.
- The 14 new texts are added by hand to the 15 `django.po`, without makemessages; unreviewed.

Found on the way: `core/tests/test_checks.py` set `EXPORT_TIERS_ADDRESSES_LIMIT` on the real settings and never restored it,
so later tests in the same process saw no limits; it uses the fixture now. With `pytest -n`, some wallet tests also fail
now and then because an earlier test left another language active; not looked into, and a serial run passes.

## website/integration_tests/test_export_integration.py - the heavy classes run (2026-12-11)

`HEAVY_EXPORTS=1` runs the two classes that make a report; run for the first time on 2026-12-11, 12 passed. The user's own
Huey queue held 20 old tasks that any consumer would have run, so the engine and the consumer were started by hand with a
settings module that imports `engine.settings` and changes `HUEY["name"]`, the consumer with `--no-periodic`, and pytest
with `--noconftest` (the conftest starts its own engine). The test resets the address's report, so a copy of
`data/tax/zips/<xx>/<address>` was kept and put back. Never use Redis KEYS on that Redis: most of it is in swap, and one
scan blocked it for tens of minutes.

## website/core/views_reports.py, core/helpers.py - only new transactions (2026-12-11)

asastats/channel#1479. A ready report has an "Only new transactions" button when the engine says its run `continues`
(migration core 0023). It starts an export with the same options plus `since`, the earlier run. Reports made before
have LP token names that changed from export to export, so they get no button. Every export now also sends `reader`,
the profile's pk, by which the engine keeps the LP names (engine's side: backend logbook, same date).

The engine shows one newest report per address to whoever opens the export page. With names kept per reader that page
would hand one reader another's names, so `own_export_status` hides a `personal` report of another reader's and the
page shows the form. Its download names the reader's own run. The address page's "report available" is in a page
cached for all readers, so it still shows for another's report.

The Koinly note on the form asks for one full re-import; remove it some months after the deploy.

## website/templates/export.html - link to the CSV reports (2026-12-11)

The link to the reports page was on the processing and finished screens only, so a reader on the form found nothing
of it (user). It is now in the page's header, once for all three.

## website/core/exportreports.py, templates/snippets/taxreports.html - the reports on the export page (2026-12-11)

The CSV reports page in the profile confused (user). The list is now on the export page, below the form or the
processing screen, of that address or bundle only; the rest are linked as "Your other reports". The finished screen
(`taxfinished.html`), its Refresh and `ExportDownloadForm` are gone, as is `own_export_status`: a reader sees their own
list, so no one is handed another's report. `/profile/reports/` redirects to the profile. The entries above that
describe that page, `views_reports.py` or the header link hold for the engine's side only.

`earlier_report`: a finished report no list has, made before reports were listed. It is downloaded from the engine's
newest archive and can't be deleted; the next export replaces it.

The address page's button always says "CSV export": the page is cached for every reader, the report is one reader's.

Integration: `OnlyNewTransactionsTest` (heavy) drives the page through a full report, one of only the new and a full
one again. Written 2026-12-11, not yet run: the local engine must have `79f44e7`.

Correction (2026-12-11): the integration tests ran, heavy ones included: 14 passed on the local engine. The test address's
report has two rows and no LP token, so the fixed `NULL<n>` names were not exercised, only the flow and the cut.

## website/integration_tests, website/functional_tests, website/core/tests - skipped tests (2026-12-11)

What a full run skipped, and what became of it:

- `test_api_integration.py`, EUR: skipped always, saying the engine had published no rate. It had, to Redis database 0;
  since `8cc9fed0` (2026-10-09) the suite reads 15. `setUp` now reads the engine's rate from 0 (read only), 0.9 if none.
- `test_asastats_integration.py`: two tests for opposite states (a quote signer runs, or doesn't), so one always
  skipped. Now one test that accepts either and nothing else.
- `test_liverefresh_page.py`: the classic class skipped three inherited dynamic-only tests; it now sets them to None.
  `RENDERS_POSITIONS` was True everywhere, so its three skips were dead.
- `test_template_nesting.py`: two tests parametrized over `BRANCH_STRADDLING`, empty since 2026-10-24. Loops now.

Left, because they need something the machine may not have:

- `test_export_integration.py`, three tests: need Huey, `HEAVY_EXPORTS=1`.
- `test_api_integration.py` address 4: was skipped unconditionally, though its docstring said how to run it. Now
  `HEAVY_ADDRESS=1 ASASTATS_API_TIMEOUT=120`.
- `test_staking_integration.py`, four tests: the engine's staking index lives two hours and only Huey's hourly task
  builds it. By hand, from the engine's folder in its venv (writes one key to Redis, reads the node):

      python manage.py shell --settings=engine.settings -c "from core.tasks import update_staking_options as u; u.call_local()"

### `wallet/package.json`: `use-wallet-kibisis` and `use-wallet-lute` pinned exactly (2026-12-14)

They were `^5.0.0` while `@txnlab/use-wallet` and the Pera and Defly adapters
are exact. The lockfile held 5.0.0, so nothing broke until a package was
moved: any `npm update` or `npm audit fix` then resolved kibisis 5.4.3, whose
peer `@txnlab/use-wallet@^5.4.3` conflicts with the exact 5.0.0, and npm
stopped with ERESOLVE. Now the whole group is exact, as in rewards-suite, and
moves together. Installed versions did not change (lockfile: the two root
specs only). Monthly steps: `asastats_work/update-packages/ASASTATS-JS-UPGRADE.md`
in the workspace.

### `website/static/js/chart.min.js` (and the historic widget's copy): no source-map line (2026-12-14)

Chart.js 4.6.3 was copied from npm's `dist/chart.umd.js`, which ends with
`//# sourceMappingURL=chart.umd.js.map`. ManifestStaticFilesStorage rewrites
that reference and failed the deploy's collectstatic, because the `.map` is
not shipped. The earlier copy came from jsDelivr, which drops the line. Copies
of npm files go in without it now (`upgrade.sh vendored-get` in the workspace
strips it, `upgrade.sh staticcheck` runs collectstatic as production does).
`hammerjs.min.js` keeps its line: its `.map` is shipped beside it.

### `website/tailwind-toolchain.sh`: Tailwind 4.3.5, daisyUI 5.8.3 (2026-12-14)

Moved from 4.3.3 / 5.7.50 to match againer (its 1657397), at the user's
request; both projects keep the same pins. Checksums checked against
Tailwind's release `sha256sums.txt` and the daisyUI release files. Before the
move the old toolchain rebuilt the committed `style.tw.css` byte for byte.

The rebuilt `style.tw.css` is 397 KB instead of 455 KB. The difference is
daisyUI 5.8: it groups selectors and no longer emits the size and direction
modifiers nobody uses here (`card-*`/`menu-*` sizes, `dropdown-*` positions,
`steps-*`, `divider-*`, `image-full`; searched in templates, widget templates
and scripts). Base component rules (`checkbox`, `radio`, `input`, `select`,
`tab-content`) are still there in combined form.
`core/tests/test_stylesheet_build.py` passes, and so does collectstatic with
the manifest storage. Not yet looked at in a browser.

## website/static/icons/providers/liquihog.png, website/locale/*/django.po - LiquiHog asset link (2026-12-14)

The engine replaces the Vestige asset link with LiquiHog's from 2027-01-01 (backend logbook, `core/interpretation.py`
of the same date). Two things here follow from it:

- The icon is made from the 96x93 RGBA source the user gave (`asastats_work/liquihog/liquihog.png`), padded to a
  square and scaled to 64x64 like the other provider icons. The website reads it from the CDN
  (`provider_icon` -> `icons/providers/liquihog.png`), so it has to be uploaded there by hand; this copy is for the
  legacy app's `providers` path.
- "Go to LiquiHog {0} page" was regenerated into `languages/engine_msgids.py` and added by hand to the 15
  `django.po`, each made from that language's "Go to Haystack Screener {0} page" with the name swapped (Croatian
  declines it: "na LiquiHogu"). Unreviewed. No makemessages run, so the reference line numbers after it are one off
  until the next run.

## website/languages/engine_msgids.py - "{0}-ALGO Vestige page" gone (2026-12-14)

The engine dropped the Vestige asset link the same day (backend logbook, correction under `core/interpretation.py`),
so its title left `engine_msgids.py`. Its 15 `django.po` entries were left in place; the next makemessages marks them
obsolete. Recorded payloads in `utils/tests/` and `javascript_tests/address.html` still carry Vestige links, which
the templates render like any other provider.

## docs/howto.rst - "Restart Daphne workers" now describes asgir and sasgi (2026-12-15)

The section still told the reader to paste an `asgi-restart` shell function and an `asgi-status` alias into
`~/.bashrc`; the deploy has installed `/usr/local/bin/asgir` and `/etc/profile.d/asgi.sh` (`sasgi`) since 2026-10-19
(entry "rolling Daphne restart, asgir and sasgi"). The section now says what the installed commands do, that
`supervisorctl restart asgi:` alone stops all four workers, and points to the backend docs' "Aliases" page, where `apir`
and `sapi` (the API's graceful restart, backend logbook 2026-12-15) are listed next to them.

## website/languages/engine_msgids.py, website/locale/*/django.po - "Sprout stake" (2026-12-15)

The engine's new program name (backend logbook, "Sprout", same date). Added by hand to the 15 `django.po`, each made from
that language's "Haystack stake" with the name swapped. Unreviewed. No makemessages run, so reference line numbers after it
are one off until the next run.

## website/templates/features.html, website/utils/constants/apiv2.py - staking programs no longer named (2026-12-15)

The "Where to stake each asset" line and the staking endpoint's description listed every provider, so each new one meant
editing both and 15 translations. User: individual programs are not named there. The Features line now says "from Algorand
dApps"; the API description says a pool elsewhere may be missing, since the list is not complete. Translations changed by
hand, unreviewed.

## deploy/roles/nginx/tasks/setup_openresty.yml: logrotate reopens openresty's logs (2026-12-18)

`/etc/logrotate.d/nginx` (the distribution's, from nginx-common) ends with `invoke-rc.d nginx rotate`, which signals the
pid in `/run/nginx.pid`. The role comments that `pid` line out of `nginx.conf`, so openresty keeps its pid in
`/usr/local/openresty/nginx/logs/nginx.pid` and nginx.service is inactive: the signal went nowhere since the move to
openresty. nginx kept writing to the renamed `access.log.1` and `error.log.1`; the fresh files stayed empty, and
`notifempty` then skipped them, so `.1` grew until the next openresty reload or restart reopened the logs. Each `.N.gz`
covered reload to reload, not a day, so "14 daily files" (the privacy page's "about two weeks") was not true either.
Found 12-18 when the 500 check's download of `access.log` was empty (workspace `asastats_logs/benchmark/nginx-logs-2026-12-18.txt`:
71 MB in `.1` since 12-16 00:00, no line lost).

The task rewrites that one line to `systemctl kill --kill-whom=main --signal=USR1 openresty.service` (USR1 to the
master = reopen logs; no pid file involved). The file is a dpkg conffile; unattended-upgrades keeps the local version.
The handler sends the same signal once when the line changes, because otherwise the empty current files would never be
rotated and postrotate would never run. Molecule `verify.yml` asserts the line.

## deploy/molecule/shared/verify.yml - reload and rotation behaviour (2026-12-18)

The verify used to check what the config says; these tasks check what it does. From the test-gap analysis of
2026-12-18 (workspace `asastats_work/test-coverage/TEST-GAPS-2026-12-18.md`, M2 and M5).

- **gunicorn reload under load.** A Python loop requests `/about/` for 12 s while `systemctl reload` (HUP) runs. Every
  answer must be 200, the master PID must stay, and at least one worker PID must be new (proof that a reload happened).
  A restart instead of a reload, or a socket gap, shows as a changed master or a 502. The backend's 2026-12-14 500s were
  exactly such a gap, on the api.
- **asgir under load.** The same loop against the live poll (`/widgets/liverefresh/<address>`, served by Daphne) for
  40 s while `asgir` restarts the workers one by one. Every answer must equal what the poll answered before the
  restart; the poll's status itself is not asserted (it depends on the engine's data, absent in Molecule). A 502 means
  nginx found no worker.
- **nginx log rotation.** `logrotate -f` on the nginx rule, then a request marked `?rotated=verify`. It must be in
  `access.log` and not in `access.log.1`. The 2026-12-18 bug (openresty never reopened its logs) would have failed this.
- **asgi.log rotation.** `logrotate -f` on the Daphne rule, then one poll request (Daphne's access log goes to stdout,
  hence to asgi.log). The file must grow. No asgir here: a restart reopens the file and would hide the bug below.

`setuphost` now installs `logrotate` (minimal images lack it; every server has it).

## deploy/roles/websockets/templates/asgi-logrotate - copytruncate (2026-12-18)

The 2026-10-19 entry noted that the postrotate HUP went to `daphne-<env>:*`, a group that does not exist (the program
is `asgi`), hidden by `|| true`. Fixing the name would not have helped: supervisord, not Daphne, holds `asgi.log` open,
and it has no "reopen" command. So after each weekly rotation every line went to the renamed `asgi.log.1` until the
next Daphne restart (a deploy, or asgir), the same failure as openresty's logs on 2026-12-18. Not checked on
liveserver; `ls -l --time-style=full-iso /var/www/asastats.com/logs/asgi.log*` shows it (the newest write on `.1`).

Now `copytruncate`: logrotate copies the file and truncates it in place. supervisord opens it in append mode, so its
next write lands at the new end. A few lines written between the copy and the truncate can be lost, acceptable for an
access log. `stdout_logfile_maxbytes=0` in `daphne-supervisor.conf` turns off supervisord's own rotation (default
50 MB, 10 backups), which renamed the same file under logrotate's feet. That conf change makes the deploy's
`supervisorctl update asgi` restart all Daphne workers at once, once: a second or two of failed live polls.

## website/integration_tests/test_nft_collection_items_integration.py (2026-12-18)

`api.client.fetch_collection_items` was the one engine call no integration test made (test-gap analysis of 2026-12-18,
workspace `asastats_work/test-coverage/TEST-GAPS-2026-12-18.md`). It serves two things: opening a folded collection on
the address page (`/nft-collection/<value>/?name=`) and the My NFT groups widget (`/widgets/nftgroups/<value>/items`).
The tests take the collection names from the light payload of the address the address-page tests use, then: every name
comes back from the engine with items; an unknown name is a 404 (the engine view documents it); the collection page
gets the engine's collection in its context; a group holding a whole collection renders one
`data-nftgroups-collection` row per item and no "unavailable" note. They skip when the payload lists no collection.
Written without a run: the engine they start lives outside the workspace. First run is the user's.

## website/integration_tests/test_dao_provider_integration.py (2026-12-18)

The DAO pages' functional tests use `FakeProvider`, so nothing read the deployed Voting dApp (mainnet 3807180709) through
`core/dao_providers/votingdapp.py`. These read it, read-only, and check what the contract keeps true: session 1's box
decodes (start before end, a total per option, weighed <= voters); the ballot boxes number `voters_count`, the
weighed ones `weighed_count`, each option's total is the sum of its weighed ballots' weights, no weight above
`max_votes` * 1e6; the Permission dApp boxes decode to valid addresses with votes; `/dao/`, `/dao/governors/` and
`/dao/session/1/` render with `available`. A box layout out of step with the app breaks the sums first. Not asserted:
that every voter still holds a seat, since seats change after voting. Skips without a mainnet algod in the
permission dApp's environment. Session 2's app will be a new one (`SESSION-2-PLAN.md`): then `VOTING_APP_ID` and
`SESSION` here move with it. Written without a run, as the test above.

## deploy/roles/setuphost/files/needrestart-asastats.conf - gunicorn and Daphne list only (2026-12-18)

User decision, 2026-12-18. On 12-18 06:40 unattended-upgrades updated python3.12, perl, libpython and others, and
needrestart then stopped and started 14 units in one second, among them both gunicorns (gunicorn-production_api,
gunicorn-production_website) and supervisor, which runs every Daphne worker. A stop/start drops gunicorn's socket for
about a second (the 12-14 502s were the same thing, by hand), and restarting supervisor restarts all Daphne workers
at once. Now `^gunicorn` and `^supervisor` are list only, like Redis and PostgreSQL. Checked locally the way needrestart
reads the file: both gunicorns and supervisor.service list only; collector, huey, openresty, fail2ban and cron.service
still restart.

What this costs: a gunicorn reload (`apir`, HUP) forks new workers from the running master, so after an upgrade of
Python or a library it links, gunicorn keeps the old code until a real restart or a reboot. When the upgrade mail
names such packages, `sudo needrestart -r l` lists what still runs old code; then reboot later, or hard-restart at a
quiet hour (about 1 s of 502s). Daphne loses nothing: `asgir` restarts each worker process. Only supervisord itself
stays old until a reboot. Socket activation for gunicorn (offered 12-15, not built) would make a hard restart
lossless and this exclusion unnecessary. openresty still restarts on an OpenSSL upgrade; not changed (not asked).
Both repos carry the same file: the frontend's `setuphost` applies it on one host, the backend's when the engine
has its own.

Reverted the same day (user changed their mind, 2026-12-18): gunicorn and supervisor are restarted by needrestart
again, as before. The file and task name are back to their 2026-12-08 state; never deployed. The cost stays as it was:
an unattended upgrade that touches their libraries stops and starts both gunicorns (about 1 s of 502s) and all Daphne
workers at once, and they always run current library code.

## deploy/roles/gunicorn - systemd socket activation (2026-12-18)

A gunicorn stop/start used to drop its socket for about a second, and every request in that second got a 502: the
2026-12-14 website 500s (manual `try-restart` of the api), and every needrestart run after an upgrade touching Python
(2026-12-18 06:40), which the user chose to keep (needrestart entry, same day). Now `gunicorn-<env>.socket` owns
`<site_path>/run/<site_name>.socket`: systemd keeps it listening while gunicorn restarts, the kernel queues new
connections, and the new master accepts them. nginx sees a slow answer, not a refused connection, as long as the
restart takes less than its `proxy_read_timeout`.

Read from gunicorn 26.0.0's source (2026-12-18): with `LISTEN_FDS` set, `create_sockets` builds its listeners from the
passed descriptors and ignores `--bind` (kept in the unit, harmless), and `stop()` never unlinks a systemd socket.
`KillMode=mixed`: systemd sends SIGTERM to the master only, which stops its workers gracefully, instead of to every
process at once.

The service `Requires=` and comes `After=` its socket, so starting the service starts the socket on a fresh host. The
first deploy on a running host needs one short planned gap: the old gunicorn bound the path itself, so the handler
stops gunicorn, (re)starts the socket, then starts gunicorn (`Restart gunicorn socket`, defined before `Enable and
restart gunicorn` because handlers run in file order). From then on only a changed socket unit drops connections.
The socket task only enables it, never starts it, so a running host is not switched before the handler stops gunicorn.

Molecule: the frontend verify hard-restarts gunicorn (`systemctl restart`) under 20 s of requests and asserts every
answer is 200 and the socket is active and enabled; without the socket this fails with 502s. The backend scenarios do
not start services, so `verify_api.yml` asserts the units only.

Correction (same day): `SocketMode=0666`, not 0660. gunicorn created its own socket with umask 0 (mode 0777), and
not every client of the api socket is known to run in `webapps`; access stays gated by the `run/` directory, as before.

## website/core/helpers.py check_export_status - engine errors read as "no export" (2026-12-18)

On 2026-12-14 a manual `try-restart` of the api gunicorn left its socket missing for about a second, and three
address-page requests answered 500: `export_status` raised `BackendError` (502 from nginx) straight through
`get_context_data`. The helper now returns `{}` on `BackendError`, as `check_pnl_state` beside it always has: the
address and export pages render as if no export were running. Accepted cost: during an engine outage the export page
offers the form and hides a running export's Cancel button; submitting then fails on `start_export` with its own
message. The client function `api.client.export_status` still raises (the private-data integration test relies on it).
Socket activation for both gunicorns (same day) removes the restart case itself; this covers every other engine error.

## deploy/roles/postgresql/templates/pg_backup_rotated.sh - pipefail (2026-12-18)

The script tested `if ! pg_dump ... | gzip > file.in_progress`, which without `pipefail` is gzip's exit status only.
A pg_dump that failed (password, connection, disk) left a gzip of nothing, renamed as a finished backup, with no
message: the hourly backups could have been empty for any length of time without a cron mail. `set -o pipefail` now
makes the failure branch run (stderr, so cron mails the admin). Found while writing the restore check below; whether
any production backup was ever empty is not known (a size check on the server would tell: `ls -l` of the newest
`.sql.gz` files).

## deploy/molecule/shared/verify.yml - crons, backup restore, fail2ban, certbot (2026-12-18)

Every scenario now checks: each cron job is in the right crontab (backup in the admin's, site jobs in the web user's)
and its script exists and is executable; a backup made the way the cron makes it finishes with no stderr and
restores into a scratch database with the same number of public tables and `django_migrations` rows; fail2ban answers
with all eight jails the role configures (its journal goes into the failure message), the URL-scanner jail reads
`/var/log/nginx/access.log` (openresty's) and ignores 127.0.0.1 and the controller 46.4.59.234; `certbot --version`
runs and the renewal hook is in place. The renewal cron itself is production-only and skipped under Molecule.

Not tested, on purpose: pgbouncer. It is installed, configured and running, but the website connects straight to
PostgreSQL on 5432 (`pg_service.conf`), so nothing uses it. Its `userlist.txt` line gives the database name as the
password. Whether to remove it is the user's call.

## website/integration_tests/test_pnl_integration.py PnlStateTest - the address page's P&L call (2026-12-18)

Nothing tested `/api/v2/pnl/<bundle>/state/` against a real engine: the other P&L integration tests use the widget's
scoped key, and the address page calls `pnl_state` with the website's own key (`IsAuthenticated` on the engine). An
unknown bundle must answer `{"state": None, "seen": False}`, directly and through `check_pnl_state`. Not run here
(the integration tests start the engine outside the workspace).

## deploy/roles/postgresql/tasks/pgbouncer.yml - pgbouncer removed (user, 2026-12-18)

pgbouncer was installed, configured and running on the website's host but nothing used it: the website connects
through `pg_service.conf` to 5432, the engine API's `DATABASE_PORT` is 5432, and nothing in either repository names
6432. Its `userlist.txt` line gave the database name as user and password, so a connection through it would have
failed anyway, while `pgbouncer.ini` held the real database password in plain text. The user decided to remove it.
The tasks now purge the package and delete `/etc/pgbouncer` (the purge stops the service); the restart handler is
gone. Molecule asserts the package, the directory and a listener on 6432 are all absent. The `^pgbouncer` line in
`needrestart-asastats.conf` is left; it matches nothing now and is harmless. Once every host has been converged, the
two removal tasks can be deleted too.

## deploy/molecule/shared/converge.yml, verify.yml - Daphne runs in Molecule (2026-12-19)

The first CI run of the 2026-12-18 checks failed at "Learn what the live poll answers": 502 from openresty. The shared
converge listed every role of `site_playbook.yml` except `websockets`, so no scenario had ever installed supervisor or
Daphne, and the nginx upstream had no sockets. Nothing was wrong on the servers. The role is in the list now, in the
playbook's order; a role added to the playbook must be added there too.

Corrected in the check at the same time:

- The poll's answer is asserted after all: 302. An anonymous reader is sent to `/accounts/login/` by the widget's
  access gate, before Redis or the engine is asked. The old status list lacked 302, and both `uri` and the Python loop
  followed it to the login page, which gunicorn serves. Now neither follows redirects.
- All workers must be RUNNING first, since nginx hides a dead one by asking the next. `supervisorctl status` exits 0
  for STARTING too (seen), so the states are read, not the exit code.
- If Daphne does not answer, the failure shows the workers' states and the end of `asgi.log`.

Tried on this computer without nginx: the rendered supervisor conf (no user switch), the rendered `asgir` and the
check's own loop against a stand-in that tries the next socket on an error. 337 polls across the four restarts, all 302.
Polling from the moment supervisord started gave 29 502s, the seconds before the first worker binds its socket.

## deploy/tasks/env_check.yml - stop before writing a bad .env (2026-12-19)

Two faults of one day's deploys. An old `deploy/.env.production` on the deploying computer put a Redis password into the
website's `.env` that Redis 6380 refuses: every cached page answered 500. On 2026-11-25 a deploy had dropped the `DAO_*`
settings. Now `tasks/env_check.yml`, in `pre_tasks` and so before any role, stops the run if

- a Redis listening on this host refuses `REDIS_PASSWORD` (WRONGPASS or NOAUTH; a closed port or a Redis without a
  password passes, so a new host does). Before the roles, because the `redis` role writes `requirepass` from the same
  value: a full run with a wrong password would have locked the other application out of the shared 6380 instead.
- a setting with a value in the server's `.env` would be missing or empty in the new one. The new file is the role's
  own template rendered on the controller, with the key lists read from the task in `environment.yml` (they stay there:
  `backend/scripts/check_envs.sh` reads them from it too).

Names only, never values. On purpose: `-e allow_redis_password_change=true`, `-e allow_dropped_settings=true`. Runs with
the tags that write either (`--tags env-check` alone only checks). Every Molecule converge imports it, which covers the
passing side (new host, second run). The refusals were tried on this computer with real ansible and scratch Redis
servers: wrong, missing and quoted passwords, dropped and emptied settings, both overrides, `--check`.

## website/scripts/deploy_check.py - voting (2026-12-19)

`/dao/` answers 200 with voting off, so the check passed while `/dao/session/1/` was a 404 (the `votingdapp` submodule
had gone back to a version without a mainnet app). It now fails on `id-dao-unavailable`, and opens the newest session
linked from `/dao/`. No session linked is a failure too.

## deploy/molecule/shared/verify.yml - SHELL in the web user's crontab (2026-12-19)

The check looked for `SHELL=/bin/bash` and failed on its first CI run: `ansible.builtin.cron` with `env: true` writes
`SHELL="/bin/bash"`, and cron drops the quotes. The role was right. The check now takes both forms.

## deploy/roles/postgresql/templates/pg_backup_rotated.sh - first run on a new host (2026-12-19)

Molecule's first real backup printed "find: .../postgresql/: No such file or directory": expired backups are looked for
before `perform_backups` creates the folder. The backup was made all the same, and a server that has backups never
shows it. The script now creates the folder first, so any output of this job means something again.

## deploy/roles/hardening - the nginx jails never read a log (2026-12-19)

Molecule's new check found it: "No file is currently monitored". Ubuntu 24.04's fail2ban sets `backend = systemd` in
`jail.d/defaults-debian.conf` for every jail, and that backend ignores `logpath`. All six nginx jails ran and could never
ban anybody; SSH was not affected (it is in the journal). They now have `backend = auto`.

Working jails needed narrower filters. `nginx-noscript` looked for `.php`, `.pl`, ... anywhere in the line, and the user
agent of Facebook's link-preview bot ends in `externalhit_uatext.php`; a reader coming from google.pl would match too.
`noscript`, `nohome`, `noproxy` and `urlscanners` now match the requested path only.

Measured on liveserver's access logs, 2026-10-29 to 2026-11-16 (2.9 million lines): about 459 bans of 120 minutes in 19
days, 386 of them by `noscript`, whose matches were never answered 200. `action_mw` mails each ban. `maxretry = 2` is in
effect one request over http, since the redirect to https is logged as well.

`nginx-badbots` still cannot match: its pattern ends at the user agent, and the `timed` format has two more fields.

Tried with Ubuntu's own fail2ban 1.0.2 package, unprivileged, old and new configuration side by side. The role creates
the two logs if they are missing: without one fail2ban does not start, and SSH would lose its jail.

## deploy/molecule/production/converge.yml - test values only (2026-12-19)

It loaded the real `.env.production` files, so a test container ran the website with production's mail, social and API
secrets. It now loads the same three files as `ci`; they hold every key the production settings and the roles need
(compared by name). `default` still prefers a local `.env.testing`.

## website/core/management/commands/reportstodiscord.py - reader reports to Discord (2026-12-19)

The reports' cron mail never leaves the server (the host blocks it), so nobody saw new reports. User: post them to
Discord. A cron job every 10 minutes posts asset and translation reports that are open and not yet `posted`.

- **`posted` is set only after Discord took the message**, so an outage delays a report and loses none. The first run posts
  every report still open.
- **At most 10 per run**: anonymous readers can send reports, and Discord limits a webhook.
- **No contact, address or username is posted**, only whether one was left. The website's privacy policy names Discord for
  the rest. **Reports from the app are posted without their text**, because the app's own policy does not name Discord.
- Readers' text is in a code block without backticks, mentions are off, link previews are off.
- The webhook's URL is a secret (whoever has it can post), so errors name only the kind of failure.
- The mail scripts stay: `backend/scripts/gunicorn_check.sh` runs `assetfeedbackmailcron.sh`.
- Tried against a local stand-in, never against Discord. `--test` is for that.

**Correction, same day.** The privacy policy does not name Discord and reports from the app are posted with their text.
I had added a policy line because Discord stores the text; user: the policy need not say that we read bug reports.

## website/static/site.webmanifest, website/config/urls.py ROOT_ASSETS, deploy nginx favicon.conf - names and the 512px icon (2026-12-19)

`name` and `short_name` were empty, so an installed web app had no name from the manifest. The manifest also listed
`/android-chrome-512x512.png`, which neither nginx nor `ROOT_ASSETS` knew: on the live site it fell through to the
bundle-name catch-all and answered 302 to an HTML page. Found while looking at a cropped Firefox new-tab tile, which is a
separate matter (the tile showed the wide logo, which no icon link names). The 256px entries stay, though no such file exists.

## deploy/roles/projectsetup - cron scripts pass on their exit code (2026-12-20)

`site-watch` (backend, role backupalert) now tells Discord when a crontab job exits with an error. Three jobs could not fail:
`managementcommandoutputcron.sh` (deleted accounts, public bundles) ended with `exit 0` whatever happened, `translationreportsmailcron.sh`
with an `if`, and the reader reports are piped into `logger`, whose exit code won. The first two now return the command's code, the
third has `set -o pipefail` (the crontab's SHELL is bash). Output and mail are as before.

## website/api/tokens.py, api/urls.py, config/settings/base.py - password guesses limited, revocation reaches refresh tokens (2026-12-22)

`POST /api/v2/token/` had no limit anywhere: 500 wrong passwords got 500 answers, and the right one then got a token. Each
guess costs a password hash, about 0.57 s of CPU here, so guessing could also keep the workers busy. Measured on a local copy.
liveserver's logs of 2026-10-29 to 2026-11-16 hold 17 requests to it from 13 addresses, none of them successful.

- **10 a minute per address, for both token endpoints.** The address is `X-Real-IP`, as in `api/vestige.py`.
- **20 an hour per username, from all addresses together**, successful requests included. The price is that somebody can keep an
  account from getting tokens with its password for an hour; signing in and tokens already issued are not affected. The name is
  hashed in the cache key, because it is personal and may hold characters a key can't.
- **A refresh token is checked against `Profile.api_tokens_valid_from`.** `revoke_api_tokens` stopped access tokens only: an old
  refresh token (730 days) still gave a new access token, whose `iat` was after the cutoff. simplejwt's own refresh also
  answered 500 for a deleted account; it is a 401 now.
- **`NUM_PROXIES = 1`.** DRF otherwise identifies an anonymous caller by the whole `X-Forwarded-For`, and nginx appends to what
  the client sent, so a different made-up value each time was a new caller each time: 20 of 20 requests passed the wallet
  sign-in's limit of 5 a minute. It covers every throttle that uses `get_ident`: `walletauth-login`, the app's sign-in and the
  anonymous part of the consensus panel. A second proxy in front of nginx would need 2.

## website/core/urls.py, website/templates/base.html - dates past 2026 (2026-12-22)

The address pattern of the monthly transparency reports ended at 2026. From the first 2027 report on, `/sitemap.xml` would have
answered 500, because the sitemap reverses the address of every report, and the report's own address would have been read as a
bundle name. The pattern now covers 2020 to 2099. The year in the footer was typed in; it comes from `{% now "Y" %}` now.

## website/api/stream.py - an open connection is checked again (2026-12-22)

The credential and the tier were read once, when the connection opened. A revoked key, a deleted account or an ended
subscription kept receiving data until the client left. `admitted()` now runs again every `RECHECK_EVERY` seconds (300) and
closes with the codes of a refused connection. An error during that check, such as the database being away, is logged and keeps
the connection until the next one.

Both database reads moved from `sync_to_async` to `database_sync_to_async`. Daphne sends no `request_started`, so nothing closed
a dead connection: after PostgreSQL dropped it, every sign-in in that process failed until another WebSocket of the same process
repaired it (3 of 3 attempts on a local copy).

## website/config/settings/production.py - cookies over HTTPS only (2026-12-22)

`manage.py check --deploy` reported the session cookie and the CSRF cookie without `Secure` (security.W012, W016). A plain
`http://` request reaches nginx only, which answers with a redirect, but the browser had already sent the 28-day session cookie
unencrypted unless it knew the site's HSTS. The three `*_COOKIE_SECURE` settings stop that.

`SECURE_PROXY_SSL_HEADER` stays unset on purpose. With it `request.is_secure()` becomes true, and Django then refuses a POST
that carries neither `Origin` nor `Referer`; whether every client of ours sends one was not checked.

## deploy/roles/nginx/templates/site_server_block.conf - the API token address limited in nginx (2026-12-22)

`/api/v2/token/` and `/api/v2/token/refresh/` take the login page's zone: 4 a minute per address after a burst of 5. Django has
its own limits (`website/api/tokens.py`), but a refusal there still holds a worker for a moment; nginx refuses before one is
used. 429 and not 503, so `error_page 503` never answers an API client with HTML. Tested with nginx 1.22 and a stand-in for
gunicorn: 12 requests at once gave 6 answers from the application and 6 refusals.

## deploy/roles/nginx/templates/site_server_block.conf - robots.txt rendered by Django (2026-12-22)

nginx served the template file itself, so crawlers read `Sitemap: {{ WEBSITE_URL }}/sitemap.xml`. Without the location the
request reaches Django's `index_file` view, which renders it as text/plain and was there all along.

## deploy/roles/nginx - TLS 1.2 and 1.3 (2026-12-22)

`ssl.conf` allowed TLS 1.0, 1.1 and 1.2 and had no 1.3. Every browser that runs the site's scripts knows 1.2; 1.3 saves one
round trip on each new connection. The curve was secp384r1 alone, the slowest of the common ones for the server; X25519 comes
first now. The ciphers are the six of Mozilla's "intermediate" list.

**The versions stand in two places on purpose.** The default server on :443 answers first, before the host name is known, so its
version list decides for every site. It takes the http-level line, which the distribution ships in `nginx.conf` with TLS 1.0 in
it. `setup_nginx.yml` edits that line. A file in `conf.d` with its own `ssl_protocols` does not replace it: nginx refused to
start on the duplicate.

`ssl_stapling` and the `resolver` it needed are gone. Let's Encrypt closed its OCSP service in 2025 and its certificates name no
responder, so nginx only logged "ssl_stapling ignored" at every start. Nothing else used the resolver.

## deploy/roles/nginx/templates/security_headers.conf - one file for the security headers (2026-12-22)

The three headers moved out of `ssl.conf` into a file of their own, because a location with an `add_header` drops every one it
inherits. The location for hashed static files did that with its `Cache-Control`, so scripts and styles went out without HSTS,
`nosniff` and the CSP. They also carried two `Cache-Control` headers, one from `expires` and one from `add_header`.

`frame-ancestors 'self'` is new: no other site can show ours inside its own page (Django's clickjacking middleware is not
installed). Widgets need no exception. In the server's logs of November none of 1,587,622 requests under `/widgets/` named
another site as the referring page, and no code or document of ours mentions an iframe. The risk was small before too, because
the session cookie is `SameSite=Lax` and never reaches a page framed by another site.

`always` puts the headers on error answers as well. `backend/deploy` includes `ssl.conf` for api.asastats.com, so that site
gets the same headers.

## deploy/roles/projectsetup/tasks/project_scripts.yml - scripts and styles compressed once (2026-12-22)

nginx compressed every script and style again for each request, at level 3. After `collectstatic` the deploy now writes a `.gz`
at level 9 beside each hashed file, and `gzip_static` sends that. For the reader the stylesheet falls from 61,883 to 51,798
bytes and the largest wallet script from 262,393 to 237,749. A second run writes nothing.

The location matches Vite's names too (`dist/esm-DOo2C0cT.js`). Those carry a content hash of their own, but had the plain
10-day expiry, because the pattern knew only Django's 12 hex digits. SVG files and the web manifest joined `gzip_types`.

`gzip_static` must be compiled in: `openresty -V 2>&1 | grep -o http_gzip_static_module`. Without it nginx does not start.

## website/static/js/charttheme.js, static/css/input.css - the classic charts in the theme's colours (2026-12-22)

Chart.js draws on a canvas, which follows no CSS variables. The charts kept one set of hex colours in all themes: a dark green
that disappeared on dark cards, two greys for Liquidity and DeFi, white lines between slices and grey text. `charttheme.js`
resolves the theme's own colours for text, lines and slices, and repaints when the theme or the device's scheme changes.

**The payload stays as it was**, because the PDF, the Dynamic layout and the tests read it. The script maps the payload's six
category colours to the `--c-*` properties of `.charts`. `utils/tests/test_charts.py` fails when a category colour changes in
Python and not there. In the asset and NFT charts `#ababab` is "Others", so only the three category charts are mapped.

The new colours were measured in every pairing, because any category can be empty and bring two others together. The smallest
difference (OKLab x100) for a reader with a red-green deficiency is 11.3 in the light set and 11.0 in the dark one, with full
colour vision 21.1 and 22.0. With the old colours Staked and DeFi differed by 2.4 for such a reader; 8 is the usual minimum.
The historic page (`consolidated.js`) still draws
the old colours.

## website/static/css/input.css - charts on a phone, one at a time (2026-12-22)

On a phone the five charts stood under each other, each with a one-column legend, and the first asset began at 2,870 px, four
screens down. They are swiped sideways now, with the next one peeking in as the hint, and the legends have two columns. The
first asset begins at 1,360 px. The overview pie comes first through `order`, because the bar chart is half as tall.

From 640 px up nothing moves except the canvas: its flex basis is 0, since the `width="500"` attribute took the legend's room
and long asset names were cut to nothing. The conditions of `test_charts_stack_their_legend_on_a_narrow_screen` and
`test_charts_never_overflow_their_column` were measured in headless Firefox at 450, 768 and 1400 px and hold.

## website/templates/account/base_auth.html - the button stands under its fields (2026-12-22)

"Log in" and "Sign up" stood under the five provider buttons, the divider and the "Forgot your password?" links: at 989 px on a
phone, a screen below the password field. The button now closes the form's own section, at 505 px, and is the next stop for the
Tab key after the last field. The class `primaryAction` stays; `functional_tests/test_custom_login.py` reads its first match.

## website/static/js/theme.js, templates/base.html - the phone browser's bar in the page's colour (2026-12-22)

`theme-color` was #ffffff for everybody, so a phone in a dark theme kept a white bar over the page. The page now names the
header's colour of each brand theme, one per colour scheme, and `syncThemeColor()` writes the chosen theme's own into both:
a reader's theme outranks the phone's setting. A page without a header keeps the two defaults.

## wallet/src/entry.ts - the wallet code loads when a page can use it (2026-12-22)

Every page loaded the whole wallet package, 1,025,872 bytes (303,893 compressed), because `bundle.js` imported `main.ts` at
once. It now waits for one of the mount points in `MOUNTS`. A signed-out page has its only one inside the closed sign-in
dialog, so there the import starts when the dialog opens; the list of wallets was requested 0.35 s after the click on a local
copy. The swap and sweep markers arrive by htmx, hence the listener on `htmx:after:settle`.

**A new mount point must be added to `MOUNTS`**, or its feature never starts. `entry.test.ts` reads the bootstraps' own
selectors and fails when one is missing. Two cases load everything at once, as before: the app, which finishes interrupted
wallet steps and clears them at logout on any page, and the browser tests' mock wallet. Not tested with a real wallet.

## website/templates - English texts left on translated pages (2026-12-22)

Seven templates still had texts outside the catalogs: the CSV export and "Online" tooltips, the marketplace link titles, the
plan buttons, the "Not implemented yet" tip, the main menu's label and the paragraph under the tax reports. That paragraph is
also shorter now, and its four link titles, which repeated the links, are gone.

"Listed at" stood before a marketplace's name, but eleven languages had translated it as a price ("Gelistet für"). The English is
"Listed on" now, with new translations; the old entry stays in the catalogs until the next makemessages. The plan buttons have
a context, because "Subscribe" and "Start" need other words elsewhere.

The nine new texts were added by hand to the 15 `django.po`, without makemessages, and compiled with `msgfmt --check`; the same
command rebuilds the previous `.mo` files byte for byte. Unreviewed by native speakers.

## website/static/css/input.css - charts on a phone, one at a time (2026-12-22)

On a phone the five charts stood under each other, each with a one-column legend, and the first asset began at 2,870 px, four
screens down. They are swiped sideways now, with the next one peeking in as the hint, and the legends have two columns. The
first asset begins at 1,360 px. The overview pie comes first through `order`, because the bar chart is half as tall.

From 640 px up nothing moves except the canvas: its flex basis is 0, since the `width="500"` attribute took the legend's room
and long asset names were cut to nothing. The conditions of `test_charts_stack_their_legend_on_a_narrow_screen` and
`test_charts_never_overflow_their_column` were measured in headless Firefox at 450, 768 and 1400 px and hold.

## website/locale/*/LC_MESSAGES - 50 corrections in twelve languages (2026-12-22)

From a reading of the texts added since 2026-12-06 and of the busiest pages. Some said the wrong thing: the French "ago on" put a
date's "le" before a marketplace's name, "Max purchase" was the highest bid in Chinese, "asking" an auction's starting price in
Polish, "Missing a staking pool?" a lost pool in Indonesian, and "borrowed" could mean "lent" in Spanish, Portuguese and Italian.
The rest follows the glossary or what the other texts already say. Seven Russian texts still had "ты", which the community review
of 2026-12-13 had replaced with "вы".

Edited entry by entry in the `.po` files, without makemessages, and compiled with `msgfmt --check-format`. Comparing the `.mo` files
before and after shows these 50 and nothing else. Not read by native speakers.

## website/static/js/address.js, consolidated.js, index.js - page text is written as text (2026-12-22)

GitHub's code scanning named five places that put a page's text into its HTML: the address field's content in the larger field that
replaces it, an asset's unit name (its creator chooses it, at most eight bytes) in the price switches, and the currency code in the
totals. They use `textContent` and `val()` now.

The price switches read their own text to know which way to turn, and that failed for some names. "0.5 xALGO/ALGO" contains "ALGO/",
so clicking a price of xALGO, gALGO, mALGO or TALGO changed nothing; a unit with "&" or "<" never matched the page's HTML; and "A"
is a part of "ALGO". They look for " ALGO/" and for the unit followed by a slash now.

## website/functional_tests - the visual changes of 2026-12-22, in a browser (2026-12-22)

Nine tests: the charts' colours after a change of theme and their swipe at 390 px, the login button's place on a phone, the browser
bar's colour, the wallet code that waits for its dialog, the Croatian texts of five pages, and text from the chain on the historic
page. All nine fail on the code from before those changes (`1d47867c`, widgets `6e029ec`).

On a busy computer a chart's first picture can differ slightly from a later one in the same theme (seen twice, cause unknown). The
way back to the light theme therefore compares the colours that fill each canvas, not the pictures.

## wallet/package.json - packages with security notices (2026-12-22)

GitHub listed 64 notices for `package-lock.json`. 27 of its entries moved, each to a version at least a week old, `proxy-from-env` went,
and that closes 50.
JSON takes no comments, so here is what the new overrides are for:

- `axios`: `@coinbase/cdp-sdk`, below WalletConnect, pins 1.16.0 exactly.
- `semver` under `@reown/appkit` and `ws` under `@walletconnect/socket-transport` 1.8.0: pinned exactly too (7.7.2 and 7.5.3).
- `js-yaml`: raised from ^4.2.0.

Jest (816 tests, coverage 100%), `tsc`, `typedoc` and both builds pass, and **the builds write the same files byte for byte**, so
nothing that readers load has changed. `npm update` left `brace-expansion` at 1.1.15 until its entry in the lock was deleted.

Left open, 14 notices: Vite (6, all about its development server; 8.1.7 has the fixes but renames nearly every built file, so it
needs sign-in checks with real wallets), `es-toolkit` (1, came the same evening; WalletConnect pins it exactly. The fault is in
`template`, which the served files do not contain. An override changes three of them, so it can go with Vite), `minimatch` 10 under `typedoc` (2; with 11 it stops at "mini.matchOne is not a function"),
`decode-uri-component` 0.2 (2, Defly's WalletConnect v1), `zod` 3 (1, WalletConnect), `uuid` 9 (1, Kibisis) and `elliptic` (1, no
fixed version).

## website/static/js/index.js:createTextarea, website/locale - the address field's hint in 15 languages (2026-12-22)

"Enter up to five Algorand addresses" stood inside the markup, so every reader saw it in English. It goes through `gettext` now and is
set as an attribute, so a quotation mark in a translation cannot end the tag. Five is `MAX_BUNDLE_SIZE`, the same for everybody on the
home page.

Four texts were corrected with it. Ukrainian: "підписки" instead of "передплати", as everywhere else, and "сплачено" instead of
"заплатив", which assumed a man. Brazilian: borrowed positions are "tomadas em empréstimo", because "emprestadas" can also mean lent.
Edited without makemessages, compiled with `msgfmt --check-format`, not read by native speakers.

## website/core/views.py:ProfileApiTokensRevokeView, core/models.py:Profile.jwt_valid_from - a reader revokes their own tokens (2026-12-22)

A token pair works for one and two years, and only an administrator could end it (`revoke_api_tokens`). `/profile/api/` has a button
now, behind a fold-out, so that it takes two clicks.

**A second cutoff, for token pairs only.** `api_tokens_valid_from` refuses server keys as well. Somebody who has moved to server keys
and wants the old pairs dead would stop their own servers with it, and each key has its own Revoke. The later of the two moments
counts, so neither the command nor the button can weaken what the other did; `--restore` clears only the command's.

**Not for the accounts in `API_LIVE_SHARED_TOKEN_USER_IDS`.** The site's widgets and the phone app work with a token of those accounts,
and one click would stop them for every reader. The page gives the reason instead of the button, and the view refuses the request too.

**Two sentences on the page were wrong.** "Obtaining a new pair invalidates the tokens above": nothing did that, the old pair worked on
until it expired. "You have no tokens yet": the page can't know, because tokens are not stored.

- `iat` counts whole seconds, so a pair obtained in the same second as the click is refused too. It fails on the safe side.
- An open live connection ends at its next check, within five minutes (`RECHECK_EVERY` in `api/stream.py`).
- The page that shows a pair is sent with `Cache-Control: no-store` now, like the one that shows a new server key. Without it the browser
  kept a copy, and "Back" showed the tokens on a shared computer even after signing out.
- The engine and the router don't check these tokens, so the website's column reaches everything that accepts one.
- The Russian text for a revoked token said "Выпусти", the only informal verb left in that catalogue; it is "Выпустите" now.

Migration core 0024, one nullable column. Texts in 15 languages, edited without makemessages, not read by native speakers.

## wallet/package.json - Vite 8.4.4, es-toolkit and uuid (2026-12-23)

Closes eight of GitHub's notices: six about Vite's development server (one critical), one for `es-toolkit`, one for `uuid`.

- `es-toolkit` is an override because WalletConnect pins 1.39.3 exactly.
- `uuid` 11.1.1 is an override for Kibisis' `@agoralabs-sh/avm-web-provider`, which asks for ^9.0.1 and calls only `v4`.

Nearly every built file has a new name and the total size is the same. Jest (816 tests, coverage 100%), `tsc` and both builds pass, and a
second build gives identical files. Pera, Defly, Lute, Kibisis, Exodus and the EVM WalletConnect were started in headless Firefox with
the old and the new files: same dialogs, no script error. No real wallet has signed in with it here.

Seven notices were dismissed on GitHub on 2026-12-23, because no fixed version exists or fits: `elliptic`, `pillow`, `zod`, and two each
for `decode-uri-component` and `minimatch`.

## website/static/js/charttheme.js, consolidated.js - the historic page too, and bars that kept their colours (2026-12-23)

The historic page's charts take the theme's colours, as the address page's do since 2026-12-22. The widget's page must load
`charttheme.js` before `consolidated.js`, so the widgets commit goes out together with this one.

Correction to the entry of 2026-12-22: not everything was repainted. After a change of theme the bars of the distribution chart kept
the old theme's colours while their legend showed the new ones, and the axis lines stayed white or dark. Chart.js 4.6.3 shares one
set of options among the bars of a dataset and does not renew it in `update("none")`; a plain `update()` does. The browser test
compared pictures of the whole chart, which the grid lines had changed; it compares each bar with its data now.

`repaint` skips charts whose canvas left the page: the historic page draws new ones for every snapshot and never destroys the old ones,
and one with more categories than the current snapshot would throw.

## website/templates/about.html - on-chain voting is tested on mainnet (2026-12-23)

The sentence still said testnet. The first test session on mainnet had its vote until 2026-12-21, and a second one with changed code is
planned, so the sentence names no session. It has to change again when voting is released. Translations edited without makemessages, only
the network's name differs; not read by native speakers.

## deploy/roles/nginx/templates/site_http_block.conf, site_server_block.conf - Meta's AI crawler refused (2026-12-23)

`meta-externalagent` made about 225,000 requests to swap and login links in 19 days, although robots.txt disallows them. nginx answers it
with 403 before Django is asked. robots.txt stays readable, so that it can learn the rule. `facebookexternalhit`, which makes the previews
of links shared on Facebook, WhatsApp and Instagram, is another agent and is not refused. The refusals stay in the access log; no
fail2ban filter reads a status, so none of them bans because of a 403.

## website/functional_tests/base.py - `wait_until` retries on chromedriver's other stale error (2026-12-23)

GitHub's `build` run 51288364866 failed on Python 3.14 (3.12 passed) in `test_a_reset_the_engine_refuses_says_so`: the form had just been
sent, and the body was read while the new page replaced it. Chrome 159 then says "Node with given id does not belong to the document" as a
plain `WebDriverException`, not as a stale element. The page-load helper knew that since before, `wait_until` did not. Both use one check now;
any other browser error still fails at once.

## website/permissiondapp - the updater signs as the writer (2026-12-24)

Not live yet: it waits for the submodule's commit "A writer who can't change votes, for the updater". From that commit on,
`check_and_update_permission_dapp_boxes` signs with `WRITER_MAINNET_MNEMONIC` and `WRITER_MAINNET_ADDRESS`, not with `CREATOR_MAINNET_*`.
Both have to be in the server's `permissiondapp/dapp/.env` before the website is deployed with it, or `permissionsupdater` can't write.
Why and how: the submodule's `docs/logbook.md`.

## website/core/permission_providers/updater.py - an error can't hang the updater any more (2026-12-24)

`_refresh_permissions` logs its error in the worker process. Before, the pool sent it to the main process, and 30 of the Algorand SDK's
errors can't be rebuilt there, because their classes take no arguments. `async_result.get()` then never returned and nothing was logged;
only the unit's `RuntimeMaxSec=20h` ended that. A discount on a Subtopia tier would do it: its box is named `b_d`, and `encode_address`
raises `WrongKeyBytesLengthError` for that. No tier has one now. Found while auditing the Permission dApp.

**Discounts are still not safe.** While one exists, every run ends with that error before it writes anything, only now it's in the log and
the updates go on once the discount is gone. Skipping its box is a change for the dApp (`network.py`, `fetch_subscriptions_from_boxes`).

Tried with the real loop: such an error in the first cycle, three more cycles, a normal exit. The error is in the worker's own log and in
`permissions_MainProcess*`, the one that the backup collects, because a forked worker inherits that handler.

Not changed, but it matters before a move to Python 3.14, where a pool starts its workers with `forkserver`. Tried with that start method,
the updater never runs a cycle, with or without this change: the settings put the dApp's folder first on `sys.path`, so a fresh worker
finds the dApp's `utils.py` before the website's `utils`. A pool from `multiprocessing.get_context("fork")` would avoid it. The unit tests
don't show it, because they replace the pool.

## website/core/permission_providers/permissiondapp.py, core/dao_providers/votingdapp.py - the node from our settings (2026-12-24)

Finding P9 of the Permission dApp's audit. Both asked the dApp's `environment_variables()` for a node, which loads the dApp's whole
`.env` into the process: every web process held the writer's words from the first sign-in on. They use `ALGOD_URL` and `ALGOD_TOKEN` now;
the server's `.env` has had both nodes the same, `127.0.0.1:8080` (user, 2026-12-24). On Testnet, in development only, the DAO pages still
ask the dApp's environment, because the website has no setting for a second node. The updater needs the words and still loads them.

It's the same system user, so somebody who can read files on the server still can read the words. A separate user for the updater was
considered and left out: since the dApp compares whole boxes, the updater itself undoes what a stolen writer's key does, and that key can't touch votes.

This replaces the first point of "CI's failures" (2026-12-11): the settings are no fallback any more.

## website/core/models.py - large numbers from a box, and votes after a change of address (2026-12-24)

- P10: a box holds up to 2**64 - 1 and these columns up to 2**63 - 1, so a larger permission made signing in fail with error 500. Only a
  stolen key or a bug writes one; the largest real permission is a million times smaller. Both numbers are cut to the column's limit.
- P11: `save()` cleared the permission and left the votes when the address changed. "Votes don't go to 0" then blocked every later update, so
  a governor who moved to an address with a subscription never got it. Votes are cleared too. The rule itself stays: a wrong answer from the
  chain must not take away what a governor has.

## website/core/permission_providers/updater.py - its errors have a file name of their own (2026-12-24)

The second process, where the errors are logged since `5ab42d3`, wrote to `process_ForkPoolWorker-1_<pid>.log`, a name that says nothing about
the updater. It's `permissions_ForkPoolWorker-1_<pid>.log` now, and `site-watch` reads the newest one (backend logbook,
"deploy/roles/backupalert - the permissions updater").

## website/permissiondapp - whole boxes compared, no error stops the others (2026-12-24)

The dApp's commit "Scripts: fixed document numbers, whole boxes compared, no error stops the others"; its logbook has the why. For the website: `refresh()` can raise an `ExceptionGroup` that names every box that failed,
or that something else had changed, after all the others were written. The section above, "the updater signs as the writer", says
"Not live yet": it has been live since 2026-12-24.
