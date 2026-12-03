[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [walletAdapters](../README.md) / withChainId

# Function: withChainId()

> **withChainId**(`adapters`, `network`): `WalletAdapterConfig`[]

Defined in: [walletAdapters.ts:71](https://github.com/asastats/frontend/blob/main/wallet/src/walletAdapters.ts#L71)

Asks Pera and Defly for `network`'s chain, so their session signs there (logbook, 2026-11-25).

## Parameters

### adapters

`WalletAdapterConfig`[]

Adapter configs from [getWalletAdapters](getWalletAdapters.md).

### network

`string`

Network id.

## Returns

`WalletAdapterConfig`[]

The configs, unchanged on mainnet.
