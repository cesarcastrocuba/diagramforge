# Security pack

The diagram types of security architecture, secure delivery and detection and response: how an
attacker reaches a goal, what the controls or detections cover, and what happened during an
incident, and how an identity reaches a resource. The `dataflow` type of the [generic pack](generic.md#data-flow), with its trust
boundaries, is the usual diagram of a threat model. See [Diagram types](types.md) for every pack.
On the documentation site each example is drawn above its YAML.

The three types share one scale of tints: red for the worst value, amber for the middle, green
for the best. The value is always written too, in the box or in the key, so the tint is never
the only cue. The layout is automatic; there are no `at` coordinates. The examples are invented.

## Attack trees

Use an `attack-tree` to show the ways an attacker can reach one goal, as Bruce Schneier
described attack trees (Dr. Dobb's Journal, December 1999). The goal is the one node without a
`parent`; every other node refines its parent. A node's children are alternatives (`gate: or`,
the default) or steps that are all needed (`gate: and`); the gate is written under the node.
An attack step (a leaf) may carry the attacker's `feasibility` (`low`, `medium`, `high`) and
the `mitigations` that block it, drawn under it. The key names the values the tree uses.

```yaml
type: attack-tree
title: Take over a customer account
alt: An attack tree for taking over a customer account.
nodes:
  - {id: goal, label: Take over a customer account}
  - {id: password, label: Learn the password, parent: goal}
  - {id: stuffing, label: Credential stuffing with leaked lists, parent: password, feasibility: high, mitigations: [Breached-password check, Login rate limits]}
  - {id: phishing, label: Phishing page for the store, parent: password, feasibility: medium, mitigations: [Passkeys for staff and customers]}
  - {id: session, label: Steal a live session, parent: goal, gate: and}
  - {id: xss, label: Inject script in a review, parent: session, feasibility: low, mitigations: [Output encoding and CSP]}
  - {id: cookie, label: Read the session cookie, parent: session, feasibility: low, mitigations: [HttpOnly cookies]}
```

Each attack step has its own column and a parent sits centred over its children. The check
reports a tree without exactly one goal, an unknown parent, a cycle, mitigations on a node that
has children, an AND with one child and more than fourteen attack steps (draw a sub-goal as its
own tree).

## Coverage matrices

Use a `coverage-matrix` to show what a set of detections or controls covers: one column per
group (an ATT&CK tactic, a NIST CSF 2.0 function, a control family) and one cell per item (a
technique, an outcome, a control). `coverage` is `full`, `partial`, `none` or `not-applicable`;
it tints the cell, is written under the item after its optional `ref` and is counted in the key.
The diagram carries only the names you write, never a copy of a framework.

```yaml
type: coverage-matrix
title: Detection coverage of the checkout estate
alt: Coverage of three ATT&CK tactics by the detections.
columns:
  - id: initial-access
    label: Initial access
    items:
      - {label: Valid accounts, ref: T1078, coverage: partial}
      - {label: Exploit public-facing application, ref: T1190, coverage: full}
  - id: credential-access
    label: Credential access
    items:
      - {label: Brute force, ref: T1110, coverage: full}
      - {label: Steal web session cookie, ref: T1539, coverage: none}
  - id: exfiltration
    label: Exfiltration
    items:
      - {label: Exfiltration over web service, ref: T1567, coverage: none}
```

Keep a matrix to twelve columns of fifteen items or fewer; the check warns beyond that, on an
empty column and on an item label longer than two lines.

## Incident timelines

Use an `incident-timeline` to show what happened during an incident and what the responders did,
in order, as a post-incident review lays it out. Each event has the `time` you write (a clock
time, a date or an offset such as `T+40m`), a `label` and a `kind`: `event` (something that
happened, a circle), `action` (something the responders did, a square) or `milestone` (a
declared state such as declared, contained or closed, a diamond). Optional `phases`, such as
the Detect, Respond and Recover functions NIST SP 800-61 Rev. 3 uses, are drawn as bands over
their events.

```yaml
type: incident-timeline
title: Refund fraud through the support assistant
alt: Timeline of the refund fraud incident from the first alert to closure.
phases:
  - {id: detect, label: Detect}
  - {id: respond, label: Respond}
  - {id: recover, label: Recover}
events:
  - {id: alert, time: "02:10", label: Refund volume alert fires, phase: detect}
  - {id: declared, time: "02:25", label: Incident declared, kind: milestone, phase: detect}
  - {id: disable, time: "02:40", label: Assistant refund tool disabled, kind: action, phase: respond}
  - {id: contained, time: "03:05", label: Contained, kind: milestone, phase: respond}
  - {id: reverse, time: "09:30", label: Fraudulent refunds reversed, kind: action, phase: recover}
  - {id: closed, time: "17:00", label: Incident closed, kind: milestone, phase: recover}
```

Events are evenly spaced in the order you write them, not scaled to their times, so the quiet
hours of an incident do not take the page. The check warns when readable times (`HH:MM`, ISO
dates and date-times) go backwards, when some events have no phase and when a figure has more
than twelve events.

## IAM access maps

Use `iam-access` for how an identity reaches a resource: a chain of `steps` read left to right,
each with a `kind` (`identity`, `issuer`, `policy`, `resource` or `step`). A policy step is
emphasised and spells out `who` and `may`; `via` labels the arrow into a step; `denied` adds a red
branch under a step with what is refused; `note` closes the drawing, such as the principle the
chain applies.

````markdown
```diagram
type: iam-access
title: A workload reaches a resource without a stored secret
alt: The order service is attested by the platform, which signs a token; a trust policy exchanges it for a short-lived credential to read stock.
steps:
  - {id: workload, label: Workload, text: order service, kind: identity}
  - {id: platform, label: Platform identity, text: signs a token, kind: issuer, via: attested}
  - {id: policy, label: Trust policy, text: token exchange, kind: policy, who: order service, may: read stock}
  - {id: resource, label: Cloud resource, text: or partner API, kind: resource, via: short-lived credential}
note: "No stored secret: every step is checked against the policy (least privilege)"
```
````
