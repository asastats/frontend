[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBootstrap](../README.md) / VoteApi

# Interface: VoteApi

Defined in: [voteBootstrap.ts:18](https://github.com/asastats/frontend/blob/main/wallet/src/voteBootstrap.ts#L18)

What the panel calls, resolved from `window.asastatsVote` at click time.

## Properties

### accounts

> **accounts**: () => `string`[]

Defined in: [voteBootstrap.ts:20](https://github.com/asastats/frontend/blob/main/wallet/src/voteBootstrap.ts#L20)

Every account of every connected wallet.

#### Returns

`string`[]

***

### castVote

> **castVote**: (`req`) => `Promise`\<`string`\>

Defined in: [voteBootstrap.ts:26](https://github.com/asastats/frontend/blob/main/wallet/src/voteBootstrap.ts#L26)

Sign and submit one vote; resolves with the confirmed transaction id.

#### Parameters

##### req

[`VoteRequest`](../../voteBridge/interfaces/VoteRequest.md)

#### Returns

`Promise`\<`string`\>

***

### connect

> **connect**: (`walletId`) => `Promise`\<`string`[]\>

Defined in: [voteBootstrap.ts:22](https://github.com/asastats/frontend/blob/main/wallet/src/voteBootstrap.ts#L22)

Connect the wallet `walletId`; resolves with its accounts.

#### Parameters

##### walletId

`string`

#### Returns

`Promise`\<`string`[]\>

***

### disconnect

> **disconnect**: () => `Promise`\<`void`\>

Defined in: [voteBootstrap.ts:24](https://github.com/asastats/frontend/blob/main/wallet/src/voteBootstrap.ts#L24)

Disconnect every connected wallet.

#### Returns

`Promise`\<`void`\>
