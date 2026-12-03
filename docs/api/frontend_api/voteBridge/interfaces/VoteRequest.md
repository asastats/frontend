[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBridge](../README.md) / VoteRequest

# Interface: VoteRequest

Defined in: [voteBridge.ts:18](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L18)

One vote, as the panel's data attributes describe it.

## Properties

### appId

> **appId**: `number`

Defined in: [voteBridge.ts:22](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L22)

Voting dApp id.

***

### method

> **method**: `string`

Defined in: [voteBridge.ts:30](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L30)

ARC-4 signature from the ARC-56 file, e.g. `vote(uint64,uint64)void`.

***

### option

> **option**: `number`

Defined in: [voteBridge.ts:28](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L28)

Zero-based option index.

***

### permissionAppId

> **permissionAppId**: `number`

Defined in: [voteBridge.ts:24](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L24)

Permission dApp id; the contract reads `votes_of` from it.

***

### seat

> **seat**: `string`

Defined in: [voteBridge.ts:20](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L20)

Governor seat; must be a connected account, it signs.

***

### sessionId

> **sessionId**: `number`

Defined in: [voteBridge.ts:26](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L26)

Voting session id.
