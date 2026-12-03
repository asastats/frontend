[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [walletResumeEvm](../README.md) / EvmResumeHost

# Interface: EvmResumeHost

Defined in: [walletResumeEvm.ts:85](https://github.com/asastats/frontend/blob/main/wallet/src/walletResumeEvm.ts#L85)

What the restored page can do with the component that drew the buttons.

## Methods

### signInWith()

> **signInWith**(`provider`, `address`, `name`): `Promise`\<`boolean`\>

Defined in: [walletResumeEvm.ts:87](https://github.com/asastats/frontend/blob/main/wallet/src/walletResumeEvm.ts#L87)

Runs nonce, sign and verify with `provider`; resolves true once signed in.

#### Parameters

##### provider

[`Eip1193Provider`](../../evmWalletComponent/interfaces/Eip1193Provider.md)

##### address

`string`

##### name

`string`

#### Returns

`Promise`\<`boolean`\>

***

### verify()

> **verify**(`apiBase`, `nonce`, `signature`, `binding`): `Promise`\<`boolean`\>

Defined in: [walletResumeEvm.ts:89](https://github.com/asastats/frontend/blob/main/wallet/src/walletResumeEvm.ts#L89)

Posts a collected signature to verify and follows the redirect; true on success.

#### Parameters

##### apiBase

`string`

##### nonce

`string`

##### signature

`string`

##### binding

`string`

#### Returns

`Promise`\<`boolean`\>
