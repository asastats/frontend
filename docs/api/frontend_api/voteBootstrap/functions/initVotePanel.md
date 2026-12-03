[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBootstrap](../README.md) / initVotePanel

# Function: initVotePanel()

> **initVotePanel**(`doc?`): `Promise`\<`void`\>

Defined in: [voteBootstrap.ts:298](https://github.com/asastats/frontend/blob/main/wallet/src/voteBootstrap.ts#L298)

Bind the panel's buttons, then build the wallet manager and publish `window.asastatsVote`.

A no-op without the panel or when already bound. A `window.asastatsVote` set
before this runs is kept (the functional tests install a stub).

## Parameters

### doc?

`Document` = `document`

Document to query.

## Returns

`Promise`\<`void`\>
