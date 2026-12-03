[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [voteBridge](../README.md) / VoteDeps

# Interface: VoteDeps

Defined in: [voteBridge.ts:34](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L34)

Wallet and algod collaborators of [castVote](../functions/castVote.md).

## Properties

### accounts

> **accounts**: () => `string`[]

Defined in: [voteBridge.ts:36](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L36)

Every account of every connected wallet.

#### Returns

`string`[]

***

### signTransactions

> **signTransactions**: (`txns`, `indexesToSign`) => `Promise`\<(`Uint8Array`\<`ArrayBufferLike`\> \| `null`)[]\>

Defined in: [voteBridge.ts:40](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L40)

Sign with the active wallet; one blob (or null) per index to sign.

#### Parameters

##### txns

`Uint8Array`\<`ArrayBufferLike`\>[]

##### indexesToSign

`number`[]

#### Returns

`Promise`\<(`Uint8Array`\<`ArrayBufferLike`\> \| `null`)[]\>

***

### submit

> **submit**: (`signed`) => `Promise`\<`string`\>

Defined in: [voteBridge.ts:47](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L47)

Submit signed blobs; resolves with the transaction id.

#### Parameters

##### signed

`Uint8Array`\<`ArrayBufferLike`\>[]

#### Returns

`Promise`\<`string`\>

***

### suggestedParams

> **suggestedParams**: () => `Promise`\<`any`\>

Defined in: [voteBridge.ts:45](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L45)

algod suggested parameters.

#### Returns

`Promise`\<`any`\>

***

### useAccount

> **useAccount**: (`address`) => `void`

Defined in: [voteBridge.ts:38](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L38)

Make `address` the active account of the wallet holding it.

#### Parameters

##### address

`string`

#### Returns

`void`

***

### waitForConfirmation

> **waitForConfirmation**: (`txid`) => `Promise`\<`void`\>

Defined in: [voteBridge.ts:49](https://github.com/asastats/frontend/blob/main/wallet/src/voteBridge.ts#L49)

Resolve once `txid` is confirmed.

#### Parameters

##### txid

`string`

#### Returns

`Promise`\<`void`\>
