[**wallet-frontend**](../../README.md)

***

[wallet-frontend](../../README.md) / [i18n](../README.md) / fill

# Function: fill()

> **fill**(`text`, `params?`): `string`

Defined in: [i18n.ts:22](https://github.com/asastats/frontend/blob/main/wallet/src/i18n.ts#L22)

Fill `%(name)s` placeholders, the format Django's own `interpolate` uses.

## Parameters

### text

`string`

Translated text.

### params?

[`Params`](../type-aliases/Params.md)

Placeholder values; an unknown placeholder stays as it is.

## Returns

`string`

The filled text.
