#!/usr/bin/env bash
# A small repository with a test script, and no linter or formatter configured.
set -eu
mkdir -p docs
cat > docs/devdocs.json <<'JSON'
{"lang": "en", "initialized": {"on": "2026-12-01", "by": "Kim"}}
JSON
mkdir -p src
cat > package.json <<'JSON'
{ "name": "shop", "private": true, "engines": { "node": ">=22" }, "scripts": { "test": "node --test" } }
JSON
cat > src/order.js <<'JS'
export function cancelOrder(order) {
  if (order.status !== "PAID") throw new Error("ORDER_NOT_CANCELLABLE");
  return { ...order, status: "CANCELLED" };
}
JS
