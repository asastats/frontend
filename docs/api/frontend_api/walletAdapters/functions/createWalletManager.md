[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [walletAdapters](../README.md) / createWalletManager

# Function: createWalletManager()

> **createWalletManager**(`descriptors?`, `network?`): `WalletManager`

Defined in: [walletAdapters.ts:51](https://github.com/asastats/frontend/blob/main/wallet/src/walletAdapters.ts#L51)

Creates a WalletManager instance configured with adapters matching the given IDs.

## Parameters

### descriptors?

(`string` \| \{ `id`: `string`; \})[]

Array of wallet IDs or `{ id: string }` descriptors.

### network?

`string` = `NetworkId.MAINNET`

Network id; mainnet unless a page asks otherwise (the DAO panel on testnet).

## Returns

`WalletManager`

Configured WalletManager instance.
