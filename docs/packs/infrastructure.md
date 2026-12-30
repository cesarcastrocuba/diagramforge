# Infrastructure pack

The diagram types of cloud, network and infrastructure architecture: where software runs, with
vendor icons and a current to target view, how networks connect, and how the accounts of a cloud
estate are organised.
`deployment` was in the [architecture pack](architecture.md) until this pack existed; its YAML is
unchanged. See [Diagram types](types.md) for every pack. On the documentation site each example is
drawn above its YAML.

## Deployment

A `deployment` diagram describes the physical view. `nodes` replace
`boundaries`: a node may hold elements and other nodes. Each node is a solid
frame whose top-left label carries its technology as
`[Deployment Node: <technology>]`; nested frames keep `BOUNDARY_PAD` of room per
level, and the grid widens the gaps where nested frames need it.

```yaml
type: deployment
title: Production, West Europe
nodes:
  - {id: azure, label: Microsoft Azure, technology: West Europe, contains: [aks, sql]}
  - {id: aks, label: AKS cluster, technology: Kubernetes 1.29, contains: [api]}
  - {id: sql, label: Azure SQL, technology: Business Critical, contains: [db]}
elements:
  - {id: api, kind: container, label: Payments API, technology: Java, description: Receives order payments, at: [0, 0]}
  - {id: db, kind: database, label: Transactions DB, technology: Azure SQL, at: [0, 1]}
relations:
  - {from: api, to: db, label: Reads and writes, technology: JDBC}
```

Allowed element kinds are `container`, `database`, `queue`, `system` and
`person`. Validation reports an unknown id, a node that contains itself directly
or through a cycle (`diagram_node_cycle`), a member in two parents
(`diagram_node_parent`), and a frame that covers a foreign element or intersects
a sibling frame. Members of a node stay together under `layout: auto`; the
placement runs from the innermost node out. `boundaries` is an error for a
deployment diagram, and `nodes` is an error for every other type.

## Network maps

Use `network-map` for a hub and spoke network: one `region`, a `hub` with its shared `functions`
(firewalls, transit, DNS, egress), the `spokes` peered to it below with their `subnets`, and the
`outside` networks beside it (`side: left` or `right`), each linked to the hub `solid`, `dashed`
(through a control) or `heavy` (a private interconnect). `to` points a link at one of the hub's
functions and `tone: critical` colours a function or a link red.

````markdown
```diagram
type: network-map
title: Regional hub and spokes
alt: In region A, a regional hub holds firewalls, transit, DNS and egress; three spokes peer through it; the internet reaches it through the firewalls only and colocation hubs connect over an interconnect.
region: Region A
hub:
  label: Regional hub
  functions:
    - {label: Firewalls, tone: critical}
    - {label: Transit}
    - {label: DNS}
    - {label: Egress}
spoke_label: peering through the hub
spokes:
  - {label: "Spoke: order platform prod", subnets: [app subnet, data subnet]}
  - {label: "Spoke: data platform", subnets: [app subnet, data subnet]}
  - {label: "Spoke: shared tooling", subnets: [app subnet, data subnet]}
outside:
  - {label: Internet, text: through firewalls only, side: left, link_style: dashed, tone: critical, to: Firewalls}
  - {label: Colocation hubs, text: "stores, DCs", side: right, link_style: heavy, link_label: interconnect}
```
````

## Account hierarchies

Use `account-hierarchy` for how a cloud estate is organised: the organization root, the groups
(organizational units, management groups, folders) and the accounts, subscriptions or projects
placed in them, each inheriting the policies of its group. It is drawn top-down from a list of
`nodes`, each naming its `parent`; `text` carries the policy or purpose and `tone: critical` marks
the most restricted branch. Node kinds are `organization`, `group` and `account`, taken from the
depth when left out.

````markdown
```diagram
type: account-hierarchy
title: Accounts grouped by environment and sensitivity
alt: The organization root holds five groups; each account inherits the policies of its group.
note: An account inherits the policies of the group it is placed in.
nodes:
  - {id: root, label: Organization root, text: guardrails for everyone}
  - {id: prod, label: Production, text: "policy: strict", parent: root}
  - {id: pay, label: Payment-related, text: "policy: strictest", parent: root, tone: critical}
  - {id: nonprod, label: Non-production, text: "policy: standard", parent: root}
  - {id: shared, label: Shared, text: "policy: platform teams", parent: root}
  - {id: sandbox, label: Sandbox, text: "loose, no link to production", parent: root}
  - {id: a1, label: Order platform, parent: prod}
  - {id: a2, label: Data platform, parent: prod}
  - {id: a3, label: Payments, parent: pay}
  - {id: a4, label: Order platform test, parent: nonprod}
  - {id: a5, label: Network hub, parent: shared}
  - {id: a6, label: Logging, parent: shared}
  - {id: a7, label: Team sandboxes, parent: sandbox}
```
````

`validate` reports a repeated id, an unknown parent, more than one root and a cycle.

## Cloud styles

Set `style: cloud` on a `deployment` diagram to render vendor icons from synced
icon packs alongside group frames styled with each provider's conventions.

### AWS

Use the `aws` icon pack when documenting workloads deployed on Amazon Web
Services, grouping services inside AWS region, account, or VPC nodes.

```yaml
type: deployment
title: "Fictional photo service on AWS"
alt: "Users reach a CDN, which calls an API gateway and a function that stores photos in a bucket and metadata in a table, inside one region."
style: cloud
elements:
  - {id: cdn, kind: container, label: "CDN", technology: "Amazon CloudFront", icon: aws/cloudfront, description: "Caches and serves photos", at: [0, 0]}
  - {id: api, kind: container, label: "Photo API", technology: "Amazon API Gateway", icon: aws/api-gateway, description: "Accepts uploads", at: [0, 1]}
  - {id: fn, kind: container, label: "Upload function", technology: "AWS Lambda", icon: aws/lambda, description: "Checks and stores each upload", at: [0, 2]}
  - {id: bucket, kind: database, label: "Photo bucket", technology: "Amazon S3", icon: aws/s3, description: "Original photos", at: [1, 2]}
  - {id: table, kind: database, label: "Photo metadata", technology: "Amazon DynamoDB", icon: aws/dynamodb, description: "Owner, size and tags", at: [1, 1]}
nodes:
  - {id: region, label: "eu-west-1", technology: "AWS region", contains: [api, fn, bucket, table], icon: aws/region}
relations:
  - {from: cdn, to: api, label: "Forwards uploads", technology: "HTTPS"}
  - {from: api, to: fn, label: "Invokes", technology: "HTTPS"}
  - {from: fn, to: bucket, label: "Stores photos"}
  - {from: fn, to: table, label: "Writes metadata"}
```

### Azure

Use the `azure` icon pack when documenting Microsoft Azure topologies across
subscriptions, virtual networks, and managed PaaS or AKS services.

```yaml
type: deployment
title: "Fictional order platform on Azure"
alt: "An application gateway routes orders to a Kubernetes service that writes to an SQL database and publishes events to a service bus, inside one virtual network."
style: cloud
elements:
  - {id: gateway, kind: container, label: "API gateway", technology: "Azure Application Gateway", icon: azure/application-gateways, description: "TLS ingress and routing", at: [0, 0]}
  - {id: orders, kind: container, label: "Order service", technology: "Azure Kubernetes Service", icon: azure/aks, description: "Validates and stores orders", at: [0, 1]}
  - {id: db, kind: database, label: "Orders database", technology: "Azure SQL Database", icon: azure/azure-sql, description: "System of record", at: [1, 0]}
  - {id: queue, kind: queue, label: "Order events", technology: "Azure Service Bus", icon: azure/service-bus, description: "Outbox to downstream services", at: [1, 1]}
nodes:
  - {id: vnet, label: "Order VNet", technology: "10.20.0.0/16", contains: [gateway, orders, db, queue], icon: azure/virtual-networks}
relations:
  - {from: gateway, to: orders, label: "Routes requests", technology: "HTTP"}
  - {from: orders, to: db, label: "Writes orders", technology: "TDS"}
  - {from: orders, to: queue, label: "Publishes events", technology: "AMQP"}
```

### Google Cloud

Use the `gcp` icon pack when documenting Google Cloud architectures inside
project, region, or VPC boundaries.

```yaml
type: deployment
title: "Fictional event pipeline on Google Cloud"
alt: "A load balancer sends requests to a Cloud Run service, which publishes to Pub/Sub and stores results in Cloud SQL and Cloud Storage, inside one project."
style: cloud
elements:
  - {id: lb, kind: container, label: "Load balancer", technology: "Cloud Load Balancing", icon: gcp/cloud-load-balancing, description: "Public HTTPS entry", at: [0, 0]}
  - {id: run, kind: container, label: "Ingest service", technology: "Cloud Run", icon: gcp/cloud-run, description: "Parses incoming events", at: [0, 1]}
  - {id: topic, kind: queue, label: "Events", technology: "Pub/Sub", icon: gcp/pubsub, description: "Fans events out", at: [0, 2]}
  - {id: sql, kind: database, label: "Results", technology: "Cloud SQL", icon: gcp/cloud-sql, description: "Aggregated results", at: [1, 1]}
  - {id: files, kind: database, label: "Raw files", technology: "Cloud Storage", icon: gcp/cloud-storage, description: "Original payloads", at: [1, 2]}
nodes:
  - {id: project, label: "events-prod", technology: "Google Cloud project", contains: [lb, run, topic, sql, files], icon: gcp/project}
relations:
  - {from: lb, to: run, label: "Routes requests", technology: "HTTPS"}
  - {from: run, to: topic, label: "Publishes"}
  - {from: run, to: sql, label: "Writes results"}
  - {from: run, to: files, label: "Stores files"}
```

### Kubernetes

Use the `k8s` icon pack when documenting cluster resources such as ingresses,
services, deployments, config maps, and persistent volumes inside a namespace.

```yaml
type: deployment
title: "Fictional shop in one namespace"
alt: "An ingress routes traffic to the web service and its pods; the pods read a config map and write to a persistent volume claim, inside one namespace."
style: cloud
elements:
  - {id: ing, kind: container, label: "Ingress", technology: "Ingress", icon: k8s/ingress, description: "Public entry for the shop", at: [0, 0]}
  - {id: svc, kind: container, label: "web", technology: "Service", icon: k8s/service, description: "Stable address for the pods", at: [0, 1]}
  - {id: deploy, kind: container, label: "web", technology: "Deployment, 3 pods", icon: k8s/deployment, description: "Serves the shop", at: [0, 2]}
  - {id: cfg, kind: container, label: "web-config", technology: "ConfigMap", icon: k8s/config-map, description: "Feature flags and URLs", at: [1, 1]}
  - {id: pvc, kind: database, label: "uploads", technology: "PersistentVolumeClaim", icon: k8s/persistent-volume-claim, description: "Customer uploads", at: [1, 2]}
nodes:
  - {id: ns, label: "shop", technology: "Namespace", contains: [ing, svc, deploy, cfg, pvc], icon: k8s/namespace}
relations:
  - {from: ing, to: svc, label: "Routes traffic", technology: "HTTP"}
  - {from: svc, to: deploy, label: "Balances across pods", technology: "HTTP"}
  - {from: deploy, to: cfg, label: "Reads settings", technology: "Volume mount"}
  - {from: deploy, to: pvc, label: "Writes files", technology: "Volume mount"}
```
