# Quickstart

Write a diagram as YAML, check it, and draw it. You need DiagramForge installed
([Install](install.md)); the PDF and PNG steps need the `pdf` extra.

## 1. Write the YAML

Save this as `payments.yaml`: a C4 context view with one person and two systems, placed on a grid
with `at: [row, column]`.

```yaml
type: c4-context
title: Online shop payments
alt: A shopper pays through the payments system, which sends invoices to the merchant.
elements:
  - id: shopper
    kind: person
    label: Online shopper
    description: Buys goods from the online shop
    at: [0, 0]
  - id: payments
    kind: system
    label: Payments system
    description: Takes payments and settles them
    at: [0, 1]
  - id: merchant
    kind: system
    external: true
    label: Merchant systems
    description: Receive the daily invoices
    at: [0, 2]
relations:
  - from: shopper
    to: payments
    label: Pays for orders with
    technology: HTTPS
  - from: payments
    to: merchant
    label: Sends invoices to
    technology: HTTPS/JSON
```

## 2. Check it

```text
diagramforge check payments.yaml
```

It prints each problem with its rule name and ends with `DIAGRAMS_OK` or `DIAGRAMS_FAILED`; the
exit code is 1 when there is an error. Write `labels` instead of `label` and it says
`unknown field 'elements.0.labels' (did you mean 'label'?)`.

## 3. Draw it

```text
diagramforge render payments.yaml                     # payments.svg beside the YAML
diagramforge render payments.yaml --to pdf -o out/payments.pdf
diagramforge render payments.yaml --to drawio         # open and edit it in draw.io
```

`--to` takes `svg`, `png`, `pdf`, `drawio` or `mermaid`. An SVG or PNG carries its YAML inside, so
`diagramforge import` can read it back (`--no-source` leaves it out).

## 4. Next steps

- [Writing a diagram](../concepts/writing.md): every field, the legend, boundaries, icons.
- [All diagram types](../packs/types.md): pick the type for what you want to show.
- [Diagrams in documents](../guides/in-documents.md): the same YAML inside a DocForge draft.
- [Quality report and checks](../guides/quality.md): measure a diagram and check it in CI.
