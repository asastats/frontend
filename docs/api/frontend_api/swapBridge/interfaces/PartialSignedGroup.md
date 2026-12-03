[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [swapBridge](../README.md) / PartialSignedGroup

# Interface: PartialSignedGroup

Defined in: [swapBridge.ts:73](https://github.com/asastats/frontend/blob/main/wallet/src/swapBridge.ts#L73)

A group whose quote authorization was signed by the backend.

## Properties

### quoteSignerIndex

> **quoteSignerIndex**: `number`

Defined in: [swapBridge.ts:79](https://github.com/asastats/frontend/blob/main/wallet/src/swapBridge.ts#L79)

The quote-signer transaction index, required to be the final index.

***

### reauthorize?

> `optional` **reauthorize?**: (`transactions`, `authorization`) => `Promise`\<`Uint8Array`\<`ArrayBufferLike`\>\>

Defined in: [swapBridge.ts:92](https://github.com/asastats/frontend/blob/main/wallet/src/swapBridge.ts#L92)

Ask the backend to authorise the group the wallet handed back.

Supplied by the widget rather than by the wallet deps because the endpoint
is the widget's: the same place that fetched this group knows where to ask
about it. Omit it and a rewritten group is reported rather than rescued,
which is what every caller did before this existed.

Takes the wallet's signed transactions in group order without the
authorisation, plus the authorisation blob the backend issued, and resolves
with a replacement authorisation signed over the wallet's group.

#### Parameters

##### transactions

`Uint8Array`\<`ArrayBufferLike`\>[]

##### authorization

`Uint8Array`

#### Returns

`Promise`\<`Uint8Array`\<`ArrayBufferLike`\>\>

***

### signedTransactions

> **signedTransactions**: `Record`\<`string`, `Uint8Array`\>

Defined in: [swapBridge.ts:77](https://github.com/asastats/frontend/blob/main/wallet/src/swapBridge.ts#L77)

Signed transaction blobs keyed by their group index.

***

### transactions

> **transactions**: `Uint8Array`\<`ArrayBufferLike`\>[]

Defined in: [swapBridge.ts:75](https://github.com/asastats/frontend/blob/main/wallet/src/swapBridge.ts#L75)

Complete ordered group, encoded without signatures.
